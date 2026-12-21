#!/usr/bin/env python3
"""Recount retained T09 coverage failures without fitting or changing acceptance."""

from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import math
import platform
import statistics
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

from pelicanbench import design_assurance, io

RETENTION = "benchmark/evidence/advisory/t09/crossed-reml-reviewed-retention.json"
RETENTION_SHA256 = "8ccc28248d6bd230d47611a25a0261544adf3c387e876800aa9ea62885bde7cf"
PLAN = "benchmark/qualification/t09-crossed-reml-plan.json"
# Permit only binary64 roundoff when reconstructing probability endpoints across
# libm implementations. This is never applied to counts or acceptance decisions.
WILSON_RECOUNT_ABSOLUTE_TOLERANCE = 8 * math.ulp(1.0)
PROMOTION_FLAGS = (
    "confirmatory_eligible",
    "uncertainty_coverage_qualified",
    "independent_statistical_review_complete",
    "empirical_release_claim_permitted",
)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def runtime_binding(root: Path) -> dict[str, Any]:
    """Bind actual imports; a same-named installed package is not this checkout."""
    root = root.resolve()
    script = Path(__file__).resolve()
    require(
        script == root / "scripts/diagnose_t09_coverage.py",
        "diagnostic script is not from the selected checkout",
    )
    sources = {"scripts/diagnose_t09_coverage.py": io.file_hash(script)}
    for name, module in (("design_assurance", design_assurance), ("io", io)):
        actual = Path(module.__file__).resolve()
        relative = f"src/pelicanbench/{name}.py"
        require(
            actual == root / relative,
            f"imported {name} is not from the selected checkout",
        )
        sources[relative] = io.file_hash(actual)
    sources["uv.lock"] = io.file_hash(root / "uv.lock")
    return {
        "python": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "packages": {name: importlib.metadata.version(name) for name in ("numpy", "pydantic")},
        "source_hashes": sources,
    }


def load_evidence(root: Path) -> tuple[dict[str, Any], dict[str, Any], dict[str, str]]:
    """Read only the anchored archive; never extract or overwrite retained bytes."""
    retention_bytes = (root / RETENTION).read_bytes()
    require(
        hashlib.sha256(retention_bytes).hexdigest() == RETENTION_SHA256,
        "retention manifest does not match the reviewed immutable digest",
    )
    retention = json.loads(retention_bytes)
    archive = root / retention["archive"]["path"]
    require(
        archive.stat().st_size == retention["archive"]["bytes"]
        and io.file_hash(archive) == "sha256:" + retention["archive"]["sha256"],
        "retained archive byte count or digest differs",
    )
    members = {}
    with zipfile.ZipFile(archive) as handle:
        require(
            sorted(handle.namelist()) == sorted(retention["members"]),
            "retained archive member inventory differs",
        )
        for name, identity in retention["members"].items():
            require(handle.getinfo(name).file_size == identity["bytes"], "member size differs")
            payload = handle.read(name)
            require(
                hashlib.sha256(payload).hexdigest() == identity["sha256"],
                "retained member digest differs",
            )
            members[name] = payload
    report = json.loads(members["crossed-reml-simulation-reviewed.json"])
    journal = iter(members["crossed-reml-simulation-reviewed.draws.jsonl"].splitlines())
    header = json.loads(next(journal))
    require(
        header
        == {
            "type": "execution-header",
            "mode": "simulation",
            "plan": report["plan"],
            "source_hashes": report["source_hashes"],
            "packages": report["runtime"]["packages"],
        },
        "journal header differs from the retained report",
    )
    rows = [row for setting in report["result"]["settings"] for row in setting["draws"]]
    for raw, row in zip(journal, rows, strict=True):
        require(json.loads(raw) == row, "journal and report outer records differ")
    require(
        report["source_unchanged_during_execution"] is True,
        "retained source changed during execution",
    )
    plan = json.loads((root / PLAN).read_text())
    require(
        io.file_hash(root / PLAN) == report["source_hashes"][PLAN],
        "current qualification plan differs from the executed frozen plan",
    )
    return (
        report,
        plan,
        {
            RETENTION: "sha256:" + RETENTION_SHA256,
            retention["archive"]["path"]: "sha256:" + retention["archive"]["sha256"],
            **{name: "sha256:" + item["sha256"] for name, item in retention["members"].items()},
            PLAN: io.file_hash(root / PLAN),
        },
    )


