"""Offline, hash-bound human-study preparation and returned-record validation.

This module neither recruits nor stores participant responses. The receiving research
platform must enforce assignment ownership, staged disclosure and its approved controls.
"""

from __future__ import annotations

import csv
import hashlib
import hmac
import io
import json
import re
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import asdict
from itertools import islice
from math import ceil, isfinite
from operator import itemgetter
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, cast

from PIL import Image

from .calibration import CalibrationCandidate, build_calibration_design
from .human_study import STAGE_ORDER, STAGE_REQUIRED_FIELDS, CalibrationSession
from .io import canonical_json, content_hash, file_hash, read_json, write_json

# ponytail: bounded offline batches; use explicit separately reviewed batches beyond these limits.
MAX_CANDIDATES = 10_000
MAX_ASSIGNMENTS = 20_000
MAX_MEDIA_BYTES = 256 * 1024 * 1024
MAX_IMAGE_BYTES = 20 * 1024 * 1024
_HASH = re.compile(r"sha256:[0-9a-f]{64}\Z")
_CANDIDATE_FIELDS = frozenset(CalibrationCandidate.__dataclass_fields__) | {"animal_id"}
_RETURN_FIELDS = frozenset(
    {
        "assignment_id",
        "artifact_id",
        "panel",
        "consent_version",
        "rater_hash",
        "stage",
        "response",
        "receipt",
    }
)


def _object(value: Any, field: str) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{field} must be an object")
    return dict(cast("Mapping[str, Any]", value))


def _text(value: Any, field: str, *, maximum: int = 200) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f"{field} must be a nonempty string of at most {maximum} characters")
    if any(ord(character) < 32 for character in value):
        raise ValueError(f"{field} cannot contain control characters")
    return value


