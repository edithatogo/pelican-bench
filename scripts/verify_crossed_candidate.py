#!/usr/bin/env python3
"""Original synthetic verification of the T09 candidate, never empirical study data."""

from __future__ import annotations

import argparse
import itertools
import json
import os
import platform
from pathlib import Path
from typing import Any, Literal

import numpy as np

from pelicanbench.crossed_candidate import (
    CrossedObservation,
    CrossedSpecification,
    fit_crossed_candidate,
)
from pelicanbench.design_assurance import wilson_interval
from pelicanbench.io import file_hash
from pelicanbench.protocol import verify_study_protocol

TRUE_VARIANCES = {
    "residual": 0.015**2,
    "scenario": 0.04**2,
    "replicate_artifact": 0.025**2,
    "rater": 0.02**2,
}
TRUE_COEFFICIENTS = {
    "intercept": 0.5,
    "model_id[A]": 0.06,
    "animal[heron]": -0.03,
    "interface_class[occupy]": -0.04,
    "prompt_formulation[explicit]": -0.015,
    "evaluator_group[group0]": -0.01,
    "mobile_object@occupy[canoe]": -0.01,
    "mobile_object@ride[bicycle]": 0.02,
    "model_id[A]*interface_class[occupy]": -0.012,
}


def synthetic_rows(
    seed: int,
    *,
    setting: str = "balanced",
    assessment_kind: Literal["human", "automatic"] = "human",
) -> list[CrossedObservation]:
    """Generate by explicit independent scientific units, without using the fitted design."""
    if setting not in {"balanced", "imbalanced", "repeated", "target"}:
        raise ValueError("unknown synthetic allocation")
    rng = np.random.Generator(np.random.PCG64(seed))
    objects = {
        "bicycle": ("ride", 0.02),
        "unicycle": ("ride", -0.02),
        "canoe": ("occupy", -0.01),
        "kayak": ("occupy", 0.01),
    }
    scenario_offsets = {
        f"{animal}-{obj}": float(rng.normal(0, 0.04))
        for animal, obj in itertools.product(("heron", "pelican"), objects)
    }
    evaluator_offsets = {f"e{index}": float(rng.normal(0, 0.02)) for index in range(4)}
    rows = []
    for model, animal, obj, prompt, replicate in itertools.product(
        ("A", "B"), ("heron", "pelican"), objects, ("explicit", "minimal"), (1, 2)
    ):
        interface, object_effect = objects[obj]
        scenario = f"{animal}-{obj}"
        artifact = f"{model}-{scenario}-{prompt}-{replicate}"
        model_sign = 1 if model == "A" else -1
        interface_sign = 1 if interface == "ride" else -1
        mean = (
            0.5
            + model_sign * 0.06
            + (0.03 if animal == "pelican" else -0.03)
            + interface_sign * 0.04
            + object_effect
            + (0.015 if prompt == "minimal" else -0.015)
            + model_sign * interface_sign * 0.012
            + (0.04 + model_sign * 0.02)
            * int(setting == "target" and animal == "pelican" and obj == "bicycle")
        )
        artifact_offset = float(rng.normal(0, 0.025))
        for evaluator_index in range(4):
            # A fixed, outcome-independent incomplete allocation, retained as such.
            if setting == "imbalanced" and (replicate + evaluator_index + (model == "B")) % 3 == 0:
                continue
            evaluator = f"e{evaluator_index}"
            group = "group0" if evaluator_index < 2 else "group1"
            panel_offset = -0.01 if group == "group0" else 0.01
            pair_offset = float(rng.normal(0, 0.01)) if setting == "repeated" else 0.0
            occasions = (
                ("initial", "repeat")
                if setting == "repeated" and evaluator_index == 0
                else ("initial",)
            )
            for occasion in occasions:
                value = (
                    mean
                    + scenario_offsets[scenario]
                    + artifact_offset
                    + evaluator_offsets[evaluator]
                    + panel_offset
                    + pair_offset
                    + float(rng.normal(0, 0.015))
                )
                rows.append(
                    CrossedObservation(
                        observation_id=f"{artifact}-{evaluator}-{occasion}",
                        artifact_id=artifact,
                        model_id=model,
                        animal=animal,
                        mobile_object=obj,
                        interface_class=interface,
                        prompt_formulation=prompt,
                        scenario_id=scenario,
                        replicate=replicate,
                        evaluator_id=evaluator,
                        evaluator_group=group,
                        occasion_id=occasion,
                        outcome=value,
                        outcome_id="synthetic-continuous-dimension",
                        task_panel="synthetic-factorial",
                        condition_id="synthetic-direct",
                        wave_id="synthetic-initial",
                        assessment_kind=assessment_kind,
                    )
                )
    return rows


