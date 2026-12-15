#!/usr/bin/env python3
"""Execute the predeclared advisory T09 simulations or full-row-count scale case."""

from __future__ import annotations

import argparse
import itertools
import json
import platform
import resource
import runpy
import time
from pathlib import Path
from typing import Any

import numpy as np

from pelicanbench.crossed_candidate import CrossedObservation, CrossedSpecification
from pelicanbench.crossed_scalable import CANDIDATE_VERSION, fit_crossed_scalable
from pelicanbench.design_assurance import wilson_interval
from pelicanbench.io import content_hash, file_hash

PLAN_PATH = "benchmark/qualification/t09-crossed-scalable-plan.json"
SETTINGS = (
    "balanced",
    "imbalanced",
    "repeated",
    "target",
    "zero-evaluator-variance",
    "heavy-tailed-residual",
    "heteroskedastic-residual",
)


def simulation_rows(
    root: Path, seed: int, setting: str
) -> tuple[list[CrossedObservation], dict[str, float]]:
    original = runpy.run_path(str(root / "scripts/verify_crossed_candidate.py"))
    original_setting = setting if setting in SETTINGS[:4] else "balanced"
    rows = original["synthetic_rows"](seed, setting=original_setting)
    truths = dict(original["TRUE_COEFFICIENTS"])
    if setting == "target":
        truths.update(target_interaction=0.04)
        truths["model_id[A]*target_interaction"] = 0.02
    if setting == "zero-evaluator-variance":
        # Independently recover the original generator's declared scientific-unit
        # draws: eight scenario offsets followed by four evaluator offsets.
        rng = np.random.Generator(np.random.PCG64(seed))
        rng.normal(0, 0.04, 8)
        evaluator_offsets = rng.normal(0, 0.02, 4)
        rows = [
            row.model_copy(
                update={
                    "outcome": row.outcome - float(evaluator_offsets[int(row.evaluator_id[1:])])
                }
            )
            for row in rows
        ]
    elif setting in {"heavy-tailed-residual", "heteroskedastic-residual"}:
        rng = np.random.Generator(np.random.PCG64(seed + 500000))
        if setting == "heavy-tailed-residual":
            # Independent scaled t3 noise added to the original Gaussian residual.
            additional = rng.standard_t(3, len(rows)) * (0.015 / np.sqrt(3))
        else:
            # Variance differs by model; it is deliberately outside the fitted
            # common-residual-variance family, without changing conditional means.
            additional = rng.normal(size=len(rows)) * np.asarray(
                [0.045 if row.model_id == "A" else 0.0 for row in rows]
            )
        rows = [
            row.model_copy(update={"outcome": row.outcome + float(value)})
            for row, value in zip(rows, additional, strict=True)
        ]
    return rows, truths


def scale_rows(seed: int) -> list[CrossedObservation]:
    """1,152 artifacts and 3,456 assessments, with identifiable family replication."""
    rng = np.random.Generator(np.random.PCG64(seed))
    animals = ("heron", "pelican", "puffin", "stork")
    objects = {
        "bicycle": ("ride", 0.01),
        "unicycle": ("ride", -0.01),
        "canoe": ("occupy", 0.01),
        "kayak": ("occupy", -0.01),
        "cart": ("pull", 0.01),
        "sled": ("pull", -0.01),
    }
    scenario_offsets = {
        f"{animal}-{obj}": float(rng.normal(0, 0.04))
        for animal, obj in itertools.product(animals, objects)
    }
    evaluator_offsets = rng.normal(0, 0.02, 6)
    rows = []
    for model, animal, obj, prompt, replicate in itertools.product(
        range(6), animals, objects, ("explicit", "minimal"), range(1, 5)
    ):
        interface, object_effect = objects[obj]
        scenario = f"{animal}-{obj}"
        artifact = f"m{model}-{scenario}-{prompt}-{replicate}"
        mean = (
            0.5
            + (model - 2.5) * 0.02
            + (animals.index(animal) - 1.5) * 0.02
            + {"occupy": -0.04, "pull": 0.0, "ride": 0.04}[interface]
            + object_effect
            + (0.015 if prompt == "minimal" else -0.015)
        )
        artifact_offset = float(rng.normal(0, 0.025))
        for family in range(3):
            evaluator_index = 2 * family + (model + replicate + family) % 2
            evaluator = f"e{evaluator_index}"
            rows.append(
                CrossedObservation(
                    observation_id=f"{artifact}-{evaluator}",
                    artifact_id=artifact,
                    model_id=f"m{model}",
                    animal=animal,
                    mobile_object=obj,
                    interface_class=interface,
                    prompt_formulation=prompt,
                    scenario_id=scenario,
                    replicate=replicate,
                    evaluator_id=evaluator,
                    evaluator_group=f"family{family}",
                    occasion_id="initial",
                    outcome=float(
                        mean
                        + scenario_offsets[scenario]
                        + artifact_offset
                        + evaluator_offsets[evaluator_index]
                        + (family - 1) * 0.01
                        + rng.normal(0, 0.015)
                    ),
                    outcome_id="synthetic-continuous-dimension",
                    task_panel="synthetic-scale",
                    condition_id="synthetic-direct",
                    wave_id="synthetic-initial",
                    assessment_kind="automatic",
                )
            )
    return rows


