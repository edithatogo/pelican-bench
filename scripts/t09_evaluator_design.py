#!/usr/bin/env python3
"""Outcome-free, advisory evaluator allocation and covariance-rank diagnostics."""

from __future__ import annotations

import argparse
import hashlib
import itertools
import json
from collections import Counter, defaultdict
from dataclasses import dataclass
from operator import itemgetter
from pathlib import Path
from typing import Any

import numpy as np

from pelicanbench.protocol import verify_study_protocol

PANEL = "pelicanbench-interface-confirmatory-v1"
ROLES = ("blind-open-set", "prompt-aware-atomic")
ANCHORS = {
    "benchmark/protocol/v1-study-lock.json": "26b39d9699e92c5cd7e96ab148971a68d955a6cd8c907f7c10c47a727e687d2a",
    "benchmark/protocol/archive/v1-study-lock-r10.json": "31f3f49091aa88dedc3776f035cd9fbfac5e47fdd33a6434cbc422094ac92d59",
    "benchmark/tasks/v1-candidate.jsonl": "ff1702201c02d92171b88ab9d6c70ae28e9a517a9fe5e0422bc28797691e40a2",
    "benchmark/models/prospective-panel.json": "4da4af3acdad0a786fafa88455a96d21a3c7a67b2e0e04e871575f1dd509bc2d",
    "benchmark/judges/prospective-panel.json": "584b834d228b6172d2a47a87feccb8be8a2daec47f5f93f588e66e8116a48fd2",
    "benchmark/evidence/snapshots/prospective-pilot-plan-cells.jsonl": "aa992e16bab6ad86a7bd6ab20f30ddb172d1d6895ee07631da342e31c1bb368e",
}
PROJECTION_SHA256 = "e857606c63bb0dffd253cb8d1316aed350c3f6ef6af5cd1e55f826f71a40d208"
MAX_ROWS = 8192
TOLERANCE = 1e-10
RESERVE_FAMILY = "advisory-reserve-family"


@dataclass(frozen=True, order=True)
class Artifact:
    identity: str
    model: str
    animal: str
    object: str
    interface: str
    prompt: str
    scenario: str
    replicate: int


Assignment = tuple[Artifact, str, str]


