"""Reporting must retain optimizer failures and enforce declared resource bounds."""

from __future__ import annotations

import runpy
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from pelicanbench import crossed_reml, crossed_scalable
from pelicanbench.crossed_candidate import CrossedSpecification


@pytest.mark.parametrize("implementation", [crossed_scalable, crossed_reml])
@pytest.mark.parametrize("draws,reject_first", [(0, False), (19, False), (19, True)])
def test_uncertainty_inclusion_requires_an_available_interval(
    root: Path, monkeypatch, implementation, draws, reject_first
):
    generate = runpy.run_path(str(root / "scripts/verify_crossed_candidate.py"))["synthetic_rows"]
    rows = generate(20261215, setting="balanced")
    specification = CrossedSpecification(
        outcome_id=rows[0].outcome_id, assessment_kind=rows[0].assessment_kind
    )
    calls = 0

    def controlled_fit(design, outcome):
        nonlocal calls
        calls += 1
        if reject_first and calls == 2:
            raise ValueError("controlled refit rejection")
        columns = design.matrix.shape[1]
        values = (
            np.full(columns, 0.1),
            np.eye(columns) * 0.01,
            np.ones(len(design.groups) + 1) * 0.01,
        )
        diagnostic = (
            {"attempts": [], "selected_attempt": 0} if implementation is crossed_reml else 0.0
        )
        return (*values, diagnostic)

    function_name = "fit_reml_vector" if implementation is crossed_reml else "_fit_vector"
    monkeypatch.setattr(implementation, function_name, controlled_fit)
    fit = (
        implementation.fit_crossed_reml
        if implementation is crossed_reml
        else implementation.fit_crossed_scalable
    )
    report = fit(rows, specification=specification, bootstrap_draws=draws, seed=47)
    available = draws > 0 and not reject_first
    assert calls == draws + 1
    assert report["variance_estimation_uncertainty_included"] is available
    assert report["bootstrap_variance_components_refit"] is bool(draws)
    assert all(
        (value["bootstrap_interval"] is not None) is available
        for value in report["coefficients"].values()
    )
    if reject_first:
        assert report["bootstrap"]["fitted"] == 18
        assert report["bootstrap"]["requested"] == 19
        assert report["bootstrap"]["replacement_draws"] == 0


@pytest.fixture
def qualifier(root: Path):
    return runpy.run_path(str(root / "scripts/verify_crossed_reml.py"))


def test_compact_receipt_preserves_rejected_starts_inside_successful_refits(qualifier):
    successful_solver = {
        "selected_attempt": 1,
        "attempts": [
            {"start_ratio": 0.1, "accepted": False, "message": "controlled failed start"},
            {"start_ratio": 1.0, "accepted": True, "message": "converged"},
            {"start_ratio": 10.0, "accepted": False, "message": "controlled ceiling"},
        ],
    }
    rejected = {"index": 1, "status": "rejected", "attempts": [{"accepted": False}]}
    original = {
        "bootstrap": {
            "draws": [
                {"index": 0, "status": "fitted", "solver": successful_solver},
                rejected,
            ]
        }
    }
    compact = qualifier["_compact"](original)["bootstrap"]
    assert compact["successful_solver_attempts"] == [{"index": 0, **successful_solver}]
    assert compact["rejected_draws"] == [rejected]
    assert compact["successful_draw_indices"] == [0]
    assert len(original["bootstrap"]["draws"]) == 2


@pytest.mark.parametrize(
    "elapsed,peak_mib,expected",
    [(1.0, 100.0, True), (1.0, 1024.0, False), (1801.0, 100.0, False)],
)
def test_simulation_success_obeys_predeclared_memory_and_time_bounds(
    qualifier, monkeypatch, root: Path, elapsed, peak_mib, expected
):
    function = qualifier["verify_simulations"]
    namespace = function.__globals__
    row = SimpleNamespace(outcome_id="controlled", assessment_kind="human")
    monkeypatch.setattr(
        namespace["runpy"],
        "run_path",
        lambda path: {"simulation_rows": lambda root, seed, setting: ([row], {"beta": 1.0})},
    )
    monkeypatch.setitem(
        namespace,
        "fit_crossed_reml",
        lambda *args, **kwargs: {
            "bootstrap": {"status": "candidate-intervals-computed", "draws": []},
            "coefficients": {"beta": {"bootstrap_interval": [0.0, 2.0]}},
        },
    )
    times = iter((0.0, elapsed))
    monkeypatch.setattr(namespace["time"], "monotonic", lambda: next(times))
    monkeypatch.setattr(namespace["platform"], "system", lambda: "Linux")
    monkeypatch.setattr(
        namespace["resource"],
        "getrusage",
        lambda who: SimpleNamespace(ru_maxrss=peak_mib * 1024),
    )
    plan = {
        "simulation": {
            "settings": ["balanced"],
            "draws_per_setting": 1,
            "bootstrap_draws": 19,
            "base_seed": 20261215,
            "provisional_diagnostic_coverage_floor": 0.90,
            "nominal_coverage": 0.95,
            "maximum_elapsed_seconds": 1800,
            "maximum_process_peak_rss_mib": 512,
        }
    }
    result = function(root, plan, lambda record: None)
    assert result["passed"] is expected
    assert result["resource_criteria_passed"] is expected
    assert result["process_peak_rss_mib"] == peak_mib
    assert result["elapsed_seconds"] == elapsed
    assert (
        result["settings"][0]["coefficient_diagnostics"]["beta"][
            "provisional_diagnostic_criteria_passed"
        ]
        is True
    )
