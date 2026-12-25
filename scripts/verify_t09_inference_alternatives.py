#!/usr/bin/env python3
"""Run prespecified advisory reference or crossed REML interval comparisons."""

from __future__ import annotations

import argparse
import hashlib
import importlib
import importlib.metadata
import json
import math
import platform
import resource
import runpy
import time
from itertools import pairwise
from pathlib import Path
from typing import Any

import numpy as np
from t09_interval_alternatives import METHODS, intervals, satterthwaite_df

ROOT = Path(__file__).resolve().parents[1]
PLAN = "benchmark/qualification/t09-wp01-inference-alternatives-plan.json"
SOURCES = (
    PLAN,
    "scripts/t09_interval_alternatives.py",
    "scripts/verify_t09_inference_alternatives.py",
)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def seed_ranges(plan: dict[str, Any]) -> list[tuple[int, int]]:
    """Reject overlapping seed domains before drawing any outcomes."""
    stride = plan["setting_seed_stride"]
    offset = plan["bootstrap_seed_offset"]
    if type(stride) is not int or stride <= 0 or type(offset) is not int or offset <= 0:
        raise ValueError("invalid seed spacing")
    ranges = [(20260000, 21280000), (381000000, 381002999), (382000000, 382002999)]
    stages = [
        (
            plan["reference"],
            plan["reference"]["base_seed"],
            [case["name"] for case in plan["reference"]["cases"]],
        )
    ]
    crossed = plan["crossed"]
    for stage in ("smoke", "development"):
        base = crossed["base_seed"] + (
            crossed["development_seed_offset"] if stage == "development" else 0
        )
        stages.append((crossed[stage], base, crossed["settings"]))
    for config, base, settings in stages:
        draws = config["outer_draws"]
        if type(draws) is not int or not 1 <= draws <= 2000:
            raise ValueError("outer draws outside advisory bound")
        if (
            type(config["bootstrap_draws"]) is not int
            or not 19 <= config["bootstrap_draws"] <= 1999
        ):
            raise ValueError("refits outside advisory bound")
        for index, setting in enumerate(settings):
            start = base + stride * index
            starts = [start, start + offset]
            if setting in {"heavy-tailed-residual", "heteroskedastic-residual"}:
                # Existing synthetic generator uses this additional independent noise stream.
                starts.append(start + 500000)
            for first in starts:
                ranges.append((first, first + draws - 1))
    ordered = sorted(ranges)
    if any(not 0 <= first <= last < 2**32 for first, last in ordered) or any(
        left[1] >= right[0] for left, right in pairwise(ordered)
    ):
        raise ValueError("overlapping or invalid simulation seed domains")
    return ordered


def reference_case(case: dict[str, Any], seed: int, count: int, offset: int) -> dict[str, Any]:
    """Exact independent Gaussian unit means; not a fit of the crossed model."""
    rng = np.random.Generator(np.random.PCG64(seed))
    units = case["independent_units"]
    truth = case["truth"]
    values = rng.normal(truth, case["unit_sd"], units)
    estimate = float(values.mean())
    sd = float(values.std(ddof=1))
    se = sd / math.sqrt(units)
    rng = np.random.Generator(np.random.PCG64(seed + offset))
    generated = rng.normal(estimate, sd, (count, units))
    samples = np.column_stack(
        (generated.mean(axis=1), generated.std(axis=1, ddof=1) / math.sqrt(units))
    )
    critical = float(importlib.import_module("scipy.stats").t.ppf(0.975, units - 1))
    return {
        "seed": seed,
        "bootstrap_seed": seed + offset,
        "status": "fitted",
        "requested_refits": count,
        "successful_refits": count,
        "refit_values_sha256": hashlib.sha256(samples.astype("<f8").tobytes()).hexdigest(),
        "coefficients": {
            "mean": {
                "truth": truth,
                "estimate": estimate,
                "conditional_se": se,
                "intervals": intervals(
                    estimate,
                    se,
                    [(float(b), float(e)) for b, e in samples],
                    count,
                    residual_t=critical,
                ),
            }
        },
    }