def diagnose(report: dict[str, Any], plan: dict[str, Any]) -> dict[str, Any]:
    require(report["plan"] == plan, "report and frozen plan differ")
    require(
        all(report.get(key) is False for key in PROMOTION_FLAGS),
        "retained diagnostic has an unsupported qualification or promotion claim",
    )
    config = plan["simulation"]
    settings = report["result"]["settings"]
    require(
        [item["setting"] for item in settings] == config["settings"],
        "planned setting inventory differs",
    )
    output = []
    for offset, setting in enumerate(settings):
        count = config["draws_per_setting"]
        records = setting["draws"]
        expected_seeds = list(
            range(
                config["base_seed"] + offset * 1000,
                config["base_seed"] + offset * 1000 + count,
            )
        )
        require(
            [row["seed"] for row in records] == expected_seeds
            and all(row["setting"] == setting["setting"] for row in records)
            and setting["requested"] == count,
            "missing, duplicate or unexpected outer draw",
        )
        point_attempts, bootstrap_attempts, fits = [], [], []
        for row in records:
            if row["status"] == "point-fit-rejected":
                require("fit" not in row, "rejected point fit contains fitted estimates")
                point_attempts.extend(row["attempts"])
                continue
            require(
                row["status"] in {"candidate-intervals-computed", "insufficient-successful-refits"},
                "unrecognized outer fit status",
            )
            fit = row["fit"]
            require(
                not any(
                    fit.get(key, False) for key in (*PROMOTION_FLAGS, "independent_review_complete")
                ),
                "fit has an unsupported qualification or promotion claim",
            )
            require(
                set(fit["coefficients"]) == set(setting["coefficient_diagnostics"]),
                "coefficient inventory differs",
            )
            point_attempts.extend(fit["solver"]["attempts"])
            bootstrap = fit["bootstrap"]
            successes = bootstrap["successful_draw_indices"]
            rejected = bootstrap["rejected_draws"]
            require(
                bootstrap["requested"] == config["bootstrap_draws"]
                and bootstrap["seed"] == row["seed"] + 1000000
                and bootstrap["replacement_draws"] == 0
                and bootstrap["fitted"] == len(successes)
                and sorted(successes + [draw["index"] for draw in rejected])
                == list(range(bootstrap["requested"]))
                and [draw["index"] for draw in bootstrap["successful_solver_attempts"]]
                == successes,
                "bootstrap draw inventory, seed or denominator differs",
            )
            for draw in bootstrap["successful_solver_attempts"] + rejected:
                bootstrap_attempts.extend(draw["attempts"])
            available = len(successes) >= math.ceil(
                plan["method"]["minimum_successful_bootstrap_fraction"] * bootstrap["requested"]
            )
            require(
                (row["status"] == "candidate-intervals-computed") == available,
                "bootstrap availability does not follow the retained refit rule",
            )
            require(
                all(
                    (cell["bootstrap_interval"] is not None) == available
                    for cell in fit["coefficients"].values()
                ),
                "interval availability differs",
            )
            fits.append(fit)
        available = sum(row["status"] == "candidate-intervals-computed" for row in records)
        require(
            setting["point_fits"] == len(fits) and setting["intervals_available"] == available,
            "stored fit or interval denominator differs",
        )
        coefficients = {}
        for name, stored in setting["coefficient_diagnostics"].items():
            truth = stored["truth"]
            cells = [fit["coefficients"][name] for fit in fits]
            estimates = [cell["estimate"] for cell in cells]
            errors = [estimate - truth for estimate in estimates]
            intervals = [
                cell["bootstrap_interval"]
                for cell in cells
                if cell["bootstrap_interval"] is not None
            ]
            require(
                all(
                    math.isfinite(value)
                    for value in [
                        truth,
                        *estimates,
                        *(cell["conditional_standard_error"] for cell in cells),
                        *(value for interval in intervals for value in interval),
                    ]
                )
                and all(
                    len(interval) == 2 and interval[0] <= interval[1] for interval in intervals
                ),
                "coefficient or interval is invalid",
            )
            covered = sum(low <= truth <= high for low, high in intervals)
            wilson = list(design_assurance.wilson_interval(covered, count))
            passed = (
                covered / count >= config["provisional_diagnostic_coverage_floor"]
                and wilson[0] <= config["nominal_coverage"] <= wilson[1]
            )
            recounted = {
                "truth": truth,
                "covered": covered,
                "coverage_requested_draws": covered / count,
                "coverage_available_intervals": covered / available if available else None,
                "wilson_interval_requested_draws": wilson,
                "provisional_diagnostic_criteria_passed": passed,
            }
            stored_wilson = stored.get("wilson_interval_requested_draws")
            require(
                isinstance(stored_wilson, list)
                and len(stored_wilson) == 2
                and all(
                    isinstance(value, (int, float))
                    and not isinstance(value, bool)
                    and math.isfinite(value)
                    and 0.0 <= value <= 1.0
                    for value in stored_wilson
                )
                and all(
                    math.isclose(
                        recorded,
                        reconstructed,
                        rel_tol=0.0,
                        abs_tol=WILSON_RECOUNT_ABSOLUTE_TOLERANCE,
                    )
                    for recorded, reconstructed in zip(stored_wilson, wilson, strict=True)
                ),
                "stored Wilson interval differs from requested-draw recount",
            )
            require(
                stored == recounted | {"wilson_interval_requested_draws": stored_wilson},
                "stored coefficient diagnosis differs from requested-draw recount",
            )
            sd = statistics.stdev(estimates) if len(estimates) > 1 else None
            coefficients[name] = recounted | {
                "bias": statistics.fmean(errors) if errors else None,
                "bias_monte_carlo_standard_error": sd / math.sqrt(len(estimates))
                if sd is not None
                else None,
                "empirical_standard_deviation": sd,
                "root_mean_squared_error": math.sqrt(statistics.fmean(error**2 for error in errors))
                if errors
                else None,
                "mean_conditional_standard_error": statistics.fmean(
                    cell["conditional_standard_error"] for cell in cells
                )
                if cells
                else None,
                "median_interval_width": statistics.median(high - low for low, high in intervals)
                if intervals
                else None,
                "misses_below_truth": sum(high < truth for low, high in intervals),
                "misses_above_truth": sum(low > truth for low, high in intervals),
                "unavailable_intervals": count - available,
            }
        output.append(
            {
                "setting": setting["setting"],
                "requested": count,
                "point_fits": len(fits),
                "intervals_available": available,
                "coefficients": coefficients,
                "point_boundary_counts": dict(
                    sorted(
                        Counter(name for fit in fits for name in fit["boundary_components"]).items()
                    )
                ),
                "point_optimizer_starts": len(point_attempts),
                "rejected_point_optimizer_starts": sum(
                    not attempt["accepted"] for attempt in point_attempts
                ),
                "bootstrap_optimizer_starts": len(bootstrap_attempts),
                "rejected_bootstrap_optimizer_starts": sum(
                    not attempt["accepted"] for attempt in bootstrap_attempts
                ),
            }
        )
    gate = all(
        cell["provisional_diagnostic_criteria_passed"]
        for setting in output
        for cell in setting["coefficients"].values()
    )
    result = report["result"]
    resources = (
        result["elapsed_seconds"] <= config["maximum_elapsed_seconds"]
        and result["process_peak_rss_mib"] <= config["maximum_process_peak_rss_mib"]
    )
    require(
        result["resource_criteria_passed"] == resources
        and result["passed"] == (gate and resources),
        "stored campaign acceptance differs from the unchanged criteria",
    )
    return {
        "schema_version": "pelicanbench.t09-retained-coverage-diagnosis.v1",
        "scope": "Descriptive recount of existing synthetic evidence; no new fit or qualification.",
        "evidence_validation_passed": True,
        "coverage_gate_passed": gate,
        "retained_resource_gate_passed": resources,
        "evidence_level": "E2",
        **dict.fromkeys(PROMOTION_FLAGS, False),
        "settings": output,
        "monte_carlo_limits": {
            "outer_draws_per_setting": config["draws_per_setting"],
            "coverage_standard_error_at_nominal": math.sqrt(
                config["nominal_coverage"]
                * (1 - config["nominal_coverage"])
                / config["draws_per_setting"]
            ),
            "requested_bootstrap_draws": config["bootstrap_draws"],
            "expected_draws_per_nominal_tail": config["bootstrap_draws"]
            * (1 - config["nominal_coverage"])
            / 2,
            "qualification_permitted": False,
        },
        "limitations": [
            "The original failed acceptance gate, seeds, estimator and thresholds are unchanged.",
            "Bias and empirical dispersion describe finite simulations, not empirical model or human effects.",
            "Noncoverage alone does not identify its cause; numerical agreement does not calibrate intervals.",
            "Bootstrap roots are not retained; interval endpoints cannot quantify bootstrap tail Monte Carlo error.",
            "No finite-sample correction, fresh independent campaign or independent human review is supplied.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    require(not args.output.exists(), "diagnosis output must be new")
    root = Path(__file__).resolve().parents[1]
    runtime = runtime_binding(root)
    report, plan, bindings = load_evidence(root)
    result = diagnose(report, plan)
    result["input_bindings"] = bindings
    result["diagnostic_runtime"] = runtime
    result["diagnostic_source_sha256"] = runtime["source_hashes"][
        "scripts/diagnose_t09_coverage.py"
    ]
    require(
        runtime_binding(root) == runtime,
        "diagnostic sources or runtime changed during execution",
    )
    require(
        all(
            io.file_hash(root / path) == digest
            for path, digest in bindings.items()
            if path.startswith("benchmark/")
        ),
        "retained input sources changed during execution",
    )
    result["source_unchanged_during_execution"] = True
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")
    print(
        json.dumps(
            {
                "evidence_validation_passed": True,
                "coverage_gate_passed": result["coverage_gate_passed"],
            }
        )
    )
    return 0  # Successful recount is distinct from the retained scientific failure.


if __name__ == "__main__":
    raise SystemExit(main())
