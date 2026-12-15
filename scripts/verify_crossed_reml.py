#!/usr/bin/env python3
"""Predeclared isolated REML reference, scale and Monte Carlo qualification."""

from __future__ import annotations

import argparse
import importlib
import importlib.metadata
import json
import os
import platform
import resource
import runpy
import signal
import time
import warnings
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np

from pelicanbench.crossed_candidate import CrossedSpecification
from pelicanbench.crossed_reml import CANDIDATE_VERSION, ProfileREML, fit_crossed_reml
from pelicanbench.crossed_scalable import prepare_design
from pelicanbench.design_assurance import wilson_interval
from pelicanbench.io import content_hash, file_hash

PLAN = "benchmark/qualification/t09-crossed-reml-plan.json"
REQUIREMENTS = "benchmark/qualification/t09-reml-reference-requirements.txt"
SOURCES = (
    PLAN,
    REQUIREMENTS,
    "src/pelicanbench/crossed_reml.py",
    "src/pelicanbench/crossed_scalable.py",
    "src/pelicanbench/crossed_candidate.py",
    "scripts/verify_crossed_reml.py",
    "scripts/verify_crossed_scalable.py",
    "scripts/verify_crossed_candidate.py",
)


def pinned_runtime(root: Path) -> dict[str, str]:
    installed = {}
    for line in (root / REQUIREMENTS).read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        name, expected = line.split("==")
        actual = importlib.metadata.version(name)
        if actual != expected:
            raise ValueError(f"reference runtime requires {name}=={expected}; observed {actual}")
        installed[name] = actual
    return installed


def _spec(rows, setting: str) -> CrossedSpecification:
    return CrossedSpecification(
        outcome_id=rows[0].outcome_id,
        assessment_kind=rows[0].assessment_kind,
        evaluator_artifact_interaction=setting == "repeated",
        target_interaction=("pelican", "bicycle") if setting == "target" else None,
    )


def _compact(report: dict[str, Any]) -> dict[str, Any]:
    result = dict(report)
    bootstrap = dict(report["bootstrap"])
    draws = bootstrap.pop("draws")
    bootstrap.update(
        draw_records_sha256=content_hash(draws),
        successful_draw_indices=[d["index"] for d in draws if d["status"] == "fitted"],
        rejected_draws=[d for d in draws if d["status"] == "rejected"],
        successful_solver_attempts_sha256=content_hash(
            [d["solver"] for d in draws if d["status"] == "fitted"]
        ),
        successful_solver_attempts=[
            {"index": d["index"], **d["solver"]} for d in draws if d["status"] == "fitted"
        ],
        retention="Every draw outcome/index and every fixed-start solver attempt retained, including rejected starts within successful refits; numerical draw hashes bind deterministic replay.",
    )
    result["bootstrap"] = bootstrap
    return result


