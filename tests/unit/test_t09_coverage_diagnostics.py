"""Retained negative evidence must survive recounting and malformed input rejection."""

from __future__ import annotations

import copy
import json
import math
import runpy
from pathlib import Path

import pytest

from pelicanbench.design_assurance import wilson_interval


@pytest.fixture
def diagnostic(t09_runtime_root: Path):
    return runpy.run_path(str(t09_runtime_root / "scripts/diagnose_t09_coverage.py"))


@pytest.fixture
def report():
    config = {
        "settings": ["controlled"],
        "draws_per_setting": 4,
        "base_seed": 10,
        "bootstrap_draws": 19,
        "nominal_coverage": 0.95,
        "provisional_diagnostic_coverage_floor": 0.90,
        "maximum_elapsed_seconds": 1800,
        "maximum_process_peak_rss_mib": 512,
    }
    draws = []
    for index, interval in enumerate(([0.0, 1.0], [1.0, 2.0], None)):
        successful = 19 if interval is not None else 18
        solver = {"attempts": [{"accepted": True}] * 3}
        draws.append(
            {
                "setting": "controlled",
                "seed": 10 + index,
                "status": "candidate-intervals-computed"
                if interval is not None
                else "insufficient-successful-refits",
                "fit": {
                    "solver": solver,
                    "boundary_components": [],
                    "coefficients": {
                        "beta": {
                            "estimate": 0.5 + index,
                            "conditional_standard_error": 0.2,
                            "bootstrap_interval": interval,
                        }
                    },
                    "bootstrap": {
                        "seed": 1000010 + index,
                        "requested": 19,
                        "fitted": successful,
                        "replacement_draws": 0,
                        "successful_draw_indices": list(range(successful)),
                        "successful_solver_attempts": [
                            {"index": j, **solver} for j in range(successful)
                        ],
                        "rejected_draws": []
                        if interval is not None
                        else [{"index": 18, "attempts": [{"accepted": False}]}],
                    },
                },
            }
        )
    draws.append(
        {
            "setting": "controlled",
            "seed": 13,
            "status": "point-fit-rejected",
            "attempts": [{"accepted": False}],
        }
    )
    return {
        "plan": {"simulation": config, "method": {"minimum_successful_bootstrap_fraction": 0.95}},
        "confirmatory_eligible": False,
        "uncertainty_coverage_qualified": False,
        "independent_statistical_review_complete": False,
        "empirical_release_claim_permitted": False,
        "result": {
            "passed": False,
            "resource_criteria_passed": True,
            "elapsed_seconds": 1.0,
            "process_peak_rss_mib": 100.0,
            "settings": [
                {
                    "setting": "controlled",
                    "requested": 4,
                    "point_fits": 3,
                    "intervals_available": 2,
                    "draws": draws,
                    "coefficient_diagnostics": {
                        "beta": {
                            "truth": 0.5,
                            "covered": 1,
                            "coverage_requested_draws": 0.25,
                            "coverage_available_intervals": 0.5,
                            "wilson_interval_requested_draws": list(wilson_interval(1, 4)),
                            "provisional_diagnostic_criteria_passed": False,
                        }
                    },
                }
            ],
        },
    }


def test_requested_denominator_retains_point_failure_and_unavailable_interval(diagnostic, report):
    result = diagnostic["diagnose"](report, report["plan"])
    cell = result["settings"][0]["coefficients"]["beta"]
    assert cell["coverage_requested_draws"] == 0.25
    assert cell["coverage_available_intervals"] == 0.5
    assert cell["unavailable_intervals"] == 2
    assert cell["misses_below_truth"] == 0
    assert cell["misses_above_truth"] == 1
    assert result["evidence_validation_passed"] is True
    assert result["coverage_gate_passed"] is False


def test_wilson_recount_accepts_platform_roundoff(diagnostic, report, monkeypatch):
    stored = report["result"]["settings"][0]["coefficient_diagnostics"]["beta"]
    lower, upper = stored["wilson_interval_requested_draws"]
    reconstructed = (math.nextafter(lower, math.inf), math.nextafter(upper, -math.inf))
    monkeypatch.setattr(diagnostic["design_assurance"], "wilson_interval", lambda *_: reconstructed)
    result = diagnostic["diagnose"](report, report["plan"])
    cell = result["settings"][0]["coefficients"]["beta"]
    assert cell["wilson_interval_requested_draws"] == list(reconstructed)
    assert cell["covered"] == 1
    assert cell["coverage_requested_draws"] == 0.25
    assert result["coverage_gate_passed"] is False