def _bootstrap_summary(report: dict[str, Any]) -> dict[str, Any]:
    bootstrap = report["bootstrap"]
    return {key: value for key, value in bootstrap.items() if key != "draws"} | {
        "draw_records_sha256": content_hash(bootstrap["draws"]),
        "successful_draw_indices": [
            d["index"] for d in bootstrap["draws"] if d["status"] == "fitted"
        ],
        "rejected_draws": [d for d in bootstrap["draws"] if d["status"] == "rejected"],
        "retention": "Every successful/rejected draw index and all rejection reasons are retained; seed and source hashes reproduce successful numerical draws.",
    }


def verify_simulations(root: Path, plan: dict[str, Any]) -> dict[str, Any]:
    settings = []
    count = plan["simulation"]["draws_per_setting"]
    base_seed = plan["simulation"]["base_seed"]
    draws = plan["method"]["bootstrap_draws"]
    for setting_index, setting in enumerate(SETTINGS):
        records = []
        covered: dict[str, int] = {}
        conditional_covered: dict[str, int] = {}
        estimates: dict[str, list[float]] = {}
        widths: dict[str, list[float]] = {}
        fitted = available = 0
        for index in range(count):
            seed = base_seed + setting_index * 1000 + index
            rows, truths = simulation_rows(root, seed, setting)
            spec = CrossedSpecification(
                outcome_id=rows[0].outcome_id,
                assessment_kind="human",
                evaluator_artifact_interaction=setting == "repeated",
                target_interaction=("pelican", "bicycle") if setting == "target" else None,
            )
            for name in truths:
                covered.setdefault(name, 0)
                conditional_covered.setdefault(name, 0)
                estimates.setdefault(name, [])
                widths.setdefault(name, [])
            try:
                report = fit_crossed_scalable(
                    rows, specification=spec, bootstrap_draws=draws, seed=seed + 1000000
                )
            except (ValueError, np.linalg.LinAlgError) as error:
                records.append({"seed": seed, "status": "point-fit-rejected", "reason": str(error)})
                continue
            fitted += 1
            intervals_available = report["bootstrap"]["status"] == "candidate-intervals-computed"
            available += int(intervals_available)
            for name, truth in truths.items():
                coefficient = report["coefficients"][name]
                estimates[name].append(coefficient["estimate"])
                low, high = coefficient["conditional_interval"]
                conditional_covered[name] += int(low <= truth <= high)
                if coefficient["bootstrap_interval"] is not None:
                    low, high = coefficient["bootstrap_interval"]
                    covered[name] += int(low <= truth <= high)
                    widths[name].append(high - low)
            records.append(
                {
                    "seed": seed,
                    "status": "intervals-computed"
                    if intervals_available
                    else "intervals-unavailable",
                    "input_hash": report["input_hash"],
                    "coefficients": report["coefficients"],
                    "variance_components": report["variance_components"],
                    "boundary_components": report["boundary_components"],
                    "bootstrap": _bootstrap_summary(report),
                }
            )
        diagnostics = {}
        for name, truth in truths.items():
            interval = list(wilson_interval(covered[name], count))
            diagnostic_pass = (
                covered[name] / count >= plan["simulation"]["provisional_diagnostic_coverage_floor"]
                and interval[0] <= plan["simulation"]["nominal_coverage"] <= interval[1]
            )
            diagnostics[name] = {
                "truth": truth,
                "bias": float(np.mean(estimates[name])) - truth if estimates[name] else None,
                "conditional_covered": conditional_covered[name],
                "conditional_successful_fit_coverage": conditional_covered[name] / fitted
                if fitted
                else None,
                "bootstrap_covered": covered[name],
                "bootstrap_requested_draw_coverage": covered[name] / count,
                "bootstrap_available_interval_coverage": covered[name] / available
                if available
                else None,
                "bootstrap_requested_draw_wilson_interval": interval,
                "bootstrap_median_width": float(np.median(widths[name])) if widths[name] else None,
                "provisional_diagnostic_criteria_passed": diagnostic_pass,
            }
        settings.append(
            {
                "setting": setting,
                "requested": count,
                "point_fits": fitted,
                "intervals_available": available,
                "point_fit_failure_fraction": (count - fitted) / count,
                "coefficient_diagnostics": diagnostics,
                "draws": records,
            }
        )
        print(
            json.dumps(
                {
                    "setting": setting,
                    "requested": count,
                    "point_fits": fitted,
                    "intervals_available": available,
                }
            ),
            flush=True,
        )
    passed = all(
        s["point_fit_failure_fraction"] <= plan["simulation"]["maximum_outer_fit_failure_fraction"]
        and all(
            d["provisional_diagnostic_criteria_passed"]
            for d in s["coefficient_diagnostics"].values()
        )
        for s in settings
    )
    return {
        "status": "diagnostics-pass" if passed else "diagnostic-criteria-not-met",
        "provisional_diagnostic_criteria_passed": passed,
        "settings": settings,
    }