def compare_reference(root: Path, plan: dict[str, Any], emit: Callable) -> dict[str, Any]:
    library = importlib.import_module("statsmodels.regression.mixed_linear_model")
    sparse = importlib.import_module("scipy.sparse")
    generator = runpy.run_path(str(root / "scripts/verify_crossed_scalable.py"))["simulation_rows"]
    cases = [
        (setting, 20261215 + index * 1000)
        for index, setting in enumerate(("balanced", "imbalanced", "repeated", "target"))
    ]
    cases += [("repeated", seed) for seed in (20263227, 20263245, 20263275)]
    records = []
    criteria = plan["independent_numerical_checks"]
    for setting, seed in cases:
        rows, _ = generator(root, seed, setting)
        spec = _spec(rows, setting)
        record: dict[str, Any] = {"setting": setting, "seed": seed, "passed": False}
        try:
            candidate = fit_crossed_reml(rows, specification=spec, bootstrap_draws=0)
            design = prepare_design(rows, spec)
            y = np.asarray([row.outcome for row in design.rows])
            matrices = []
            columns = []
            for group in design.groups.values():
                matrices.append(
                    [
                        sparse.csc_matrix(
                            (np.ones(len(y)), (np.arange(len(y)), group.codes)),
                            shape=(len(y), len(group.levels)),
                        )
                    ]
                )
                columns.append([list(group.levels)])
            components = library.VCSpec(list(design.groups), columns, matrices)
            model = library.MixedLM(
                y,
                design.matrix,
                groups=np.ones(len(y)),
                exog_re=np.empty((len(y), 0)),
                exog_vc=components,
            )
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                reference = model.fit(
                    reml=True,
                    method=["lbfgs", "bfgs"],
                    maxiter=500,
                    disp=False,
                    full_output=True,
                )
            variance = np.asarray([reference.scale, *reference.vcomp])
            candidate_variance = np.asarray(list(candidate["variance_components"].values()))
            reference_eta = np.log1p(variance[1:] / variance[0])
            reference_profile = ProfileREML(design, y).state(reference_eta)
            candidate_estimates = np.asarray(
                [candidate["coefficients"][name]["estimate"] for name in design.column_names]
            )
            objective_difference = abs(
                candidate["solver"]["profile_objective"] - reference_profile["objective"]
            )
            beta_difference = float(np.max(np.abs(candidate_estimates - reference.fe_params)))
            variance_matches = bool(
                np.allclose(
                    candidate_variance,
                    variance,
                    atol=criteria["statsmodels_variance_absolute_tolerance"],
                    rtol=criteria["statsmodels_variance_relative_tolerance"],
                )
            )
            dof_matches = (
                int(reference.df_resid) == candidate["solver"]["residual_degrees_of_freedom"]
            )
            record.update(
                candidate=candidate,
                reference={
                    "implementation": "statsmodels.MixedLM",
                    "version": importlib.metadata.version("statsmodels"),
                    "reml": True,
                    "converged": bool(reference.converged),
                    "residual_degrees_of_freedom": int(reference.df_resid),
                    "coefficients": dict(
                        zip(design.column_names, map(float, reference.fe_params), strict=True)
                    ),
                    "asymptotic_hessian_standard_errors": dict(
                        zip(design.column_names, map(float, reference.bse_fe), strict=True)
                    ),
                    "standard_error_scope": "Asymptotic fixed-effect block of the full Hessian inverse; not a bootstrap coverage reference.",
                    "variance_components": dict(
                        zip(("residual", *design.groups), map(float, variance), strict=True)
                    ),
                    "warnings": [str(w.message) for w in caught],
                    "profile_objective": reference_profile["objective"],
                },
                objective_absolute_difference=objective_difference,
                maximum_fixed_effect_absolute_difference=beta_difference,
                variance_components_match=variance_matches,
                degrees_of_freedom_match=dof_matches,
                passed=bool(reference.converged)
                and dof_matches
                and variance_matches
                and objective_difference
                <= criteria["statsmodels_profile_objective_absolute_tolerance"]
                and beta_difference <= criteria["statsmodels_fixed_effect_absolute_tolerance"],
            )
        except (ValueError, np.linalg.LinAlgError) as error:
            record.update(
                status="reference-or-candidate-rejected",
                reason=str(error),
                attempts=getattr(error, "attempts", []),
            )
        records.append(record)
        emit(record)
        print(
            json.dumps({"setting": setting, "seed": seed, "reference_passed": record["passed"]}),
            flush=True,
        )
    return {
        "status": "reference-comparison-completed",
        "passed": all(r["passed"] for r in records),
        "cases": records,
    }


def verify_scale(root: Path, plan: dict[str, Any], emit: Callable) -> dict[str, Any]:
    generator = runpy.run_path(str(root / "scripts/verify_crossed_scalable.py"))["scale_rows"]
    config = plan["scale"]
    start = time.monotonic()
    rows = generator(config["seed"])
    report = fit_crossed_reml(
        rows,
        specification=_spec(rows, "scale"),
        bootstrap_draws=config["bootstrap_draws"],
        seed=config["seed"] + 1000000,
    )
    elapsed = time.monotonic() - start
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (
        1024 ** (2 if platform.system() == "Darwin" else 1)
    )
    result = {
        "status": "scale-completed",
        "passed": report["observations"] == config["observations"]
        and report["artifacts"] == config["artifacts"]
        and elapsed <= config["maximum_elapsed_seconds"]
        and peak <= config["maximum_process_peak_rss_mib"]
        and report["bootstrap"]["status"] == "candidate-intervals-computed",
        "elapsed_seconds": elapsed,
        "process_peak_rss_mib": peak,
        "fit": _compact(report),
    }
    emit(result)
    return result