def verify_simulations(*, simulations: int = 80, seed: int = 20261215) -> dict[str, Any]:
    """Report actual bias/coverage and numerical failures with Monte Carlo uncertainty."""
    if type(simulations) is not int or not 20 <= simulations <= 200:
        raise ValueError("verification requires 20..200 simulations per setting")
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("seed must be a nonnegative 32-bit integer")
    settings = []
    for offset, setting in enumerate(("balanced", "imbalanced", "repeated", "target")):
        spec = CrossedSpecification(
            outcome_id="synthetic-continuous-dimension",
            assessment_kind="human",
            evaluator_artifact_interaction=setting == "repeated",
            target_interaction=("pelican", "bicycle") if setting == "target" else None,
        )
        coefficient_truths = TRUE_COEFFICIENTS | (
            {"target_interaction": 0.04, "model_id[A]*target_interaction": 0.02}
            if setting == "target"
            else {}
        )
        variance_truths = TRUE_VARIANCES | (
            {"evaluator_artifact": 0.01**2} if setting == "repeated" else {}
        )
        estimates: dict[str, list[float]] = {name: [] for name in coefficient_truths}
        variances: dict[str, list[float]] = {name: [] for name in variance_truths}
        coverage = dict.fromkeys(coefficient_truths, 0)
        count = boundaries = 0
        design_counts: dict[str, Any] | None = None
        failures: list[dict[str, Any]] = []
        for index in range(simulations):
            draw_seed = seed + offset * 1000 + index
            try:
                report = fit_crossed_candidate(
                    synthetic_rows(draw_seed, setting=setting), specification=spec
                )
            except ValueError as error:
                failures.append({"seed": draw_seed, "reason": str(error)})
                continue
            count += 1
            if design_counts is None:
                design_counts = {
                    name: report[name]
                    for name in (
                        "observations",
                        "artifacts",
                        "group_counts",
                        "residual_degrees_of_freedom",
                    )
                }
            for name, truth in coefficient_truths.items():
                coefficient = report["coefficients"][name]
                estimates[name].append(coefficient["estimate"])
                low, high = coefficient["conditional_interval"]
                coverage[name] += int(low <= truth <= high)
            boundaries += int(bool(report["boundary_components"]))
            for name in variances:
                variances[name].append(report["variance_components"][name])
        diagnostics = {}
        for name, truth in coefficient_truths.items():
            errors = np.asarray(estimates[name]) - truth
            diagnostics[name] = {
                "truth": truth,
                "bias": float(errors.mean()) if count else None,
                "bias_monte_carlo_standard_error": float(errors.std(ddof=1) / np.sqrt(count))
                if count > 1
                else None,
                "conditional_interval_coverage_count": coverage[name],
                "conditional_interval_coverage": coverage[name] / count if count else None,
                "coverage_wilson_interval": list(wilson_interval(coverage[name], count))
                if count
                else None,
            }
        settings.append(
            {
                "setting": setting,
                "requested": simulations,
                "fitted": count,
                "failures": failures,
                "boundary_fits": boundaries,
                "design_counts": design_counts,
                "coefficient_diagnostics": diagnostics,
                "coverage_denominator": "successful fits; every failed fit retained separately",
                "variance_truths": variance_truths,
                "mean_estimated_variances": {
                    name: float(np.mean(values)) if values else None
                    for name, values in variances.items()
                },
                "coverage_qualified": False,
            }
        )
    return {
        "schema_version": "pelicanbench.crossed-candidate-simulation.v1",
        "status": "completed-with-rejections"
        if any(item["failures"] for item in settings)
        else "completed",
        "candidate_only": True,
        "evidence_level": "E2",
        "model_calls": 0,
        "empirical_observations": 0,
        "confirmatory_eligible": False,
        "empirical_release_claim_permitted": False,
        "coverage_qualified": False,
        "all_requested_fits_succeeded": all(not item["failures"] for item in settings),
        "seed": seed,
        "simulations_per_setting": simulations,
        "rng": "PCG64",
        "python_version": platform.python_version(),
        "numpy_version": np.__version__,
        "runtime": {
            "system": platform.system(),
            "machine": platform.machine(),
            "openblas_num_threads_environment": os.environ.get("OPENBLAS_NUM_THREADS"),
        },
        "settings": settings,
        "limitations": [
            "Original Gaussian simulations test this candidate's assumptions, not the real study distribution.",
            "Nonnegative moment estimates can be biased at boundaries; these are not REML estimates.",
            "Conditional intervals omit uncertainty from estimating variance components.",
            "Coverage diagnostics and their Monte Carlo uncertainty are observations, not promotion criteria.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--simulations", type=int, default=80)
    parser.add_argument("--seed", type=int, default=20261215)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    if arguments.output.exists():
        parser.error("verification output must be new")
    report = verify_simulations(simulations=arguments.simulations, seed=arguments.seed)
    root = Path(__file__).resolve().parents[1]
    lock = root / "benchmark/protocol/v1-study-lock.json"
    protocol = verify_study_protocol(root, json.loads(lock.read_text()))
    report["preserved_protocol"] = {
        "valid": protocol.valid,
        "lock_sha256": file_hash(lock),
        "candidate_covered_by_lock": False,
    }
    report["source_hashes"] = {
        path: file_hash(root / path)
        for path in (
            "src/pelicanbench/crossed_candidate.py",
            "scripts/verify_crossed_candidate.py",
            "docs/v1-pilot-analysis-plan.md",
            "src/pelicanbench/statistics.py",
        )
    }
    arguments.output.parent.mkdir(parents=True, exist_ok=True)
    with arguments.output.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")
    print(
        json.dumps(
            {
                "protocol_valid": protocol.valid,
                "status": report["status"],
                "settings": [
                    {
                        "setting": item["setting"],
                        "fitted": item["fitted"],
                        "requested": item["requested"],
                        "rejected": len(item["failures"]),
                    }
                    for item in report["settings"]
                ],
            }
        )
    )
    return int(not protocol.valid or any(item["failures"] for item in report["settings"]))


if __name__ == "__main__":
    raise SystemExit(main())