def digest(value: Any) -> str:
    return hashlib.sha256(
        json.dumps(value, separators=(",", ":"), sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def load_frozen(root: Path) -> tuple[list[Artifact], dict, dict]:
    """Read the exact received public design inputs; no outcomes are admitted."""
    documents = {}
    for path, expected in ANCHORS.items():
        data = (root / path).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"frozen design input changed: {path}")
        documents[path] = (
            [json.loads(line) for line in data.splitlines()]
            if path.endswith(".jsonl")
            else json.loads(data)
        )
    # The archived r10 digest establishes history, not the current protocol.
    verification = verify_study_protocol(root, documents["benchmark/protocol/v1-study-lock.json"])
    if not verification.valid:
        raise ValueError(f"r11 protocol verification failed: {verification.as_dict()}")
    tasks = {t["task_id"]: t for t in documents["benchmark/tasks/v1-candidate.jsonl"]}
    rows = []
    for cell in documents["benchmark/evidence/snapshots/prospective-pilot-plan-cells.jsonl"]:
        if cell["task_panel_id"] != PANEL:
            continue
        task = tasks[cell["task_id"]]
        if task["scenario_id"] != cell["scenario_id"] or task["prompt_id"] != cell["prompt_id"]:
            raise ValueError("task and allocation identity differ")
        rows.append(
            Artifact(
                cell["cell_id"],
                cell["model_id"],
                task["animal"]["id"],
                task["mobile_object"]["id"],
                task["metadata"]["interface_stratum"],
                task["metadata"]["prompt_variant"],
                cell["scenario_id"],
                cell["replicate"],
            )
        )
    rows.sort()
    projection = [
        [r.identity, r.model, r.animal, r.object, r.interface, r.prompt, r.scenario, r.replicate]
        for r in rows
    ]
    if len(rows) != 1152 or digest(projection) != PROJECTION_SHA256:
        raise ValueError("primary artifact projection differs")
    return (
        rows,
        documents["benchmark/judges/prospective-panel.json"],
        documents["benchmark/models/prospective-panel.json"],
    )


def assign(
    artifacts: list[Artifact], panel: dict[str, str], *, mode: str, overlap: int = 1
) -> list[Assignment]:
    """Assign one role only; hypothetical slots never denote real qualified endpoints."""
    modes = {"frozen", "one-family-rotation", "rotation", "overlap", "reserve-overlap"}
    if mode not in modes:
        raise ValueError("unknown allocation mode")
    if type(overlap) is not int or not 1 <= overlap <= 6:
        raise ValueError("overlap must be 1..6 per six-artifact stratum")
    if not 2 <= len(panel) <= 6 or len(set(panel.values())) != len(panel):
        raise ValueError("each family must have a distinct incumbent evaluator")
    if RESERVE_FAMILY in panel or any(x.startswith("advisory-slot:") for x in panel.values()):
        raise ValueError("reserved hypothetical evaluator identity")
    if not artifacts or len(artifacts) > 1152:
        raise ValueError("artifact inventory outside design bound")
    if len({a.identity for a in artifacts}) != len(artifacts):
        raise ValueError("duplicate artifact identity")
    strata: dict[tuple[str, str, str], list[Artifact]] = defaultdict(list)
    scenarios = {}
    interfaces = {}
    for a in artifacts:
        key = (a.animal, a.object)
        if scenarios.setdefault(key, a.scenario) != a.scenario:
            raise ValueError("inconsistent scenario within animal/object")
        if interfaces.setdefault(a.object, a.interface) != a.interface:
            raise ValueError("inconsistent object/interface")
        strata[a.model, a.animal, a.object].append(a)
    if len(set(scenarios.values())) != len(scenarios):
        raise ValueError("scenario identity reused across cells")
    expected = set(
        itertools.product(
            *(
                sorted({getattr(a, name) for a in artifacts})
                for name in ("model", "animal", "object")
            )
        )
    )
    prompts = sorted({a.prompt for a in artifacts})
    if set(strata) != expected or len(prompts) != 2:
        raise ValueError("complete factorial strata and two prompts required")
    slots = dict(panel)
    if mode == "reserve-overlap":
        slots[RESERVE_FAMILY] = "advisory-slot:reserve:1"
    rows = []
    for index, (_, values) in enumerate(sorted(strata.items())):
        ordered = sorted(values, key=lambda a: (a.prompt, a.replicate))
        if [(a.prompt, a.replicate) for a in ordered] != list(
            itertools.product(prompts, (1, 2, 3))
        ):
            raise ValueError("complete two-prompt, three-replicate stratum required")
        for f, (family, incumbent) in enumerate(sorted(slots.items())):
            second = f"advisory-slot:{family}:2"
            for j, a in enumerate(ordered):
                rotate = mode == "rotation" or (mode == "one-family-rotation" and f == 0)
                if rotate and (j + index + f) % 2:
                    rows.append((a, family, second))
                else:
                    rows.append((a, family, incumbent))
                if mode in {"overlap", "reserve-overlap"} and (j + index + f) % 6 < overlap:
                    rows.append((a, family, second))
    return sorted(rows)


def diagnose(rows: list[Assignment], structure: str) -> dict[str, Any]:
    """Independent projected-incidence rank reference, not a fit or estimator.

    Object dummies span the existing nested interface/object main effects.
    The projected cross-incidence formula is an independent calculation of the
    Gram of residualized covariance kernels. No n-by-n kernel is allocated.
    """
    if structure not in {"family-plus-random", "fixed-evaluator", "pooled-random"}:
        raise ValueError("unknown effect structure")
    if len(rows) != len(set(rows)):
        raise ValueError("duplicate rating assignment")
    families = {}
    for _, family, evaluator in rows:
        if families.setdefault(evaluator, family) != family:
            raise ValueError("evaluator assigned to multiple families")
    n = len(rows)
    if not 2 <= n <= MAX_ROWS:
        return {"estimable": False, "reason": "observation-bound", "rows": n}
    fields = {
        name: [getattr(a, name) for a, _, _ in rows]
        for name in ("model", "animal", "object", "interface", "prompt", "scenario", "identity")
    }
    fields["family"] = [f for _, f, _ in rows]
    fields["evaluator"] = [e for _, _, e in rows]

    def dummies(name):
        values = np.asarray(fields[name])
        return [(values == level).astype(float) for level in sorted(set(values))[1:]]

    model = dummies("model")
    interface = dummies("interface")
    target = np.asarray(
        [a.animal == "pelican" and a.object == "bicycle" for a, _, _ in rows], dtype=float
    )
    columns = [
        np.ones(n),
        *model,
        *dummies("animal"),
        *dummies("object"),
        *dummies("prompt"),
        *[m * i for m in model for i in interface],
        target,
        *[m * target for m in model],
    ]
    if structure == "family-plus-random":
        columns += dummies("family")
    elif structure == "fixed-evaluator":
        columns += dummies("evaluator")
    x = np.column_stack(columns)
    singular = np.linalg.svd(x, compute_uv=False)
    p = x.shape[1]
    if len(singular) != p or singular[-1] <= TOLERANCE * singular[0] or n - p < 2:
        return {"estimable": False, "reason": "fixed-design-rank", "rows": n}
    q = np.linalg.qr(x, mode="reduced")[0]
    group_names = ["scenario", "identity"]
    if structure != "fixed-evaluator":
        group_names.append("evaluator")
    groups = []
    for name in group_names:
        _, codes = np.unique(fields[name], return_inverse=True)
        levels = int(codes.max()) + 1
        sums = np.column_stack([np.bincount(codes, weights=c, minlength=levels) for c in q.T])
        groups.append((codes, sums, levels))
    gram = np.zeros((len(groups) + 1, len(groups) + 1))
    gram[0, 0] = n - p
    for i, (codes, sums, levels) in enumerate(groups, 1):
        trace = n - float(np.sum(sums**2))
        if trace <= n * TOLERANCE:
            return {
                "estimable": False,
                "reason": f"absorbed-{group_names[i - 1]}",
                "rows": n,
                "fixed_columns": p,
            }
        gram[i, 0] = gram[0, i] = trace
        for j, (other, other_sums, other_levels) in enumerate(groups[:i], 1):
            cross = np.bincount(codes * other_levels + other, minlength=levels * other_levels)
            residual = cross.reshape(levels, other_levels) - sums @ other_sums.T
            gram[i, j] = gram[j, i] = float(np.sum(residual**2))
    scales = np.sqrt(np.diag(gram))
    eigenvalues = np.linalg.eigvalsh(gram / np.outer(scales, scales))
    estimable = bool(eigenvalues[0] > TOLERANCE * eigenvalues[-1])
    return {
        "estimable": estimable,
        "reason": "full-projected-rank" if estimable else "covariance-rank",
        "rows": n,
        "fixed_columns": p,
        "covariance_components": len(gram),
        "minimum_normalized_gram_eigenvalue": float(eigenvalues[0]),
    }


def native_rank(rows: list[Assignment], structure: str) -> bool:
    """Cross-check the unchanged repository validator for supported structures."""
    from pelicanbench import crossed_candidate, crossed_scalable

    root = Path(__file__).resolve().parents[1]
    for module in (crossed_candidate, crossed_scalable):
        expected = root / "src/pelicanbench" / (module.__name__.split(".")[-1] + ".py")
        if Path(module.__file__).resolve() != expected.resolve():
            raise ValueError("native design import differs from selected checkout")
    CrossedObservation = crossed_candidate.CrossedObservation
    CrossedSpecification = crossed_candidate.CrossedSpecification
    prepare_design = crossed_scalable.prepare_design

    if structure not in {"family-plus-random", "pooled-random"}:
        raise ValueError("unsupported native effect structure")
    observations = [
        CrossedObservation(
            observation_id=f"{a.identity}/{e}",
            artifact_id=a.identity,
            model_id=a.model,
            animal=a.animal,
            mobile_object=a.object,
            interface_class=a.interface,
            prompt_formulation=a.prompt,
            scenario_id=a.scenario,
            replicate=a.replicate,
            evaluator_id=e,
            evaluator_group=f if structure == "family-plus-random" else "pooled",
            occasion_id="allocation-only",
            outcome=0.0,
            outcome_id="design-only-placeholder",
            task_panel=PANEL,
            condition_id="allocation-only",
            wave_id="allocation-only",
            assessment_kind="automatic",
        )
        for a, f, e in rows
    ]
    try:
        prepare_design(
            observations,
            CrossedSpecification(
                outcome_id="design-only-placeholder",
                assessment_kind="automatic",
                target_interaction=("pelican", "bicycle"),
            ),
        )
    except ValueError as error:
        if not any(
            s in str(error)
            for s in (
                "absorbed",
                "rank deficient",
                "unidentified",
                "grouped candidate requires 2..8192 observations",
            )
        ):
            raise
        return False
    return True


def compare(artifacts: list[Artifact], panel: dict[str, str], minimum: int) -> dict[str, Any]:
    """Enumerate bounded alternatives and measure workload and robustness."""
    if type(minimum) is not int or not 2 <= minimum <= len(panel):
        raise ValueError("invalid minimum role family count")
    base = set(assign(artifacts, panel, mode="frozen"))
    options = []
    for mode, overlap in (
        ("frozen", 1),
        ("one-family-rotation", 1),
        ("rotation", 1),
        ("overlap", 1),
        ("overlap", 3),
        ("overlap", 6),
        ("reserve-overlap", 1),
    ):
        rows = assign(artifacts, panel, mode=mode, overlap=overlap)
        families = sorted({f for _, f, _ in rows})
        per_eval = Counter(e for _, _, e in rows)
        inventory = {f: sorted({e for _, family, e in rows if family == f}) for f in families}
        dropouts = {}
        for f in families:
            retained = [r for r in rows if r[1] != f]
            dropouts[f] = diagnose(retained, "family-plus-random") | {
                "minimum_families_met": len(families) - 1 >= minimum,
            }
        excluded = [r for r in rows if r[0].model.split("/", 1)[0] != r[1]]
        diversity = defaultdict(set)
        for a, f, _ in excluded:
            diversity[a.identity].add(f)
        options.append(
            {
                "mode": mode,
                "overlap_per_stratum": overlap if "overlap" in mode else 0,
                "ratings": len(rows),
                "additional_ratings": len(rows) - len(base),
                "incumbent_ratings_retained": len(set(rows) & base),
                "baseline_ratings": len(base),
                "evaluator_load": dict(sorted(per_eval.items())),
                "family_slots": inventory,
                "all_families_replicated": all(len(v) >= 2 for v in inventory.values()),
                "rank": diagnose(rows, "family-plus-random"),
                "leave_one_family_out": dropouts,
                "same_family_excluded": diagnose(excluded, "family-plus-random")
                | {
                    "minimum_families_met_for_every_artifact": all(
                        len(diversity[a.identity]) >= minimum for a in artifacts
                    ),
                },
                "assignment_sha256": digest([[a.identity, f, e] for a, f, e in rows]),
            }
        )
    eligible = [
        o
        for o in options
        if o["incumbent_ratings_retained"] == len(base)
        and o["all_families_replicated"]
        and o["rank"]["estimable"]
        and o["overlap_per_stratum"] >= 1
    ]
    robust = [
        o
        for o in eligible
        if all(
            d["estimable"] and d["minimum_families_met"] for d in o["leave_one_family_out"].values()
        )
        and o["same_family_excluded"]["estimable"]
        and o["same_family_excluded"]["minimum_families_met_for_every_artifact"]
    ]

    def minimum_workload(candidates):
        if not candidates:
            return None
        return min(candidates, key=itemgetter("ratings", "assignment_sha256"))["assignment_sha256"]

    return {
        "minimum_families": minimum,
        "baseline_ratings": len(base),
        "options": options,
        "fixed_evaluator_only": diagnose(sorted(base), "fixed-evaluator"),
        "pooled_random_only": diagnose(sorted(base), "pooled-random"),
        "minimum_workload": {
            "retain_incumbents": minimum_workload(eligible),
            "retain_incumbents_and_family_sensitivity": minimum_workload(robust),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    artifacts, judges, _ = load_frozen(root)
    roles = {}
    for role in ROLES:
        panel = {j["family"]: j["judge_id"] for j in judges["judges"] if role in j["roles"]}
        if len(panel) != sum(role in j["roles"] for j in judges["judges"]):
            raise ValueError("received role is not a singleton-family panel")
        result = compare(artifacts, panel, judges["minimum_families_by_role"][role])
        base = assign(artifacts, panel, mode="frozen")
        if native_rank(base, "pooled-random") != result["pooled_random_only"]["estimable"]:
            raise ValueError("pooled random rank disagreement")
        result["pooled_random_only"]["native_rank_agrees"] = True
        for option in result["options"]:
            rows = assign(
                artifacts, panel, mode=option["mode"], overlap=option["overlap_per_stratum"] or 1
            )
            native = native_rank(rows, "family-plus-random")
            if native != option["rank"]["estimable"]:
                raise ValueError("native and independent covariance rank disagree")
            option["native_rank_agrees"] = True
        roles[role] = result
    report = {
        "schema_version": "pelicanbench.t09-evaluator-design.v1",
        "input_sha256": ANCHORS,
        "primary_projection_sha256": PROJECTION_SHA256,
        "primary_artifacts": len(artifacts),
        "source_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "roles": roles,
        "outcomes_measured_or_fitted": False,
        "actual_evaluators_qualified": False,
        "prospective_allocation_qualified": False,
        "confirmatory_eligible": False,
    }
    with args.output.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