def _integer(value: Any, field: str, low: int, high: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise ValueError(f"{field} must be an integer within [{low},{high}]")
    return value


def _probability(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not 0 <= value <= 1:
        raise ValueError(f"{field} must be a finite probability")
    if not isfinite(value):
        raise ValueError(f"{field} must be a finite probability")
    return float(value)


def _strings(value: Any, field: str, *, maximum: int = 100) -> list[str]:
    if not isinstance(value, list):
        raise ValueError(f"{field} must be a bounded string array")
    values = cast("list[Any]", value)
    if len(values) > maximum:
        raise ValueError(f"{field} must be a bounded string array")
    result = [_text(item, field) for item in values]
    if len(set(result)) != len(result):
        raise ValueError(f"{field} must be unique")
    return result


def _hash(value: Any, field: str) -> str:
    if not isinstance(value, str) or not _HASH.fullmatch(value):
        raise ValueError(f"{field} must be a prefixed SHA-256")
    return value


def _relative_file(root: Path, value: Any) -> Path:
    relative = Path(_text(value, "artifact path", maximum=1_000))
    if relative.is_absolute() or ".." in relative.parts or "\\" in str(relative):
        raise ValueError("artifact paths must be relative and confined to their evidence root")
    current = root
    for part in relative.parts:
        current = current / part
        if current.is_symlink():
            raise ValueError("artifact paths cannot contain symlinks")
    if not current.is_file() or not current.resolve().is_relative_to(root.resolve()):
        raise ValueError("artifact file is missing or outside its evidence root")
    return current


def _png_bytes(path: Path, expected_hash: str, expected_size: int) -> bytes:
    if path.stat().st_size != expected_size or not 1 <= expected_size <= MAX_IMAGE_BYTES:
        raise ValueError("artifact byte length is missing, changed or exceeds its bound")
    payload = path.read_bytes()
    if content_hash(payload) != expected_hash:
        raise ValueError("artifact bytes do not match the declared SHA-256")
    try:
        with Image.open(io.BytesIO(payload)) as image:
            if image.format != "PNG" or max(image.size) > 4_096 or min(image.size) < 1:
                raise ValueError("study artifacts must be bounded PNG renders")
            image.load()
            if any(key not in {"gamma", "srgb", "chromaticity", "dpi"} for key in image.info):
                raise ValueError(
                    "PNG metadata must be removed by the canonical renderer before blinding"
                )
    except (OSError, Image.DecompressionBombError) as exc:
        raise ValueError("study artifact is not a decodable PNG render") from exc
    return payload


def _inputs(
    candidates: Iterable[Mapping[str, Any]],
    study_spec: Mapping[str, Any],
    artifact_manifest: Mapping[str, Any],
    artifact_root: Path,
) -> tuple[
    list[CalibrationCandidate],
    dict[str, str],
    dict[str, dict[str, Any]],
    list[dict[str, Any]],
    int,
    int,
    float,
]:
    rows = list(islice(candidates, MAX_CANDIDATES + 1))
    if not rows or len(rows) > MAX_CANDIDATES:
        raise ValueError("candidates must contain 1-10,000 records")
    values: list[CalibrationCandidate] = []
    animals: dict[str, str] = {}
    for raw in rows:
        row = _object(raw, "candidate")
        if frozenset(row) != _CANDIDATE_FIELDS:
            raise ValueError("candidate fields must match CalibrationCandidate plus animal_id")
        for name in (
            "artifact_id",
            "task_id",
            "scenario_id",
            "model_id",
            "interface_stratum",
            "animal_id",
        ):
            _text(row[name], name)
        animal = row.pop("animal_id")
        row["automatic_score"] = _probability(row["automatic_score"], "automatic_score")
        row["judge_disagreement"] = _probability(row["judge_disagreement"], "judge_disagreement")
        if not isinstance(row["valid"], bool):
            raise ValueError("candidate valid must be a boolean")
        candidate = CalibrationCandidate(**row)
        if candidate.artifact_id in animals:
            raise ValueError("candidate artifact identifiers must be unique")
        animals[candidate.artifact_id] = animal
        values.append(candidate)
    values.sort(key=lambda item: item.artifact_id)
    if len({item.model_id for item in values}) > 100:
        raise ValueError("a preparation batch supports at most 100 declared model systems")
    spec = _object(study_spec, "study specification")
    target = _integer(spec.get("target_artifacts"), "target_artifacts", 1, 1_000)
    seed = _integer(spec.get("seed"), "seed", 0, 2**63 - 1)
    fraction = _probability(spec.get("duplicate_fraction"), "duplicate_fraction")
    if spec.get("stage_order") != list(STAGE_ORDER):
        raise ValueError("the study stage_order must preserve the three-stage protocol")
    panel_values = spec.get("panels")
    if not isinstance(panel_values, list):
        raise ValueError("panels must contain 1-20 explicit panel definitions")
    panel_values = cast("list[Any]", panel_values)
    if not 1 <= len(panel_values) <= 20:
        raise ValueError("panels must contain 1-20 explicit panel definitions")
    panels: list[dict[str, Any]] = []
    for raw_panel in panel_values:
        panel = _object(raw_panel, "panel")
        identifier = _text(panel.get("panel_id"), "panel_id")
        if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,99}", identifier) is None:
            raise ValueError("panel_id must be a plain identifier")
        stages = _strings(panel.get("stages"), "panel stages", maximum=3)
        if not stages or stages != [stage for stage in STAGE_ORDER if stage in stages]:
            raise ValueError("panel stages must follow the declared stage order")
        if "pairwise-preference" in stages and stages != list(STAGE_ORDER):
            raise ValueError(
                "pairwise panels must include the preceding blind and criterion stages"
            )
        panels.append(
            {
                "panel_id": identifier,
                "stages": stages,
                "ratings_per_artifact": _integer(
                    panel.get("ratings_per_artifact"), "ratings_per_artifact", 1, 20
                ),
                "eligible_animal_ids": _strings(
                    panel.get("eligible_animal_ids"), "eligible_animal_ids"
                ),
                "eligible_interface_strata": _strings(
                    panel.get("eligible_interface_strata"), "eligible_interface_strata"
                ),
            }
        )
    if len({panel["panel_id"] for panel in panels}) != len(panels):
        raise ValueError("panel identifiers must be unique")
    manifest = _object(artifact_manifest, "artifact manifest")
    if set(manifest) != {"schema_version", "artifacts"}:
        raise ValueError("artifact manifest has missing or unexpected fields")
    raw_artifacts = manifest.get("artifacts")
    if manifest.get("schema_version") != "1.0.0" or not isinstance(raw_artifacts, list):
        raise ValueError("artifact manifest requires schema_version 1.0.0 and an artifacts array")
    raw_artifacts = cast("list[Any]", raw_artifacts)
    if len(raw_artifacts) != len(values):
        raise ValueError("the artifact manifest must cover exactly the candidate set")
    by_id = {item.artifact_id: item for item in values}
    artifacts: dict[str, dict[str, Any]] = {}
    task_context: dict[str, tuple[str, str]] = {}
    total_bytes = 0
    for raw in raw_artifacts:
        item = _object(raw, "artifact manifest entry")
        if set(item) != {
            "artifact_id",
            "task_id",
            "path",
            "sha256",
            "byte_length",
            "media_type",
            "prompt",
        }:
            raise ValueError("artifact manifest entry has missing or unexpected fields")
        identifier = _text(item["artifact_id"], "artifact_id")
        if identifier not in by_id or identifier in artifacts:
            raise ValueError("artifact manifest has an unknown or duplicate artifact")
        if item["task_id"] != by_id[identifier].task_id or item["media_type"] != "image/png":
            raise ValueError("artifact task or media type does not match its candidate")
        prompt = item["prompt"]
        if not isinstance(prompt, str) or not prompt.strip() or len(prompt) > 20_000:
            raise ValueError("artifact prompt must be a nonempty bounded string")
        context = (prompt, animals[identifier])
        if task_context.setdefault(item["task_id"], context) != context:
            raise ValueError(
                "artifacts for one task must retain the same prompt and animal identity"
            )
        size = _integer(item["byte_length"], "byte_length", 1, MAX_IMAGE_BYTES)
        total_bytes += size
        if total_bytes > MAX_MEDIA_BYTES:
            raise ValueError("candidate PNG bytes exceed the bounded preparation batch")
        path = _relative_file(artifact_root, item["path"])
        _png_bytes(path, _hash(item["sha256"], "artifact SHA-256"), size)
        artifacts[identifier] = item
    # Reject non-JSON metadata and nonfinite values even in documentary specification fields.
    json.dumps(spec, allow_nan=False)
    return (
        values,
        animals,
        artifacts,
        sorted(panels, key=itemgetter("panel_id")),
        target,
        seed,
        fraction,
    )


def response_schema() -> dict[str, Any]:
    """Describe returned records; receipt/assignment relationships need the verifier too."""
    variants: list[dict[str, Any]] = []
    for stage, fields in STAGE_REQUIRED_FIELDS.items():
        properties: dict[str, Any] = {}
        for name in fields:
            if name.endswith("_1_to_5"):
                properties[name] = {"type": "integer", "minimum": 1, "maximum": 5}
            elif name.endswith("confidence"):
                properties[name] = {"type": "number", "minimum": 0, "maximum": 100}
            elif name == "pairwise_winner":
                properties[name] = {"type": "string", "enum": ["A", "B", "a", "b", "tie"]}
            else:
                properties[name] = {
                    "type": "string",
                    "minLength": 1,
                    "maxLength": 2_000,
                    "pattern": r"\S",
                }
        variants.append(
            {
                "properties": {
                    "stage": {"const": stage},
                    "response": {
                        "type": "object",
                        "required": list(fields),
                        "properties": properties,
                        "additionalProperties": False,
                    },
                }
            }
        )
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "type": "object",
        "required": sorted(_RETURN_FIELDS),
        "additionalProperties": False,
        "properties": {
            **{
                field: {"type": "string", "minLength": 1}
                for field in _RETURN_FIELDS - {"response", "receipt"}
            },
            "rater_hash": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
            "response": {"type": "object"},
            "receipt": {
                "type": "object",
                "additionalProperties": False,
                "required": [
                    "schema_version",
                    "assignment_id",
                    "artifact_id",
                    "stage",
                    "response_hash",
                    "previous_receipt_hash",
                    "receipt_hash",
                ],
                "properties": {
                    "schema_version": {"const": "1.0.0"},
                    **{
                        name: {"type": "string", "minLength": 1}
                        for name in ("assignment_id", "artifact_id", "stage")
                    },
                    **{
                        name: {"type": "string", "pattern": "^sha256:[0-9a-f]{64}$"}
                        for name in ("response_hash", "receipt_hash")
                    },
                    "previous_receipt_hash": {
                        "type": ["string", "null"],
                        "pattern": "^sha256:[0-9a-f]{64}$",
                    },
                },
            },
        },
        "oneOf": variants,
    }