def crossed_case(root: Path, setting: str, seed: int, count: int, offset: int) -> dict[str, Any]:
    """Reuse the existing exact grouped design and unchanged REML fit function."""
    from pelicanbench import crossed_candidate, crossed_reml, crossed_scalable, io

    for module in (crossed_candidate, crossed_reml, crossed_scalable, io):
        relative = f"src/pelicanbench/{module.__name__.split('.')[-1]}.py"
        if Path(module.__file__).resolve() != (root / relative).resolve():
            raise ValueError("REML import does not identify the selected checkout")
    generator = runpy.run_path(str(root / "scripts/verify_crossed_scalable.py"))["simulation_rows"]
    specification = runpy.run_path(str(root / "scripts/verify_crossed_reml.py"))["_spec"]
    rows, truths = generator(root, seed, setting)
    record: dict[str, Any] = {
        "seed": seed,
        "bootstrap_seed": seed + offset,
        "requested_refits": count,
        "successful_refits": 0,
        "coefficients": {
            name: {"truth": truth, "estimate": None, "intervals": dict.fromkeys(METHODS)}
            for name, truth in truths.items()
        },
        "refits": [],
    }
    spec = specification(rows, setting)
    try:
        design = crossed_scalable.prepare_design(rows, spec)
        beta, covariance, variances, solver = crossed_reml.fit_reml_vector(
            design, np.asarray([row.outcome for row in design.rows])
        )
        errors = np.sqrt(np.diag(covariance))
        if not np.isfinite(beta).all() or not np.isfinite(errors).all() or np.any(errors <= 0):
            raise ValueError("invalid fitted coefficients or standard errors")
    except (ValueError, np.linalg.LinAlgError) as error:
        return record | {
            "status": "point-fit-rejected",
            "reason": str(error),
            "attempts": getattr(error, "attempts", []),
        }
    if not set(truths).issubset(design.column_names):
        raise ValueError("generator truth coefficients absent from prepared design")
    record.update(status="fitted", point_solver=solver, variance_components=variances.tolist())
    sample_means = design.matrix @ beta
    rng = np.random.Generator(np.random.PCG64(seed + offset))
    estimates: list[tuple[Any, Any]] = []
    for index in range(count):
        generated = sample_means + rng.normal(0, math.sqrt(variances[0]), len(sample_means))
        for variance, group in zip(variances[1:], design.groups.values(), strict=True):
            generated += rng.normal(0, math.sqrt(variance), len(group.levels))[group.codes]
        fitted_solver = None
        try:
            fitted, fitted_covariance, refitted, fitted_solver = crossed_reml.fit_reml_vector(
                design, generated
            )
            fitted_errors = np.sqrt(np.diag(fitted_covariance))
            with np.errstate(divide="ignore", over="ignore", invalid="ignore"):
                roots = (fitted - beta) / fitted_errors
            if (
                not np.isfinite(fitted).all()
                or not np.isfinite(fitted_errors).all()
                or np.any(fitted_errors <= 0)
                or not np.isfinite(roots).all()
            ):
                raise ValueError("invalid refitted coefficients, standard errors or roots")
            estimates.append((fitted, fitted_errors))
            record["refits"].append(
                {
                    "index": index,
                    "status": "fitted",
                    "beta": fitted.tolist(),
                    "se": fitted_errors.tolist(),
                    "variance_components": refitted.tolist(),
                    "solver": fitted_solver,
                }
            )
        except (ValueError, np.linalg.LinAlgError) as error:
            record["refits"].append(
                {
                    "index": index,
                    "status": "rejected",
                    "reason": str(error),
                    "attempts": getattr(error, "attempts", []),
                    "solver": fitted_solver,
                }
            )
    record["successful_refits"] = len(estimates)
    df = None
    if len(rows) <= 256:
        kernels = [
            np.eye(len(rows)),
            *[
                (group.codes[:, None] == group.codes).astype(float)
                for group in design.groups.values()
            ],
        ]
        df = satterthwaite_df(design.matrix, kernels, variances)
    student = importlib.import_module("scipy.stats").t
    residual_df = len(rows) - len(design.column_names)
    residual_t = float(student.ppf(0.975, residual_df))
    record["satterthwaite_df"] = None if df is None else df.tolist()
    record["column_names"] = list(design.column_names)
    record["input_hash"] = io.content_hash([row.model_dump(mode="json") for row in design.rows])
    record["specification"] = spec.model_dump(mode="json")
    for i, name in enumerate(design.column_names):
        if name not in truths:
            continue
        record["coefficients"][name] = {
            "truth": truths[name],
            "estimate": float(beta[i]),
            "conditional_se": float(errors[i]),
            "intervals": intervals(
                float(beta[i]),
                float(errors[i]),
                [(float(b[i]), float(e[i])) for b, e in estimates],
                count,
                residual_t=residual_t,
                satterthwaite_t=None if df is None else float(student.ppf(0.975, df[i])),
            ),
        }
    return record


