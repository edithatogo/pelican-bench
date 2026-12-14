"""Bounded binary-outcome design sensitivity under explicit simulation assumptions."""

from __future__ import annotations

from collections.abc import Mapping
from math import isfinite
from statistics import NormalDist
from typing import Any

import numpy as np

from .design_assurance import wilson_interval
from .io import content_hash

_REQUIRED_ASSUMPTIONS = (
    "tasks_per_model",
    "baseline_probability",
    "effect_size",
    "intraclass_correlation",
    "failure_probability",
    "simulations",
)


def _integer(value: Any, name: str, minimum: int, maximum: int) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be an integer within [{minimum}, {maximum}]")
    return value


def _number(value: Any, name: str, lower: float, upper: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    value = float(value)
    if not isfinite(value) or not lower <= value <= upper:
        raise ValueError(f"{name} must be within [{lower}, {upper}]")
    return value


def _simulate_test(
    *,
    seed: int,
    replicates: int,
    simulations: int,
    tasks: int,
    baseline: float,
    effect: float,
    correlation: float,
    failure: float,
    alpha: float,
    null: bool,
) -> dict[str, Any]:
    """Compare two independent groups using variation between complete task clusters."""
    rng = np.random.Generator(
        np.random.PCG64(np.random.SeedSequence([seed, replicates, int(null)]))
    )
    critical = NormalDist().inv_cdf(1 - alpha / 2)
    rejected = underidentified = retained_failures = 0
    batch_size = max(1, min(256, 65_536 // tasks))
    for start in range(0, simulations, batch_size):
        shape = (min(batch_size, simulations - start), tasks)
        groups = []
        for probability in (baseline, baseline if null else baseline + effect):
            if correlation == 0:
                probabilities = np.full(shape, probability)
            elif correlation == 1:
                probabilities = rng.binomial(1, probability, size=shape)
            else:
                concentration = 1 / correlation - 1
                probabilities = rng.beta(
                    probability * concentration, (1 - probability) * concentration, size=shape
                )
            valid = rng.binomial(replicates, 1 - failure, size=shape)
            retained_failures += int((replicates - valid).sum())
            # Failed generations remain zero outcomes in the original denominator.
            groups.append(rng.binomial(valid, probabilities) / replicates)
        difference = groups[1].mean(axis=1) - groups[0].mean(axis=1)
        variance = (groups[0].var(axis=1, ddof=1) + groups[1].var(axis=1, ddof=1)) / tasks
        identified = variance > 0
        underidentified += int((~identified).sum())
        rejected += int((identified & (np.abs(difference) > critical * np.sqrt(variance))).sum())
    return {
        "rejections": rejected,
        "rejection_rate": rejected / simulations,
        "rejection_interval": list(wilson_interval(rejected, simulations)),
        "underidentified": underidentified,
        "retained_failures": retained_failures,
        "planned_outcomes": simulations * tasks * replicates * 2,
    }


def simulate_design_power(spec: Mapping[str, Any]) -> dict[str, Any]:
    """Simulate an explicitly specified design; incomplete legacy specs cannot decide.

    The estimand is a difference between two independent binary-outcome groups. A
    beta-binomial task effect supplies exchangeable within-task correlation. This is
    a sensitivity analysis, not validation of the final cross-classified estimator.
    """
    raw_options = spec.get("replicate_options", (3, 5, 7))
    if not isinstance(raw_options, (list, tuple)) or not 1 <= len(raw_options) <= 10:
        raise ValueError("replicate_options must contain between one and ten integers")
    options = sorted(_integer(value, "replicates", 1, 100) for value in raw_options)
    if len(set(options)) != len(options):
        raise ValueError("replicate_options must be unique")
    seed = _integer(spec.get("seed", 20260803), "seed", 0, 2**63 - 1)
    target = _number(spec.get("target_power", 0.8), "target_power", 0, 1)
    if not 0 < target < 1:
        raise ValueError("target_power must be strictly between zero and one")
    missing = [name for name in _REQUIRED_ASSUMPTIONS if name not in spec]
    payload: dict[str, Any] = {
        "schema_version": "2.0.0",
        "seed": seed,
        "target_power": target,
        "spec_hash": content_hash(dict(spec)),
        "recommended_replicates": None,
        "decision_eligible": False,
        "missing_assumptions": missing,
        "scenarios": [],
        "empirical_evidence": False,
        "evidence_level": "E2",
        "empirical_release_claim_permitted": False,
    }
    if missing:
        payload["status"] = "insufficient-design-assumptions"
        return payload

    tasks = _integer(spec["tasks_per_model"], "tasks_per_model", 20, 10_000)
    simulations = _integer(spec["simulations"], "simulations", 1_000, 100_000)
    if simulations * tasks * len(options) > 20_000_000:
        raise ValueError("simulation work exceeds 20,000,000 task clusters per group/hypothesis")
    baseline = _number(spec["baseline_probability"], "baseline_probability", 0, 1)
    effect = _number(spec["effect_size"], "effect_size", -1, 1)
    if not 0 < baseline < 1 or not 0 < baseline + effect < 1:
        raise ValueError("baseline and alternative probabilities must be strictly within (0,1)")
    correlation = _number(spec["intraclass_correlation"], "intraclass_correlation", 0, 1)
    failure = _number(spec["failure_probability"], "failure_probability", 0, 1)
    alpha = _number(spec.get("alpha", 0.05), "alpha", 0, 1)
    if not 0 < alpha < 1:
        raise ValueError("alpha must be strictly between zero and one")

    scenarios = []
    for option in options:
        null, alternative = [
            _simulate_test(
                seed=seed,
                replicates=option,
                simulations=simulations,
                tasks=tasks,
                baseline=baseline,
                effect=effect,
                correlation=correlation,
                failure=failure,
                alpha=alpha,
                null=is_null,
            )
            for is_null in (True, False)
        ]
        # A significant excess of null rejections or an unidentified test prevents
        # a planning recommendation. Lack of detected inflation is not proof of size.
        eligible = (
            null["rejection_interval"][0] <= alpha
            and null["underidentified"] == 0
            and alternative["underidentified"] == 0
        )
        scenarios.append(
            {
                "replicates": option,
                "estimated_power": alternative["rejection_rate"],
                "power_interval": alternative["rejection_interval"],
                "null": null,
                "alternative": alternative,
                "decision_eligible": eligible,
                "meets_target": eligible and alternative["rejection_interval"][0] >= target,
            }
        )
    payload.update(
        status="simulated-assumption-sensitivity",
        method="independent-beta-binomial-clusters/two-sided-cluster-means-z-v1",
        rng="PCG64",
        numpy_version=np.__version__,
        assumptions={
            "tasks_per_model": tasks,
            "simulations": simulations,
            "baseline_probability": baseline,
            "effect_size": effect,
            "intraclass_correlation": correlation,
            "failure_probability": failure,
            "alpha": alpha,
            "monte_carlo_interval_confidence": 0.95,
        },
        scenarios=scenarios,
        decision_eligible=any(row["decision_eligible"] for row in scenarios),
        recommended_replicates=next(
            (row["replicates"] for row in scenarios if row["meets_target"]), None
        ),
    )
    return payload


__all__ = ["simulate_design_power"]