def verify_simulations(root: Path, plan: dict[str, Any], emit: Callable) -> dict[str, Any]:
    start = time.monotonic()
    generator = runpy.run_path(str(root / "scripts/verify_crossed_scalable.py"))["simulation_rows"]
    config = plan["simulation"]
    settings = []
    for setting_index, setting in enumerate(config["settings"]):
        covered = {}
        fitted = available = 0
        records = []
        for index in range(config["draws_per_setting"]):
            seed = config["base_seed"] + setting_index * 1000 + index
            rows, truths = generator(root, seed, setting)
            for name in truths:
                covered.setdefault(name, 0)
            record = {"setting": setting, "seed": seed}
            try:
                report = fit_crossed_reml(
                    rows,
                    specification=_spec(rows, setting),
                    bootstrap_draws=config["bootstrap_draws"],
                    seed=seed + 1000000,
                )
                fitted += 1
                available += int(report["bootstrap"]["status"] == "candidate-intervals-computed")
                for name, truth in truths.items():
                    interval = report["coefficients"][name]["bootstrap_interval"]
                    covered[name] += int(
                        interval is not None and interval[0] <= truth <= interval[1]
                    )
                record.update(status=report["bootstrap"]["status"], fit=_compact(report))
            except (ValueError, np.linalg.LinAlgError) as error:
                record.update(
                    status="point-fit-rejected",
                    reason=str(error),
                    attempts=getattr(error, "attempts", []),
                )
            records.append(record)
            emit(record)
        count = config["draws_per_setting"]
        diagnostics = {}
        for name, truth in truths.items():
            interval = list(wilson_interval(covered[name], count))
            diagnostics[name] = {
                "truth": truth,
                "covered": covered[name],
                "coverage_requested_draws": covered[name] / count,
                "coverage_available_intervals": covered[name] / available if available else None,
                "wilson_interval_requested_draws": interval,
                "provisional_diagnostic_criteria_passed": covered[name] / count
                >= config["provisional_diagnostic_coverage_floor"]
                and interval[0] <= config["nominal_coverage"] <= interval[1],
            }
        settings.append(
            {
                "setting": setting,
                "requested": count,
                "point_fits": fitted,
                "intervals_available": available,
                "coefficient_diagnostics": diagnostics,
                "draws": records,
            }
        )
        print(
            json.dumps(
                {
                    "setting": setting,
                    "point_fits": fitted,
                    "intervals_available": available,
                    "requested": count,
                }
            ),
            flush=True,
        )
    elapsed = time.monotonic() - start
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (
        1024 ** (2 if platform.system() == "Darwin" else 1)
    )
    resources_passed = (
        elapsed <= config["maximum_elapsed_seconds"]
        and peak <= config["maximum_process_peak_rss_mib"]
    )
    return {
        "status": "simulations-completed",
        "passed": resources_passed
        and all(
            all(
                d["provisional_diagnostic_criteria_passed"]
                for d in s["coefficient_diagnostics"].values()
            )
            for s in settings
        ),
        "resource_criteria_passed": resources_passed,
        "elapsed_seconds": elapsed,
        "process_peak_rss_mib": peak,
        "settings": settings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("reference", "scale", "simulation"), required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.output.exists():
        raise ValueError("qualification output must be new")
    plan = json.loads((root / PLAN).read_text())
    packages = pinned_runtime(root)
    sources = {name: file_hash(root / name) for name in SOURCES}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    journal_path = args.output.with_suffix(".draws.jsonl")
    start = time.monotonic()
    budget = (
        plan["scale"]["maximum_elapsed_seconds"]
        if args.mode == "scale"
        else plan["simulation"]["maximum_elapsed_seconds"]
    )

    def deadline(_signum, _frame):
        raise TimeoutError("predeclared qualification wall-clock budget exhausted")

    signal.signal(signal.SIGALRM, deadline)
    signal.setitimer(signal.ITIMER_REAL, budget)
    with journal_path.open("x", encoding="utf-8") as journal:

        def emit(record):
            journal.write(json.dumps(record, sort_keys=True) + "\n")
            journal.flush()
            os.fsync(journal.fileno())

        emit(
            {
                "type": "execution-header",
                "mode": args.mode,
                "plan": plan,
                "source_hashes": sources,
                "packages": packages,
            }
        )
        try:
            function = {
                "reference": compare_reference,
                "scale": verify_scale,
                "simulation": verify_simulations,
            }[args.mode]
            result = function(root, plan, emit)
        except (ValueError, np.linalg.LinAlgError, TimeoutError) as error:
            result = {
                "status": "qualification-interrupted-or-rejected",
                "passed": False,
                "reason": str(error),
                "attempts": getattr(error, "attempts", []),
                "completed_draws_retained_in": journal_path.name,
            }
            emit(result)
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
    unchanged = sources == {name: file_hash(root / name) for name in SOURCES}
    report = {
        "schema_version": "pelicanbench.t09-reml-qualification.v1",
        "candidate_version": CANDIDATE_VERSION,
        "mode": args.mode,
        "plan": plan,
        "result": result,
        "elapsed_seconds": time.monotonic() - start,
        "runtime": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "packages": packages,
        },
        "source_hashes": sources,
        "source_unchanged_during_execution": unchanged,
        "draw_journal": {"path": journal_path.name, "sha256": file_hash(journal_path)},
        "evidence_level": "E2",
        "confirmatory_eligible": False,
        "uncertainty_coverage_qualified": False,
        "independent_statistical_review_complete": False,
        "empirical_release_claim_permitted": False,
    }
    with args.output.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(
        json.dumps(
            {"output": str(args.output), "status": result["status"], "passed": result["passed"]}
        ),
        flush=True,
    )
    return 0 if result["passed"] and unchanged else 1


if __name__ == "__main__":
    raise SystemExit(main())
