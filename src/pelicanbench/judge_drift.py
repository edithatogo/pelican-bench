"""Matched judge-score drift diagnostics outside the frozen calibration implementation."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from itertools import islice
from re import fullmatch
from typing import Any

from .io import canonical_json, content_hash
from .judge_calibration import (
    _integer,
    _paired_task_contrast,
    _probability,
    analyse_judge_sensitivity,
)


def _drift_hash(value: Any, field: str) -> str:
    if not isinstance(value, str) or fullmatch(r"sha256:[0-9a-f]{64}", value) is None:
        raise ValueError(f"{field} must be a lowercase SHA-256 content hash")
    return value


def _drift_contrast(
    pairs: list[tuple[str, float]], *, samples: int, seed: int, tolerance: float
) -> dict[str, Any]:
    result = _paired_task_contrast(pairs, samples=samples, seed=seed)
    interval = result["interval"]
    result["status"] = (
        "unavailable"
        if interval is None
        else "diagnostic-shift"
        if interval[0] > tolerance or interval[1] < -tolerance
        else "within-tolerance"
        if interval[0] >= -tolerance and interval[1] <= tolerance
        else "uncertain"
    )
    return result


def analyse_judge_drift(
    baseline: Iterable[Mapping[str, Any]],
    current: Iterable[Mapping[str, Any]],
    panel: Mapping[str, Any],
    canary_manifest: Mapping[str, Any],
    *,
    baseline_protocol_hash: str,
    current_protocol_hash: str,
    bootstrap_samples: int = 2_000,
    seed: int = 20260803,
    maximum_absolute_shift: float = 0.05,
) -> dict[str, Any]:
    """Describe matched score changes; this neither calibrates nor promotes a judge.

    Protocol, render and question bindings must remain unchanged. Judge revisions
    may change but panel membership/family definitions remain fixed. Each judge's
    contrast uses its matched artifacts; family/panel contrasts use only panels
    complete in both periods. Intervals resample whole tasks, conditional on this
    panel and these artifacts, and are diagnostic rather than simultaneous bounds.
    """
    protocol = _drift_hash(baseline_protocol_hash, "baseline_protocol_hash")
    if protocol != _drift_hash(current_protocol_hash, "current_protocol_hash"):
        raise ValueError("drift requires the same protocol hash in both periods")
    samples = _integer(bootstrap_samples, "bootstrap_samples", 100, 20_000)
    seed = _integer(seed, "seed", 0)
    tolerance = _probability(maximum_absolute_shift, field="maximum_absolute_shift")
    periods = [list(islice(values, 20_001)) for values in (baseline, current)]
    count = sum(map(len, periods))
    if not count:
        raise ValueError("drift requires at least one observation")
    if count > 20_000 or count * samples > 20_000_000:
        raise ValueError("drift exceeds its bounded observation/bootstrap work limit")
    reports = [
        analyse_judge_sensitivity(
            values, panel, canary_manifest, bootstrap_samples=samples, seed=seed
        )
        if values
        else {"strata": []}
        for values in periods
    ]
    renders: dict[tuple[str, str], str] = {}
    questions: dict[tuple[str, str, str, str], str] = {}
    generators: dict[tuple[str, str], str | None] = {}
    keyed: list[dict[tuple[str, str, str, str, str], Mapping[str, Any]]] = []
    revisions: list[dict[str, str]] = []
    for values in periods:
        indexed: dict[tuple[str, str, str, str, str], Mapping[str, Any]] = {}
        revision: dict[str, str] = {}
        for row in values:
            artifact = (row["task_id"], row["artifact_id"])
            question = (row["role"], row["dimension"], *artifact)
            render_hash = _drift_hash(row.get("render_hash"), "render_hash")
            question_hash = _drift_hash(row.get("question_set_hash"), "question_set_hash")
            if (
                renders.setdefault(artifact, render_hash) != render_hash
                or questions.setdefault(question, question_hash) != question_hash
                or generators.setdefault(artifact, row.get("generator_family"))
                != row.get("generator_family")
            ):
                raise ValueError("drift render/question/generator binding changed")
            indexed[row["judge_id"], *question] = row
            revision[row["judge_id"]] = row["judge_revision"]
        keyed.append(indexed)
        revisions.append(revision)
    metadata = {item["judge_id"]: item for item in panel["judges"]}
    strata_by_period = [
        {(item["role"], item["dimension"]): item for item in report["strata"]} for report in reports
    ]
    strata: list[dict[str, Any]] = []
    for role, dimension in sorted(set(strata_by_period[0]) | set(strata_by_period[1])):
        judges = sorted(key for key, item in metadata.items() if role in item["roles"])
        families = sorted({metadata[judge]["family"] for judge in judges})
        judge_changes = []
        for judge in judges:
            rows = [
                {key[3:]: row for key, row in values.items() if key[:3] == (judge, role, dimension)}
                for values in keyed
            ]
            matched = sorted(set(rows[0]) & set(rows[1]))
            judge_changes.append(
                {
                    "judge_id": judge,
                    "unmatched_baseline_observations": len(rows[0]) - len(matched),
                    "unmatched_current_observations": len(rows[1]) - len(matched),
                    **_drift_contrast(
                        [
                            (key[0], float(rows[1][key]["score"]) - float(rows[0][key]["score"]))
                            for key in matched
                        ],
                        samples=samples,
                        seed=seed,
                        tolerance=tolerance,
                    ),
                }
            )
        complete = [
            {
                (item["task_id"], item["artifact_id"]): item
                for item in values.get((role, dimension), {}).get("scores", [])
            }
            for values in strata_by_period
        ]
        matched = sorted(set(complete[0]) & set(complete[1]))
        strata.append(
            {
                "role": role,
                "dimension": dimension,
                "matched_complete_artifacts": len(matched),
                "unmatched_baseline_complete_artifacts": len(complete[0]) - len(matched),
                "unmatched_current_complete_artifacts": len(complete[1]) - len(matched),
                "judges": judge_changes,
                "families": [
                    {
                        "family": family,
                        **_drift_contrast(
                            [
                                (
                                    key[0],
                                    complete[1][key]["by_family"][family]
                                    - complete[0][key]["by_family"][family],
                                )
                                for key in matched
                            ],
                            samples=samples,
                            seed=seed,
                            tolerance=tolerance,
                        ),
                    }
                    for family in families
                ],
                "panel": _drift_contrast(
                    [
                        (key[0], complete[1][key]["panel_mean"] - complete[0][key]["panel_mean"])
                        for key in matched
                    ],
                    samples=samples,
                    seed=seed,
                    tolerance=tolerance,
                ),
            }
        )
    return {
        "schema_version": "1.0.0",
        "evidence_context": "diagnostic-only",
        "evidence_level": "E2",
        "empirical_release_claim_permitted": False,
        "production_eligible": False,
        "limitations": [
            "mean-score-shifts-can-hide-cancelling-artifact-changes-or-rank-reversals",
            "within-tolerance-does-not-certify-stable-ordering-or-distribution",
        ],
        "protocol_hash": protocol,
        "panel_hash": content_hash(panel),
        "canary_manifest_hash": content_hash(canary_manifest),
        "baseline_observations": len(periods[0]),
        "current_observations": len(periods[1]),
        "baseline_observation_hash": content_hash(sorted(periods[0], key=canonical_json)),
        "current_observation_hash": content_hash(sorted(periods[1], key=canonical_json)),
        "judge_revisions": [
            {
                "judge_id": judge,
                "baseline_revision": revisions[0].get(judge),
                "current_revision": revisions[1].get(judge),
                "changed": revisions[0][judge] != revisions[1][judge]
                if judge in revisions[0] and judge in revisions[1]
                else None,
            }
            for judge in sorted(metadata)
        ],
        "method": {
            "contrast": "current-minus-baseline",
            "aggregation": "equal-family/equal-judge-within-family/matched-complete-panels",
            "uncertainty": "paired-equal-task-percentile-bootstrap",
            "confidence_level": 0.95,
            "bootstrap_samples": samples,
            "seed": seed,
            "maximum_absolute_shift": tolerance,
            "scope": "conditional-on-declared-panel-and-matched-artifacts",
            "simultaneous_intervals": False,
        },
        "strata": strata,
    }


__all__ = ["analyse_judge_drift"]
