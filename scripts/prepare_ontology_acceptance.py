#!/usr/bin/env python3
"""Prepare T23 review worksheets from locked inputs; collect no human evidence."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
from dataclasses import asdict
from operator import itemgetter
from pathlib import Path
from typing import Any

from prepare_ontology_registration import SOURCES
from prepare_ontology_registration import prepare as prepare_namespace

from pelicanbench.ontology import FEATURE_TIERS, Ontology, evaluate_competency_cases

TRACK = "conductor/tracks/t23-ontology-empirical-and-namespace-acceptance"
PROTOCOL_ID = "t23-ontology-acceptance-preparation-v1"
PROTOCOL_PATH = f"{TRACK}/acceptance-protocol.md"
LOCK_PATH = f"{TRACK}/acceptance-lock.json"
INPUT_PATHS = (
    *(f"benchmark/ontologies/{name}" for name in SOURCES),
    "benchmark/ontologies/context.jsonld",
    "benchmark/ontologies/shapes.ttl",
    "benchmark/ontologies/interoperability-profile.json",
    "benchmark/ontology-tests/competency-cases.json",
    "benchmark/human-calibration/study-spec.json",
    "docs/human-evaluation-protocol.md",
    "docs/human-calibration-preparation.md",
    "docs/participant-governance-determination-2026-08-23.yaml",
    "docs/ontology-operations-runbook.md",
    "docs/release-policy.md",
    "docs/namespace-registration/README.md",
    "docs/namespace-registration/identifier-README.md",
    "docs/namespace-registration/identifier.htaccess.template",
    "LICENSE",
    "src/pelicanbench/ontology.py",
    "src/pelicanbench/interoperability.py",
    "src/pelicanbench/io.py",
    "scripts/prepare_ontology_registration.py",
    "scripts/validate_ontology_shacl.py",
    "scripts/prepare_ontology_acceptance.py",
    PROTOCOL_PATH,
)
HUMAN_FIELDS = (
    "reviewer_id",
    "reviewer_role",
    "decision",
    "rationale",
    "supporting_reference",
    "reviewed_at",
    "governed_decision_reference",
)
SOURCE_FIELDS = ("source_path", "source_sha256", "ontology_id", "ontology_version")


def locked_inputs(root: Path) -> tuple[dict[str, Any], dict[str, bytes]]:
    lock = json.loads((root / LOCK_PATH).read_text(encoding="utf-8"))
    if (
        lock.get("schema_version") != "ontology-acceptance-lock-v1"
        or lock.get("protocol_id") != PROTOCOL_ID
        or lock.get("collection_authorized") is not False
        or set(lock.get("inputs", {})) != set(INPUT_PATHS)
    ):
        raise ValueError("acceptance lock is incomplete or changes preparation authority")
    payloads = {path: (root / path).read_bytes() for path in INPUT_PATHS}
    for path, payload in payloads.items():
        if hashlib.sha256(payload).hexdigest() != lock["inputs"][path]:
            raise ValueError(f"acceptance lock mismatch; reviewed revision required: {path}")
    implementations: dict[str, str | None] = {"scripts/prepare_ontology_acceptance.py": __file__}
    for module_name, path in (
        ("prepare_ontology_registration", "scripts/prepare_ontology_registration.py"),
        ("pelicanbench.ontology", "src/pelicanbench/ontology.py"),
        ("pelicanbench.interoperability", "src/pelicanbench/interoperability.py"),
        ("pelicanbench.io", "src/pelicanbench/io.py"),
    ):
        implementations[path] = sys.modules[module_name].__file__
    for path, executing_path in implementations.items():
        if (
            executing_path is None
            or hashlib.sha256(Path(executing_path).read_bytes()).hexdigest() != lock["inputs"][path]
        ):
            raise ValueError(f"acceptance lock differs from executing implementation: {path}")
    return lock, payloads


def csv_text(columns: tuple[str, ...], rows: list[dict[str, Any]]) -> str:
    handle = io.StringIO(newline="")
    writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return handle.getvalue()


def prepare(root: Path, output: Path) -> dict[str, Any]:
    if output.exists():
        raise FileExistsError("acceptance preparation requires a new directory")
    lock, inputs = locked_inputs(root)
    ontologies = {
        name: Ontology.from_dict(json.loads(inputs[f"benchmark/ontologies/{name}"]))
        for name in SOURCES
    }
    experts, questions = [], []
    for name, ontology in ontologies.items():
        source = f"benchmark/ontologies/{name}"
        binding = {
            "source_path": source,
            "source_sha256": lock["inputs"][source],
            "ontology_id": ontology.ontology_id,
            "ontology_version": ontology.version,
        }
        for concept_id in sorted(ontology.concepts):
            lineage = (*reversed(ontology.ancestors(concept_id)), concept_id)
            origins = {}
            for ancestor in lineage:
                concept = ontology.concepts[ancestor]
                for feature in concept.get("required_features", []):
                    origins.setdefault(feature, f"{ancestor}:required_features")
                for requirement in concept.get("feature_requirements", []):
                    origins[requirement["feature"]] = f"{ancestor}:feature_requirements"
            profile = ontology.required_feature_profile(concept_id)
            for feature, tier in sorted(profile.items()) or [("", "")]:
                experts.append(
                    {
                        **binding,
                        "term_kind": "concept",
                        "term_id": concept_id,
                        "feature": feature,
                        "effective_tier": tier,
                        "declaration_origin": origins.get(feature, "none"),
                        "lineage": "|".join(lineage),
                    }
                )
        for relation_id, relation in sorted(ontology.relations.items()):
            for feature in sorted(relation.get("required_features", [])) or [""]:
                experts.append(
                    {
                        **binding,
                        "term_kind": "relation",
                        "term_id": relation_id,
                        "feature": feature,
                        "effective_tier": "",
                        "declaration_origin": "required_features" if feature else "none",
                        "lineage": "",
                    }
                )
        for question in sorted(ontology.competency_questions, key=itemgetter("id")):
            questions.append(
                {
                    **binding,
                    "kind": "natural-language-question",
                    "question_id": question["id"],
                    "question_text": question["question"],
                }
            )
    cases_path = "benchmark/ontology-tests/competency-cases.json"
    cases = json.loads(inputs[cases_path])["cases"]
    results = evaluate_competency_cases(
        ontologies["animal.json"],
        ontologies["mobile-object.json"],
        ontologies["interface.json"],
        cases,
    )
    if not all(result.passed for result in results):
        raise ValueError("locked competency cases failed")
    for case in cases:
        questions.append(
            {
                "source_path": cases_path,
                "source_sha256": lock["inputs"][cases_path],
                "kind": "logical-compatibility-case",
                "question_id": case["id"],
                "fixture_question_references": "|".join(case.get("questions", [])),
            }
        )
    analysis = {
        "protocol_id": PROTOCOL_ID,
        "status": "template-no-human-data",
        "accepted_for_empirical_analysis": False,
        "study_freeze_sha256": None,
        "raw_annotation_sha256": None,
        "governance_decision": None,
        "qualified_estimator_revision": None,
        "independent_reproduction": None,
        "acceptance_decision": None,
        "denominators": dict.fromkeys(
            (
                "eligible_artifacts",
                "selected_artifacts",
                "returned_artifacts",
                "valid_artifacts",
                "excluded_artifacts",
                "questions",
                "distinct_raters",
                "first_pass_ratings",
                "repeats",
            )
        ),
        "estimates": dict.fromkeys(
            (
                "agreement",
                "agreement_interval",
                "nominal_alpha",
                "within_rater_consistency",
                "missing_fraction",
                "unobservable_fraction",
            )
        ),
        "strata": ["panel", "question", "feature_tier", "ontology_version", "interface"],
        "proposed_answer_categories": ["yes", "no", "unobservable", "inapplicable"],
        "missing_response_policy": "Retain missingness; never convert it to no.",
        "required_analysis": [
            "Freeze corpus, atomic wording, sample/precision plan, estimator and uncertainty before collection.",
            "Use distinct-rater first-pass observations within panel/question; isolate hidden repeats.",
            "Report category counts and denominators, exclusions, missingness and visibility separately.",
            "Retain unadjudicated results; consensus is a separate versioned layer.",
            "Qualify atomic-question analysis and unequal-rater alpha against an independent reference.",
            "Account for task/artifact/rater clustering in uncertainty; independently reproduce analysis.",
        ],
        "unavailable_reason": "No authorized actual human annotations; final study freeze is pending.",
    }
    payloads = {
        "expert-review.csv": csv_text(
            (
                *SOURCE_FIELDS,
                "term_kind",
                "term_id",
                "feature",
                "effective_tier",
                "declaration_origin",
                "lineage",
                "proposed_tier",
                *HUMAN_FIELDS,
            ),
            experts,
        ),
        "question-review.csv": csv_text(
            (
                *SOURCE_FIELDS,
                "kind",
                "question_id",
                "question_text",
                "fixture_question_references",
                "proposed_atomic_wording",
                "answer_dictionary_version",
                *HUMAN_FIELDS,
            ),
            questions,
        ),
        "annotation-template.csv": csv_text(
            (
                "protocol_id",
                "study_freeze_sha256",
                "assignment_id",
                "artifact_sha256",
                *SOURCE_FIELDS,
                "question_id",
                "question_version",
                "panel",
                "rater_hash",
                "consent_version",
                "stage",
                "answer",
                "visibility",
                "repeat_of",
                "recorded_at",
            ),
            [],
        ),
        "analysis-template.json": json.dumps(analysis, sort_keys=True, indent=2) + "\n",
        "competency-check.json": json.dumps(
            {
                "scope": "Existing logical class/relation compatibility only.",
                "natural_language_validated": False,
                "cases": [asdict(result) for result in results],
            },
            sort_keys=True,
            indent=2,
        )
        + "\n",
        "acceptance-protocol.md": inputs[PROTOCOL_PATH].decode("utf-8"),
        "acceptance-lock.json": (root / LOCK_PATH).read_text(encoding="utf-8"),
    }
    locked_inputs(root)
    output.mkdir(parents=True)
    prepare_namespace(root, output / "namespace")
    for relative, text in payloads.items():
        (output / relative).write_text(text, encoding="utf-8")
    result = {
        "schema_version": "ontology-acceptance-preparation-v1",
        "protocol_id": PROTOCOL_ID,
        "status": "prepared-owner-review-required",
        "evidence_level": "E2",
        "collection_authorized": False,
        "expert_review_complete": False,
        "human_annotations_collected": 0,
        "shacl_execution": "Separate genuine-engine command required; not run by this preparer.",
        "baseline_revision": lock["baseline_revision"],
        "lock_sha256": hashlib.sha256((root / LOCK_PATH).read_bytes()).hexdigest(),
        "inputs": lock["inputs"],
        "counts": {
            "ontologies": len(ontologies),
            "concepts": sum(len(item.concepts) for item in ontologies.values()),
            "relations": sum(len(item.relations) for item in ontologies.values()),
            "natural_language_questions": sum(
                len(item.competency_questions) for item in ontologies.values()
            ),
            "competency_cases": len(results),
            "expert_review_rows": len(experts),
        },
        "feature_tiers_without_examples": sorted(
            FEATURE_TIERS - {row["effective_tier"] for row in experts}
        ),
        "files": [
            {
                "path": path.relative_to(output).as_posix(),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
            for path in sorted(output.rglob("*"))
            if path.is_file()
        ],
        "limits": [
            "Owner-only materials expose expected tiers/questions; not a blinded participant bundle.",
            "Annotation template is a collection addendum proposal, not a supported production return.",
            "No expert approval, empirical validation, namespace registration or operational acceptance.",
        ],
    }
    (output / "manifest.json").write_text(
        json.dumps(result, sort_keys=True, indent=2) + "\n", encoding="utf-8"
    )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(prepare(args.root, args.output), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