def summarize(records: list[dict[str, Any]], requested: int) -> dict[str, Any]:
    """No complete-case denominator substitution and no automatic method selection."""
    if type(requested) is not int or not 0 < len(records) <= requested:
        raise ValueError("invalid outer denominator")
    names = sorted({name for record in records for name in record["coefficients"]})
    binomtest = importlib.import_module("scipy.stats").binomtest
    results = {}
    for name in names:
        rows = [record["coefficients"][name] for record in records]
        errors = [row["estimate"] - row["truth"] for row in rows if row["estimate"] is not None]
        methods = {}
        for method in METHODS:
            available = [
                (row["truth"], row["intervals"][method])
                for row in rows
                if row["intervals"][method] is not None
            ]
            covered = sum(low <= truth <= high for truth, (low, high) in available)
            wilson = binomtest(covered, requested).proportion_ci(method="wilson")
            methods[method] = {
                "covered": covered,
                "available": len(available),
                "unavailable": requested - len(available),
                "requested": requested,
                "coverage_unconditional": covered / requested,
                "coverage_conditional": covered / len(available) if available else None,
                "wilson95": [float(wilson.low), float(wilson.high)],
                "mean_width": float(np.mean([high - low for _, (low, high) in available]))
                if available
                else None,
            }
        results[name] = {
            "point_fits": len(errors),
            "bias": float(np.mean(errors)) if errors else None,
            "rmse": float(np.sqrt(np.mean(np.square(errors)))) if errors else None,
            "methods": methods,
        }
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("reference", "smoke", "development"), required=True)
    parser.add_argument("--setting")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    plan = json.loads((ROOT / PLAN).read_text())
    if (
        plan["methods"] != list(METHODS)
        or plan["confidence"] != 0.95
        or plan["minimum_successful_refit_fraction"] != 0.95
        or plan["confirmatory_eligible"] is not False
        or plan["uncertainty_coverage_qualified"] is not False
        or plan["empirical_release_claim_permitted"] is not False
    ):
        raise ValueError("advisory method or authority contract differs")
    ranges = seed_ranges(plan)
    source_paths = list(SOURCES)
    if args.stage == "reference":
        cases = plan["reference"]["cases"]
        config = plan["reference"]
        base = config["base_seed"]
        if args.setting is not None:
            parser.error("reference runs all predeclared cases")
    else:
        cases = [{"name": name} for name in plan["crossed"]["settings"]]
        config = plan["crossed"][args.stage]
        base = plan["crossed"]["base_seed"]
        if args.stage == "development":
            base += plan["crossed"]["development_seed_offset"]
        if args.setting not in [case["name"] for case in cases]:
            parser.error("crossed runs require an exact predeclared --setting")
        qualifier = runpy.run_path(str(ROOT / "scripts/verify_crossed_reml.py"))
        qualifier["pinned_runtime"](ROOT)
        source_paths += [*qualifier["SOURCES"], "src/pelicanbench/io.py", "uv.lock"]
    source_hashes = {path: sha(ROOT / path) for path in source_paths}
    args.output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    reports = {}
    with (args.output / "draws.jsonl").open("x", encoding="utf-8") as journal:
        journal.write(
            json.dumps(
                {
                    "type": "execution-header",
                    "stage": args.stage,
                    "source_hashes": source_hashes,
                    "seed_ranges": ranges,
                }
            )
            + "\n"
        )
        journal.flush()
        for setting_index, case in enumerate(cases):
            setting = case["name"]
            if args.setting is not None and args.setting != setting:
                continue
            records = []
            for index in range(config["outer_draws"]):
                seed = base + setting_index * plan["setting_seed_stride"] + index
                offset = plan["bootstrap_seed_offset"]
                if args.stage == "reference":
                    record = reference_case(case, seed, config["bootstrap_draws"], offset)
                else:
                    record = crossed_case(ROOT, setting, seed, config["bootstrap_draws"], offset)
                records.append(record)
                journal.write(json.dumps({"setting": setting, **record}, allow_nan=False) + "\n")
                journal.flush()
                if (
                    args.stage != "reference"
                    and time.monotonic() - started > config["maximum_elapsed_seconds"]
                ):
                    break
            reports[setting] = {
                "requested": config["outer_draws"],
                "observed": len(records),
                "coefficients": summarize(records, config["outer_draws"]),
            }
    if source_hashes != {path: sha(ROOT / path) for path in source_paths}:
        raise ValueError("source changed during execution")
    elapsed = time.monotonic() - started
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (
        1024 ** (2 if platform.system() == "Darwin" else 1)
    )
    complete = all(r["requested"] == r["observed"] for r in reports.values())
    resources_passed = args.stage == "reference" or (
        elapsed <= config["maximum_elapsed_seconds"]
        and peak <= plan["crossed"]["maximum_peak_rss_mib"]
    )
    report = {
        "stage": args.stage,
        "status": "completed" if complete else "incomplete",
        "source_hashes": source_hashes,
        "seed_ranges": ranges,
        "journal_sha256": sha(args.output / "draws.jsonl"),
        "runtime": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "numpy": np.__version__,
            "scipy": importlib.metadata.version("scipy"),
        },
        "elapsed_seconds": elapsed,
        "peak_rss_mib": peak,
        "resources_passed": resources_passed,
        "settings": reports,
        "method_selected": None,
        "confirmatory_eligible": False,
        "uncertainty_coverage_qualified": False,
        "empirical_release_claim_permitted": False,
    }
    (args.output / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    print(
        json.dumps(
            {
                "status": report["status"],
                "resources_passed": resources_passed,
                "elapsed_seconds": elapsed,
            }
        )
    )
    return 0 if complete and resources_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