def prepare_human_calibration_study(
    candidates: Iterable[Mapping[str, Any]],
    study_spec: Mapping[str, Any],
    artifact_manifest: Mapping[str, Any],
    *,
    artifact_root: str | Path,
    output_directory: str | Path,
    study_id: str,
    consent_version: str,
    blinding_key: bytes | str,
    protocol_path: str | Path,
    governance_path: str | Path,
) -> dict[str, Any]:
    """Prepare deterministic files for review, without authorizing or collecting ratings.

    Input candidates add animal_id to the existing CalibrationCandidate fields. Every
    artifact manifest entry binds a task, prompt and actual PNG bytes. Input paths and
    all source identities stay in restricted files, never in the blinded export.
    """
    _text(study_id, "study_id")
    _text(consent_version, "consent_version")
    key = blinding_key.encode("utf-8") if isinstance(blinding_key, str) else blinding_key
    if len(key) < 32:
        raise ValueError(
            "blinding_key must contain at least 32 bytes; retain it outside the export"
        )
    output = Path(output_directory)
    if output.exists():
        raise ValueError("preparation output already exists; use a new directory")
    root = Path(artifact_root)
    values, animals, artifacts, panels, target, seed, duplicate_fraction = _inputs(
        candidates, study_spec, artifact_manifest, root
    )
    bindings: dict[str, dict[str, Any]] = {}
    for name, source in (("protocol", protocol_path), ("governance", governance_path)):
        path = Path(source)
        if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= 1_000_000:
            raise ValueError(f"{name} must be an existing nonempty bounded evidence file")
        bindings[name] = {"sha256": file_hash(path), "byte_length": path.stat().st_size}
    design = build_calibration_design(values, target=target, seed=seed)
    selected = {item.candidate.artifact_id: item.candidate for item in design.selections}
    preparation_identity = content_hash(
        {
            "design": design.as_dict(),
            "study_spec": study_spec,
            "consent_version": consent_version,
            "artifacts": [artifacts[identifier] for identifier in sorted(artifacts)],
            "animals": animals,
            "authority_bindings": bindings,
        }
    )

    def alias(kind: str, *parts: str) -> str:
        payload = canonical_json(
            ["pelicanbench-human-study-v1", study_id, preparation_identity, kind, *parts]
        ).encode()
        return f"{kind}-" + hmac.new(key, payload, hashlib.sha256).hexdigest()[:32]

    assignments: list[dict[str, Any]] = []
    eligibility: dict[str, list[str]] = {}
    for panel in panels:
        panel_id = panel["panel_id"]
        eligible = sorted(
            identifier
            for identifier, item in selected.items()
            if (
                not panel["eligible_animal_ids"]
                or animals[identifier] in panel["eligible_animal_ids"]
            )
            and (
                not panel["eligible_interface_strata"]
                or item.interface_stratum in panel["eligible_interface_strata"]
            )
        )
        eligibility[panel_id] = eligible
        base: list[dict[str, Any]] = []
        lookup: dict[tuple[str, int], str] = {}
        for identifier in eligible:
            for slot in range(panel["ratings_per_artifact"]):
                assignment_id = alias("ASG", panel_id, identifier, str(slot))
                lookup[identifier, slot] = assignment_id
                base.append(
                    {
                        "assignment_id": assignment_id,
                        "panel": panel_id,
                        "rater_slot": alias(
                            "SLOT", panel_id, selected[identifier].task_id, str(slot)
                        ),
                        "artifact_id": alias("ITEM", assignment_id),
                        "source_artifact_ids": [identifier],
                        "source_task_id": selected[identifier].task_id,
                        "stages": [
                            stage for stage in panel["stages"] if stage != "pairwise-preference"
                        ],
                        "criterion": None,
                        "repeat_of": None,
                        "prerequisites": [],
                    }
                )
        base.sort(key=lambda item: content_hash([seed, item["assignment_id"]]))
        assignments.extend(base)
        repeat_count = ceil(len(base) * duplicate_fraction)
        for original in base[:repeat_count]:
            identifier = alias("ASG", original["assignment_id"], "repeat")
            assignments.append(
                {
                    **original,
                    "assignment_id": identifier,
                    "artifact_id": alias("ITEM", identifier),
                    "repeat_of": original["assignment_id"],
                    "prerequisites": [original["assignment_id"]],
                }
            )
        if "pairwise-preference" in panel["stages"]:
            for pair in design.pairs:
                if pair.left_artifact_id not in eligible or pair.right_artifact_id not in eligible:
                    continue
                for slot in range(panel["ratings_per_artifact"]):
                    identifier = alias("ASG", panel_id, pair.pair_id, str(slot))
                    assignments.append(
                        {
                            "assignment_id": identifier,
                            "panel": panel_id,
                            "rater_slot": alias("SLOT", panel_id, pair.task_id, str(slot)),
                            "artifact_id": alias("ITEM", identifier),
                            "source_artifact_ids": [pair.left_artifact_id, pair.right_artifact_id],
                            "source_task_id": pair.task_id,
                            "stages": ["pairwise-preference"],
                            "criterion": pair.criterion,
                            "repeat_of": None,
                            "prerequisites": [
                                lookup[pair.left_artifact_id, slot],
                                lookup[pair.right_artifact_id, slot],
                            ],
                        }
                    )
        if len(assignments) > MAX_ASSIGNMENTS:
            raise ValueError("study exceeds the 20,000-assignment offline preparation bound")
    if not assignments:
        raise ValueError("no selected artifact is eligible for a declared panel")
    export_bytes = sum(
        artifacts[source]["byte_length"]
        for item in assignments
        for source in item["source_artifact_ids"]
    )
    if export_bytes > MAX_MEDIA_BYTES:
        raise ValueError("blinded presentation copies exceed the bounded preparation batch")
    for item in assignments:
        item["image_ids"] = [
            alias("IMG", item["assignment_id"], source) for source in item["source_artifact_ids"]
        ]
    by_stage = Counter(stage for item in assignments for stage in item["stages"])
    by_panel = {
        panel["panel_id"]: {
            "eligible_artifacts": len(eligibility[panel["panel_id"]]),
            "assignments": sum(item["panel"] == panel["panel_id"] for item in assignments),
            "stage_responses": sum(
                len(item["stages"]) for item in assignments if item["panel"] == panel["panel_id"]
            ),
            "repeat_assignments": sum(
                item["panel"] == panel["panel_id"] and item["repeat_of"] is not None
                for item in assignments
            ),
        }
        for panel in panels
    }
    counts = {
        "candidate_artifacts": len(values),
        "requested_artifacts": target,
        "selected_artifacts": len(selected),
        "assignments": len(assignments),
        "stage_responses": sum(by_stage.values()),
        "by_stage": dict(sorted(by_stage.items())),
        "by_panel": by_panel,
        "repeat_assignments": sum(item["repeat_of"] is not None for item in assignments),
    }
    readiness: dict[str, Any] = {
        "evidence_level": "E2",
        "collection_authorized": False,
        "empirical_release_claim_permitted": False,
        "counts": counts,
        "blockers": [
            "production-store-and-disclosure-controls-unqualified",
            "consent-and-accessibility-execution-unverified",
        ],
        "limitations": [
            "procedural-blinding-not-independent-custody",
            "selection-does-not-establish-study-authority",
            "file-integrity-is-not-a-rights-or-governance-determination",
            "no-responses-collected",
            "workload-time-and-cost-not-estimated",
        ],
    }
    if len(selected) < target:
        readiness["blockers"].append("candidate-count-below-study-target")
    if any(not eligible for eligible in eligibility.values()):
        readiness["blockers"].append("declared-panel-has-no-eligible-artifacts")
    restricted = {
        "schema_version": "1.0.0",
        "sensitivity": "restricted-study-handoff",
        "study_id": study_id,
        "consent_version": consent_version,
        "seed": seed,
        "input_hashes": {
            "candidates": content_hash(
                [{**asdict(item), "animal_id": animals[item.artifact_id]} for item in values]
            ),
            "study_spec": content_hash(study_spec),
            "artifact_manifest": content_hash([artifacts[key] for key in sorted(artifacts)]),
        },
        "authority_bindings": bindings,
        "blinding_key_commitment": content_hash(key),
        "design": design.as_dict(),
        "artifact_manifest": {
            "schema_version": "1.0.0",
            "artifacts": [artifacts[key] for key in sorted(artifacts)],
        },
        "panels": panels,
        "assignments": assignments,
        "readiness": readiness,
        "repeat_rule": "ceil(eligible artifact assignments per panel * duplicate_fraction); same task/rater slot, each repeat stage follows the corresponding original stage",
        "disclosure_rule": "Lock every original and repeated blind response in a task/rater group before any prompt-aware or pairwise response in that group.",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".human-study-", dir=output.parent) as temporary:
        staging = Path(temporary) / "bundle"
        blinded = staging / "blinded"
        private = staging / "restricted"
        (blinded / "media").mkdir(parents=True)
        private.mkdir(mode=0o700)
        write_json(private / "study-plan.json", restricted)
        write_json(private / "study-spec.json", study_spec)
        for name, source in (("protocol", protocol_path), ("governance", governance_path)):
            payload = Path(source).read_bytes()
            if content_hash(payload) != bindings[name]["sha256"]:
                raise ValueError("authority reference changed during preparation")
            (private / f"{name}.txt").write_bytes(payload)
        public_fields: tuple[str, ...] = (
            "assignment_id",
            "artifact_id",
            "panel",
            "rater_slot",
            "stages",
            "image_ids",
            "criterion",
        )
        public_assignments = [{name: item[name] for name in public_fields} for item in assignments]
        for item in assignments:
            for source, image_id in zip(
                item["source_artifact_ids"], item["image_ids"], strict=True
            ):
                entry = artifacts[source]
                payload = _png_bytes(
                    _relative_file(root, entry["path"]), entry["sha256"], entry["byte_length"]
                )
                (blinded / "media" / f"{image_id}.png").write_bytes(payload)
        write_json(blinded / "assignments.json", public_assignments)
        with (blinded / "assignments.csv").open("w", encoding="utf-8", newline="") as handle:
            writer: csv.DictWriter[str] = csv.DictWriter(
                handle, fieldnames=public_fields, lineterminator="\n"
            )
            writer.writeheader()
            for item in public_assignments:
                writer.writerow(
                    {
                        name: canonical_json(value) if isinstance(value, list) else value
                        for name, value in item.items()
                    }
                )
        write_json(blinded / "response.schema.json", response_schema())
        write_json(
            blinded / "data-dictionary.json",
            {
                "schema_version": "1.0.0",
                "consent_version": consent_version,
                "assignment_id": "Opaque one-rater assignment; separate stages retain this identifier.",
                "artifact_id": "Opaque presentation identity, not an original source identifier.",
                "image_ids": "Ordered PNG presentation aliases; two images use A then B.",
                "rater_slot": "Anonymous worker slot scoped to one panel/task; linked artifacts, stages, repeats and pairs share a rater. The operator may reuse that person for other tasks.",
                "rater_hash": "64 lowercase hexadecimal characters from a salted one-way identifier managed outside this package.",
                "receipt": "Exact CalibrationSession.submit(stage, response).as_dict() receipt; relational validation is mandatory.",
                "text_fields": "Only the declared bounded recognition/defect answers; no participant notes or contact data.",
            },
        )
        write_json(blinded / "readiness.json", readiness)
        (blinded / "participant-information.template.md").write_text(
            "# Participant information — review template, not approved consent\n\n"
            "Task: describe and assess generated visual artifacts in the assigned stages.\n"
            "Responsible institution/contact: <TO COMPLETE>\nCompensation: <TO COMPLETE>\n"
            "Retention and withdrawal window: <TO COMPLETE>\nAccessibility and complaint contact: <TO COMPLETE>\n"
            f"Consent version: {consent_version}\nNo recruitment or collection is authorized by this template.\n",
            encoding="utf-8",
        )
        (private / "store-handoff.md").write_text(
            "# Research-store handoff — preparation only\n\n"
            "Use an existing approved research platform. Do not publish this directory.\n"
            "Review the bound protocol and governance scope, image rights, consent, accessibility, retention and withdrawal controls.\n"
            "Keep raw identities, sampling labels, prompts and repeat links restricted. Raters receive only their assigned images/questions.\n"
            "Assign each task-scoped rater_slot to one authenticated rater; do not reuse a rater for two slots of the same panel/task. Total panel size and allocation remain operator-controlled.\n"
            "Lock all original and repeated blind responses in the same task/rater group before disclosing any prompt for that group. A repeat blind response follows the original blind response, not its prompt-aware response.\n"
            "Enforce corresponding-stage repeat prerequisites and both linked criterion completions before pairwise comparisons.\n"
            "Store original records append-only, with CalibrationSession receipts. Keep recruitment IDs and the pseudonym salt outside the research export.\n"
            "Validate returned JSONL against the retained manifest hash and restricted plan; never derive the trusted hash from returned data.\n"
            "The receipt chain proves byte consistency, not identity, consent execution, time of disclosure or independent human observation.\n",
            encoding="utf-8",
        )
        (staging / "README.md").write_text(
            "# Offline human-calibration preparation\n\n"
            "This package is restricted preparation, not a participant website or publication bundle.\n"
            "The blinded metadata excludes source/model/task names, prompt text, score bands and explicit repeat links.\n"
            "Canonical image bytes remain unchanged; visible identity cues require the scoped study review.\n"
            "Only an approved collection platform may resolve restricted prompts after locked blind responses.\n"
            "E2 only; collection and empirical release remain unauthorized by this output.\n",
            encoding="utf-8",
        )
        for path in private.iterdir():
            path.chmod(0o600)
        inventory = [
            {
                "path": path.relative_to(staging).as_posix(),
                "sha256": file_hash(path),
                "byte_length": path.stat().st_size,
            }
            for path in sorted(staging.rglob("*"))
            if path.is_file()
        ]
        manifest = {
            "schema_version": "1.0.0",
            "sensitivity": "restricted-study-handoff",
            "files": inventory,
            "evidence_level": "E2",
            "collection_authorized": False,
            "empirical_release_claim_permitted": False,
        }
        write_json(staging / "manifest.json", manifest)
        manifest_hash = file_hash(staging / "manifest.json")
        staging.rename(output)
    return {"manifest_hash": manifest_hash, **readiness}


