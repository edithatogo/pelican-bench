"""Blinded pooled-variance reassessment with complete, committed initial-wave inputs."""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from math import isfinite, sqrt
from typing import Any

import numpy as np

from .design_assurance import approximate_mde_two_proportions, effective_sample_size
from .io import content_hash

_CLUSTER_ID = re.compile(r"cluster:[0-9a-f]{64}\Z")


def _integer(value: Any, name: str, minimum: int = 1, maximum: int = 100_000) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be an integer within [{minimum}, {maximum}]")
    return value


def _probability(value: Any, name: str, *, minimum: float = 0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number")
    value = float(value)
    if not isfinite(value) or not minimum < value < 1:
        raise ValueError(f"{name} must be strictly within ({minimum},1)")
    return value


def _pooled_estimates(sums: np.ndarray, replicates: int) -> tuple[np.ndarray, np.ndarray]:
    """Balanced one-way ANOVA ICC and marginal binary variance, along the last axis."""
    clusters = sums.shape[-1]
    means = sums / replicates
    within = (sums - sums**2 / replicates).sum(axis=-1) / (clusters * (replicates - 1))
    between = replicates * means.var(axis=-1, ddof=1)
    denominator = between + (replicates - 1) * within
    # A degenerate resample receives the conservative ICC ceiling, never a dropped row.
    raw_icc = np.divide(
        between - within, denominator, out=np.ones_like(denominator), where=denominator > 0
    )
    mean = means.mean(axis=-1)
    return np.clip(raw_icc, 0, 1), mean * (1 - mean)


def blinded_reassessment(
    rows: Iterable[Mapping[str, Any]], *, tasks_per_model: int, policy: Mapping[str, Any]
) -> dict[str, Any]:
    """Apply the existing smallest-option/worst-case-MDE rule to opaque complete clusters.

    The caller supplies the complete expected cluster roster from the blinded campaign
    manifest. No model alias, comparative result, free text, or summary-only input is
    accepted. This function recommends an additive wave; it never executes one.
    """
    tasks = _integer(tasks_per_model, "tasks_per_model", minimum=2)
    current = _integer(
        policy.get("current_replicates", policy.get("replicates")), "replicates", 2, 100
    )
    if "replicates" in policy and _integer(policy["replicates"], "replicates", 2, 100) != current:
        raise ValueError("current replicate count conflicts with the original wave")
    if "target_replicates" in policy:
        raise ValueError("a fixed target cannot replace the blinded replicate decision rule")
    models = _integer(policy.get("core_models"), "core_models", 2, 100)
    rule = policy.get("blinded_reassessment")
    if (
        not isinstance(rule, Mapping)
        or rule.get("enabled") is not True
        or rule.get("task_set_change") is not False
    ):
        raise ValueError(
            "full locked blinded reassessment policy is required with no task-set changes"
        )
    raw_options = rule.get("permitted_options")
    if not isinstance(raw_options, (list, tuple)) or not 1 <= len(raw_options) <= 10:
        raise ValueError("permitted_options must contain between one and ten integers")
    options = sorted(_integer(value, "permitted option", current, 100) for value in raw_options)
    if current not in options or len(set(options)) != len(options):
        raise ValueError(
            "permitted_options must be unique and include the original replicate count"
        )
    if "replicate_options" in policy:
        declared = policy["replicate_options"]
        if (
            not isinstance(declared, (list, tuple))
            or sorted(_integer(value, "replicate option", current, 100) for value in declared)
            != options
        ):
            raise ValueError("replicate options conflict with the locked reassessment rule")
    confidence = _probability(policy.get("confidence"), "confidence", minimum=0.5)
    power = _probability(policy.get("power"), "power", minimum=0.5)
    desired_mde = _probability(policy.get("maximum_desired_mde"), "maximum_desired_mde")
    seed = _integer(policy.get("seed", 20260803), "seed", 0, 2**63 - 1)
    iterations = _integer(
        policy.get("bootstrap_iterations", 2_000), "bootstrap_iterations", 1_000, 20_000
    )
    expected = policy.get("expected_cluster_ids")
    if not isinstance(expected, (list, tuple)) or len(expected) != tasks * models:
        raise ValueError("expected_cluster_ids must cover every task in the entire core cohort")
    if any(not isinstance(value, str) or not _CLUSTER_ID.fullmatch(value) for value in expected):
        raise ValueError("expected clusters must be opaque cluster:SHA256 identifiers")
    if len(set(expected)) != len(expected):
        raise ValueError("expected cluster identifiers must be unique")
    if len(expected) * iterations > 20_000_000 or len(expected) * current > 1_000_000:
        raise ValueError("reassessment exceeds its bounded observation/bootstrap work limit")
    expected_ids = set(expected)
    observations: dict[tuple[str, int], int] = {}
    for row in rows:
        if not isinstance(row, Mapping) or set(row) != {"cluster_id", "replicate", "outcome"}:
            raise ValueError("blinded rows may contain only cluster_id, replicate, and outcome")
        identifier = row["cluster_id"]
        if not isinstance(identifier, str) or identifier not in expected_ids:
            raise ValueError("row names an unexpected or non-opaque cluster")
        replicate = _integer(row["replicate"], "replicate", 1, current)
        outcome = row["outcome"]
        if type(outcome) not in (int, bool) or outcome not in (0, 1):
            raise ValueError("outcome must be binary; retained failures must be zero")
        key = (identifier, replicate)
        if key in observations:
            raise ValueError("duplicate cluster/replicate observation")
        observations[key] = int(outcome)
    if len(observations) != len(expected) * current:
        raise ValueError(
            "complete initial-wave observations are required for every expected cluster"
        )
    ordered = [
        {
            "cluster_id": identifier,
            "replicate": replicate,
            "outcome": observations[identifier, replicate],
        }
        for identifier in sorted(expected_ids)
        for replicate in range(1, current + 1)
    ]
    sums = np.asarray(
        [
            sum(observations[identifier, replicate] for replicate in range(1, current + 1))
            for identifier in sorted(expected_ids)
        ],
        dtype=float,
    )
    if sums.sum() in (0, len(expected) * current):
        raise ValueError("pooled variance and ICC are unidentified when every outcome is identical")
    icc, variance = _pooled_estimates(sums, current)
    rng = np.random.Generator(np.random.PCG64(seed))
    estimates = []
    batch = max(1, min(256, 65_536 // len(sums)))
    for start in range(0, iterations, batch):
        sampled = sums[rng.integers(0, len(sums), size=(min(batch, iterations - start), len(sums)))]
        estimates.append(np.stack(_pooled_estimates(sampled, current), axis=-1))
    # Bonferroni-adjusted marginal percentile intervals for two nuisance parameters.
    tail = (1 - confidence) / 4
    bounds = np.quantile(np.concatenate(estimates), [tail, 1 - tail], axis=0)
    upper_icc = max(float(icc), float(bounds[1, 0]))
    upper_variance = max(float(variance), float(bounds[1, 1]))
    baseline = (1 - sqrt(max(0.0, 1 - 4 * upper_variance))) / 2
    option_table = []
    for option in options:
        effective = effective_sample_size(
            tasks * option, cluster_size=option, intraclass_correlation=upper_icc
        )
        mde = approximate_mde_two_proportions(
            effective, baseline=baseline, confidence=confidence, power=power
        )
        option_table.append(
            {
                "replicates": option,
                "effective_n_per_model": effective,
                "worst_case_mde": mde,
                "meets_target": mde <= desired_mde,
            }
        )
    selected = next(
        (option for option, row in zip(options, option_table, strict=True) if row["meets_target"]),
        options[-1],
    )
    input_hash = content_hash({"observations": ordered, "tasks_per_model": tasks})
    policy_hash = content_hash(dict(policy))
    additional = selected - current
    wave = {
        "initial_wave_input_hash": input_hash,
        "policy_hash": policy_hash,
        "initial_replicates": current,
        "target_replicates": selected,
        "new_replicate_indices": list(range(current + 1, selected + 1)),
        "cell_count": models * tasks * additional,
        "preserve_initial_wave": True,
    }
    return {
        "schema_version": "2.0.0",
        "status": "decision-ready",
        "decision_eligible": True,
        "evidence_level": "E2",
        "empirical_release_claim_permitted": False,
        "decision": "add-replicate-wave" if additional else "retain-initial-wave",
        "blinded_observations": len(ordered),
        "tasks_per_model": tasks,
        "core_models": models,
        "complete_clusters": len(expected),
        "current_replicates": current,
        "recommended_replicates": selected,
        "target_met": any(row["meets_target"] for row in option_table),
        "maximum_desired_mde": desired_mde,
        "pooled_binary_variance": float(variance),
        "intraclass_correlation": float(icc),
        "icc_interval": [float(bounds[0, 0]), upper_icc],
        "variance_interval": [float(bounds[0, 1]), upper_variance],
        "bounds_method": "whole-cluster-percentile-bootstrap/bonferroni-two-parameters",
        "confidence": confidence,
        "bootstrap_iterations": iterations,
        "seed": seed,
        "numpy_version": np.__version__,
        "options": option_table,
        "input_hash": input_hash,
        "policy_hash": policy_hash,
        "wave": wave,
        "wave_commitment": content_hash(wave),
        "initial_wave_analysis_required": True,
        "limitation": "Task-condition clustering approximation; final cross-classified analysis and blinded roster provenance require independent validation.",
    }


def plan_replicate_wave(
    *, models: int, tasks: int, current_replicates: int, target_replicates: int
) -> dict[str, Any]:
    models = _integer(models, "models")
    tasks = _integer(tasks, "tasks")
    current = _integer(current_replicates, "current_replicates")
    target = _integer(target_replicates, "target_replicates")
    if target <= current:
        raise ValueError("target replicates must exceed current replicates")
    additional = target - current
    return {
        "schema_version": "1.0.0",
        "current_replicates": current,
        "target_replicates": target,
        "additional_replicates": additional,
        "cell_count": models * tasks * additional,
    }


__all__ = ["blinded_reassessment", "plan_replicate_wave"]