def test_wilson_recount_rejects_material_difference(diagnostic, report, monkeypatch):
    stored = report["result"]["settings"][0]["coefficient_diagnostics"]["beta"]
    lower, upper = stored["wilson_interval_requested_draws"]
    monkeypatch.setattr(
        diagnostic["design_assurance"], "wilson_interval", lambda *_: (lower, upper + 1e-8)
    )
    with pytest.raises(ValueError):
        diagnostic["diagnose"](report, report["plan"])


def test_roundoff_cannot_change_a_coverage_decision(diagnostic, report, monkeypatch):
    # Controlled boundary case, separate from the immutable acceptance campaign.
    report["plan"]["simulation"]["provisional_diagnostic_coverage_floor"] = 0.25
    report["result"]["passed"] = True
    stored = report["result"]["settings"][0]["coefficient_diagnostics"]["beta"]
    stored["wilson_interval_requested_draws"] = [0.0, 0.95]
    stored["provisional_diagnostic_criteria_passed"] = True
    monkeypatch.setattr(diagnostic["design_assurance"], "wilson_interval", lambda *_: (0.0, 0.95))
    assert diagnostic["diagnose"](report, report["plan"])["coverage_gate_passed"] is True
    monkeypatch.setattr(
        diagnostic["design_assurance"],
        "wilson_interval",
        lambda *_: (0.0, math.nextafter(0.95, 0.0)),
    )
    with pytest.raises(ValueError, match="coefficient diagnosis"):
        diagnostic["diagnose"](report, report["plan"])


@pytest.mark.parametrize(
    "fault", ["duplicate", "missing", "interval", "promotion", "plan", "refit"]
)
def test_inconsistent_evidence_rejects(diagnostic, report, fault):
    plan = copy.deepcopy(report["plan"])
    setting = report["result"]["settings"][0]
    if fault == "duplicate":
        setting["draws"][1] = copy.deepcopy(setting["draws"][0])
    elif fault == "missing":
        setting["draws"].pop()
    elif fault == "interval":
        setting["draws"][0]["fit"]["coefficients"]["beta"]["bootstrap_interval"] = [2, 3]
    elif fault == "promotion":
        report["uncertainty_coverage_qualified"] = True
    elif fault == "plan":
        report["plan"]["simulation"]["base_seed"] = 11
    else:
        setting["draws"][0]["fit"]["bootstrap"]["successful_draw_indices"][1] = 0
    with pytest.raises(ValueError):
        diagnostic["diagnose"](report, plan)


def test_tampered_archive_rejects_before_parsing(diagnostic, root: Path, tmp_path: Path):
    relative = Path("benchmark/evidence/advisory/t09/crossed-reml-reviewed-retention.json")
    destination = tmp_path / relative
    destination.parent.mkdir(parents=True)
    destination.write_bytes((root / relative).read_bytes())
    manifest = json.loads(destination.read_text())
    (tmp_path / manifest["archive"]["path"]).write_bytes(b"not the retained archive")
    with pytest.raises(ValueError, match="archive"):
        diagnostic["load_evidence"](tmp_path)


def test_runtime_rejects_wrong_import_path(
    diagnostic, t09_runtime_root: Path, tmp_path: Path, monkeypatch
):
    monkeypatch.setattr(
        diagnostic["design_assurance"], "__file__", str(tmp_path / "design_assurance.py")
    )
    with pytest.raises(ValueError, match="imported design_assurance"):
        diagnostic["runtime_binding"](t09_runtime_root)


def test_actual_retained_archive_keeps_every_failure(
    diagnostic, root: Path, t09_runtime_root: Path
):
    runtime = diagnostic["runtime_binding"](t09_runtime_root)
    report, plan, bindings = diagnostic["load_evidence"](root)
    result = diagnostic["diagnose"](report, plan)
    cells = [cell for setting in result["settings"] for cell in setting["coefficients"].values()]
    failed = [cell for cell in cells if not cell["provisional_diagnostic_criteria_passed"]]
    assert len(cells) == 65
    assert len(failed) == 16
    assert {cell["covered"] for cell in failed} == {17}
    assert result["evidence_validation_passed"] is True
    assert result["coverage_gate_passed"] is False
    assert diagnostic["runtime_binding"](t09_runtime_root) == runtime
    assert all(key in bindings for key in (diagnostic["PLAN"], diagnostic["RETENTION"]))