def validate_human_calibration_returns(
    rows: Iterable[Mapping[str, Any]],
    *,
    bundle_directory: str | Path,
    expected_manifest_hash: str,
) -> dict[str, Any]:
    """Validate append-ordered returned rows against an independently retained batch hash.

    A complete valid return is still not proof of recruitment authority or human origin.
    Partial prefix returns expose their missing workload instead of claiming completion.
    """
    root = Path(bundle_directory)
    manifest_path = _relative_file(root, "manifest.json")
    if file_hash(manifest_path) != _hash(expected_manifest_hash, "expected_manifest_hash"):
        raise ValueError("preparation manifest does not match the independently retained hash")
    manifest = _object(read_json(manifest_path), "preparation manifest")
    expected_files = {"manifest.json"}
    for raw in manifest["files"]:
        item = _object(raw, "manifest file")
        path = _relative_file(root, item["path"])
        if (
            item["path"] in expected_files
            or path.stat().st_size != item["byte_length"]
            or file_hash(path) != item["sha256"]
        ):
            raise ValueError("preparation bundle file is duplicate or changed")
        expected_files.add(item["path"])
    actual_files = {
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file() or path.is_symlink()
    }
    if actual_files != expected_files:
        raise ValueError("preparation bundle contains missing or unexpected files")
    plan = _object(read_json(root / "restricted/study-plan.json"), "restricted study plan")
    assignments = {item["assignment_id"]: item for item in plan["assignments"]}
    values = list(islice(rows, 3 * MAX_ASSIGNMENTS + 1))
    if not values or len(values) > 3 * MAX_ASSIGNMENTS:
        raise ValueError("returned records must contain a nonempty bounded batch")
    slot_raters: dict[str, str] = {}
    rater_slots: dict[tuple[str, str, str], str] = {}
    bound_rows: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for raw in values:
        row = _object(raw, "returned response")
        if frozenset(row) != _RETURN_FIELDS:
            raise ValueError("returned response has missing or unexpected fields")
        identifier = _text(row["assignment_id"], "assignment_id")
        assignment = assignments.get(identifier)
        if assignment is None:
            raise ValueError("returned response references an unknown assignment")
        if (
            row["artifact_id"] != assignment["artifact_id"]
            or row["panel"] != assignment["panel"]
            or row["consent_version"] != plan["consent_version"]
            or row["stage"] not in assignment["stages"]
        ):
            raise ValueError(
                "returned artifact, panel, consent or stage does not match its assignment"
            )
        rater = row["rater_hash"]
        if not isinstance(rater, str) or re.fullmatch(r"[0-9a-f]{64}", rater) is None:
            raise ValueError("rater_hash must be a lowercase SHA-256 pseudonym")
        slot = assignment["rater_slot"]
        if (
            slot_raters.setdefault(slot, rater) != rater
            or rater_slots.setdefault(
                (assignment["panel"], assignment["source_task_id"], rater), slot
            )
            != slot
        ):
            raise ValueError(
                "rater ownership changed or one rater occupies multiple panel slots for the same task"
            )
        bound_rows.append((row, assignment))
    pending_blind: dict[tuple[str, str], set[str]] = {}
    for item in assignments.values():
        if "blind-recognition" in item["stages"] and item["rater_slot"] in slot_raters:
            group = (slot_raters[item["rater_slot"]], item["source_task_id"])
            pending_blind.setdefault(group, set()).add(item["assignment_id"])
    sessions: dict[str, CalibrationSession] = {}
    counts: Counter[str] = Counter()
    canonical_rows: list[dict[str, Any]] = []
    for row, assignment in bound_rows:
        identifier = row["assignment_id"]
        group = (row["rater_hash"], assignment["source_task_id"])
        if row["stage"] != "blind-recognition" and pending_blind.get(group):
            raise ValueError(
                "all same-task original and repeat blind responses must be locked before prompt disclosure"
            )
        for prerequisite in assignment["prerequisites"]:
            previous = sessions.get(prerequisite)
            if previous is None or (
                row["stage"] not in previous.completed_stages
                if assignment["repeat_of"]
                else previous.next_stage is not None
            ):
                raise ValueError("assignment prerequisites have not been completed")
        session = sessions.setdefault(
            identifier,
            CalibrationSession(identifier, assignment["artifact_id"], tuple(assignment["stages"])),
        )
        receipt = session.submit(row["stage"], _object(row["response"], "stage response"))
        if _object(row["receipt"], "stage receipt") != receipt.as_dict():
            raise ValueError("returned stage receipt does not match its response and receipt chain")
        if row["stage"] == "blind-recognition":
            pending_blind[group].remove(identifier)
        counts[row["stage"]] += 1
        canonical_rows.append(row)
    missing = [
        {
            "assignment_id": identifier,
            "stages": [
                stage
                for stage in assignment["stages"]
                if identifier not in sessions or stage not in sessions[identifier].completed_stages
            ],
        }
        for identifier, assignment in sorted(assignments.items())
        if identifier not in sessions or sessions[identifier].next_stage is not None
    ]
    return {
        "schema_version": "1.0.0",
        "valid": True,
        "complete": not missing,
        "preparation_manifest_hash": expected_manifest_hash,
        "returned_records_hash": content_hash(canonical_rows),
        "records_received": len(values),
        "by_stage": dict(sorted(counts.items())),
        "raters": len(set(slot_raters.values())),
        "missing_assignments": missing,
        "evidence_level": "E2",
        "collection_authorized": False,
        "empirical_release_claim_permitted": False,
        "limitations": [
            "integrity-does-not-authenticate-human-origin-or-consent-execution",
            "no-empirical-promotion",
        ],
    }


__all__ = [
    "prepare_human_calibration_study",
    "response_schema",
    "validate_human_calibration_returns",
]