def verify_scale(plan: dict[str, Any]) -> dict[str, Any]:
    config = plan["scale"]
    start = time.monotonic()
    rows = scale_rows(config["seed"])
    spec = CrossedSpecification(outcome_id=rows[0].outcome_id, assessment_kind="automatic")
    report = fit_crossed_scalable(
        rows,
        specification=spec,
        bootstrap_draws=config["bootstrap_draws"],
        seed=config["seed"] + 1000000,
    )
    elapsed = time.monotonic() - start
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (
        1024 ** (2 if platform.system() == "Darwin" else 1)
    )
    passed = (
        report["observations"] == config["observations"]
        and report["artifacts"] == config["artifacts"]
        and elapsed <= config["maximum_elapsed_seconds"]
        and peak <= config["maximum_process_peak_rss_mib"]
        and report["bootstrap"]["status"] == "candidate-intervals-computed"
    )
    report["bootstrap"] = _bootstrap_summary(report)
    return {
        "status": "scale-pass" if passed else "scale-criteria-not-met",
        "passed": passed,
        "elapsed_seconds": elapsed,
        "process_peak_rss_mib": peak,
        "fit": report,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("simulation", "scale"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("qualification output must be new; prior evidence is retained")
    root = Path(__file__).resolve().parents[1]
    plan = json.loads((root / PLAN_PATH).read_text())
    start = time.monotonic()
    try:
        result = verify_simulations(root, plan) if args.mode == "simulation" else verify_scale(plan)
    except (ValueError, np.linalg.LinAlgError) as error:
        result = {"status": "qualification-rejected", "passed": False, "reason": str(error)}
    report = {
        "schema_version": "pelicanbench.t09-scalable-qualification.v1",
        "candidate_version": CANDIDATE_VERSION,
        "mode": args.mode,
        "plan": plan,
        "result": result,
        "elapsed_seconds": time.monotonic() - start,
        "runtime": {
            "python": platform.python_version(),
            "numpy": np.__version__,
            "platform": platform.platform(),
        },
        "source_hashes": {
            name: file_hash(root / name)
            for name in (
                PLAN_PATH,
                "src/pelicanbench/crossed_scalable.py",
                "src/pelicanbench/crossed_candidate.py",
                "scripts/verify_crossed_scalable.py",
                "scripts/verify_crossed_candidate.py",
                "benchmark/evidence/advisory/t09/crossed-candidate-verification.json",
            )
        },
        "evidence_level": "E2",
        "confirmatory_eligible": False,
        "uncertainty_coverage_qualified": False,
        "independent_statistical_review_complete": False,
        "empirical_release_claim_permitted": False,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"output": str(args.output), "status": result["status"]}), flush=True)
    passed = result.get("passed", result.get("provisional_diagnostic_criteria_passed", False))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
