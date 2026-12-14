"""Fail-closed evaluation of judge-panel calibration observations."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from math import isfinite
from typing import Any

from .coercion import parse_bool
from .io import content_hash
from .semantic import VerifiedCalibrationReceipt


def _probability(value: Any, *, field: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{field} must be a finite probability within [0,1]")
    selected = float(value)
    if not isfinite(selected) or not 0 <= selected <= 1:
        raise ValueError(f"{field} must be a finite probability within [0,1]")
    return selected


def evaluate_judge_panel(
    observations: Iterable[Mapping[str, Any]],
    policy: Mapping[str, Any],
    *,
    require_empirical: bool = False,
    verified_calibration: VerifiedCalibrationReceipt | None = None,
) -> dict[str, Any]:
    """Evaluate observed judges; only approved, hash-bound human evidence can qualify.

    A numeric agreement threshold is reported independently from empirical admission.
    Synthetic and unverified rows remain E2 even when all their thresholds pass.
    """
    rows = [dict(row) for row in observations]
    if not rows:
        raise ValueError("judge calibration observations cannot be empty")
    require_empirical = parse_bool(require_empirical, field="require_empirical")
    by_judge: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        judge_id = row["judge_id"]
        if not isinstance(judge_id, str) or not judge_id.strip():
            raise ValueError("judge_id must be a nonempty string")
        by_judge[judge_id].append(row)
    minimum = _probability(policy["minimum_human_agreement"], field="minimum_human_agreement")
    verified = bool(verified_calibration and verified_calibration.permits_observations(rows))
    judges: list[dict[str, Any]] = []
    for judge_id in sorted(by_judge):
        values = by_judge[judge_id]
        agreement = sum(
            _probability(row["human_agreement"], field="human_agreement") for row in values
        ) / len(values)
        # Parse every field before reducing, so a false early gate cannot hide a
        # malformed later value through short-circuit evaluation.
        positive_gates = [
            parse_bool(row[key], field=key)
            for row in values
            for key in ("schema_valid", "output_complete", "source_independent", "task_correct")
        ]
        leakage = [parse_bool(row["prompt_leakage"], field="prompt_leakage") for row in values]
        technical = all(positive_gates) and not any(leakage)
        threshold_met = agreement >= minimum
        empirical = verified and threshold_met
        judges.append(
            {
                "judge_id": judge_id,
                "observations": len(values),
                "mean_human_agreement": round(agreement, 6),
                "technical_gates_passed": technical,
                "human_agreement_threshold_met": threshold_met,
                "empirical_gate_passed": empirical,
                "qualified": technical and (empirical if require_empirical else True),
            }
        )
    panel_technical = all(item["technical_gates_passed"] for item in judges)
    panel_empirical = panel_technical and all(item["empirical_gate_passed"] for item in judges)
    fixture = any(
        marker in judge_id.casefold()
        for judge_id in by_judge
        for marker in ("fixture", "synthetic", "mock")
    )
    return {
        "schema_version": "1.1.0",
        "observation_count": len(rows),
        "observation_hash": content_hash(rows),
        "require_empirical": require_empirical,
        "judges": judges,
        "panel_technically_qualified": panel_technical,
        "panel_empirical_threshold_met": all(
            item["human_agreement_threshold_met"] for item in judges
        ),
        "panel_empirically_qualified": panel_empirical,
        "panel_qualified": all(item["qualified"] for item in judges),
        "evidence_context": (
            "empirical-human-calibration"
            if verified
            else "synthetic-fixture"
            if fixture
            else "unverified"
        ),
        "evidence_level": "E3" if panel_empirical else "E2",
        "empirical_release_claim_permitted": panel_empirical,
        "calibration_receipt_hash": (
            verified_calibration.receipt_hash if verified and verified_calibration else None
        ),
    }


__all__ = ["evaluate_judge_panel"]
