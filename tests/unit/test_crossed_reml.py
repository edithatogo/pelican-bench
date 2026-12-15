"""Independent restricted likelihood algebra and optimizer acceptance contracts."""

from __future__ import annotations

import runpy
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from pelicanbench import crossed_reml as reml
from pelicanbench.crossed_candidate import CrossedSpecification
from pelicanbench.crossed_scalable import GroupedPrecision, prepare_design


@pytest.fixture
def design(root: Path):
    generate = runpy.run_path(str(root / "scripts/verify_crossed_candidate.py"))["synthetic_rows"]
    rows = generate(20261215, setting="repeated")
    specification = CrossedSpecification(
        outcome_id=rows[0].outcome_id, assessment_kind="human", evaluator_artifact_interaction=True
    )
    return prepare_design(rows, specification)


def _dense_covariance(design, ratios):
    result = np.eye(len(design.rows))
    for variance, group in zip(ratios, design.groups.values(), strict=True):
        result += variance * (group.codes[:, None] == group.codes[None, :])
    return result


@pytest.mark.parametrize("ratios", [[2.0, 0.5, 0.4, 0.2], [0.0, 0.5, 0.0, 0.2]])
def test_grouped_determinant_and_kernel_traces_match_dense_reference(design, ratios):
    precision = GroupedPrecision(design.groups, np.array([1.0, *ratios]))
    covariance = _dense_covariance(design, ratios)
    inverse = np.linalg.inv(covariance)
    assert reml.grouped_logdet(precision) == pytest.approx(
        np.linalg.slogdet(covariance)[1], abs=1e-8
    )
    for group in design.groups.values():
        kernel = (group.codes[:, None] == group.codes[None, :]).astype(float)
        expected = np.trace(inverse @ kernel)
        assert reml.precision_kernel_trace(precision, group) == pytest.approx(expected, abs=1e-8)


def test_profile_objective_and_derivatives_match_independent_dense_reml(design):
    y = np.array([row.outcome for row in design.rows])
    eta = np.log1p([2.0, 0.5, 0.4, 0.2])
    objective = reml.ProfileREML(design, y)
    actual, gradient = objective.value_gradient(eta)
    covariance = _dense_covariance(design, np.expm1(eta))
    inverse = np.linalg.inv(covariance)
    information = design.matrix.T @ inverse @ design.matrix
    beta = np.linalg.solve(information, design.matrix.T @ inverse @ y)
    residual = y - design.matrix @ beta
    dof = len(y) - design.matrix.shape[1]
    sigma2 = float(residual @ inverse @ residual) / dof
    expected = (
        0.5
        * (
            np.linalg.slogdet(covariance)[1]
            + np.linalg.slogdet(information)[1]
            + dof * np.log(sigma2)
        )
        / dof
    )
    assert objective.degrees_of_freedom == dof
    assert actual == pytest.approx(expected, abs=1e-8)
    step = 1e-5
    numerical = []
    for index in range(len(eta)):
        increment = np.zeros_like(eta)
        increment[index] = step
        plus = objective.value_gradient(eta + increment)[0]
        minus = objective.value_gradient(eta - increment)[0]
        numerical.append((plus - minus) / (2 * step))
    np.testing.assert_allclose(gradient, numerical, rtol=1e-5, atol=1e-7)


def test_lower_boundary_kkt_allows_positive_gradient_but_rejects_descent():
    eta = np.array([0.0, 1.0])
    assert reml.projected_gradient(eta, np.array([4.0, 0.0])) == 0.0
    assert reml.projected_gradient(eta, np.array([-4.0, 0.0])) == 4.0
    assert reml.projected_gradient(eta, np.array([0.0, 0.2])) == 0.2


def test_search_ceiling_or_optimizer_failure_cannot_supply_an_estimate(design):
    y = np.array([row.outcome for row in design.rows])
    calls = []

    def ceiling(fun, start, **kwargs):
        calls.append(start.copy())
        return SimpleNamespace(
            x=np.full(len(start), np.log1p(reml.MAX_VARIANCE_RATIO)),
            success=True,
            status=0,
            message="controlled ceiling result",
            nit=1,
            nfev=1,
        )

    with pytest.raises(reml.REMLFitError, match=r"converged interior|boundary") as caught:
        reml.fit_reml_vector(design, y, optimizer=ceiling)
    assert len(calls) == 3
    assert len(caught.value.attempts) == 3
    assert all(a["ceiling_reached"] for a in caught.value.attempts)


def test_exact_fixed_mean_is_rejected_without_a_variance_floor(design):
    y = design.matrix @ np.linspace(0.1, 0.2, design.matrix.shape[1])
    with pytest.raises(ValueError, match="residual"):
        reml.ProfileREML(design, y)


def test_analytic_zero_component_boundary_survives_failed_fixed_starts(design):
    # Noise orthogonal to X and every random-intercept incidence has no
    # between-group signal. The random components attain zero and residual
    # REML variance is its within-space squared norm divided by n-p.
    incidence = [
        (group.codes[:, None] == np.arange(len(group.levels))[None, :]).astype(float)
        for group in design.groups.values()
    ]
    combined = np.column_stack([design.matrix, *incidence])
    values = np.random.Generator(np.random.PCG64(17)).normal(size=len(design.rows))
    residual = values - combined @ np.linalg.lstsq(combined, values, rcond=None)[0]
    assert np.linalg.norm(residual) > 1
    beta = np.linspace(0.1, 0.2, design.matrix.shape[1])
    outcome = design.matrix @ beta + residual
    calls = []

    def boundary_solution(fun, start, **kwargs):
        calls.append(start.copy())
        if len(calls) == 2:
            raise ValueError("controlled optimizer failure")
        return SimpleNamespace(
            x=np.zeros(len(start)),
            success=len(calls) == 3,
            status=0 if len(calls) == 3 else 2,
            message="analytic boundary" if len(calls) == 3 else "controlled nonconvergence",
            nit=0,
            nfev=1,
        )

    actual_beta, covariance, variances, solver = reml.fit_reml_vector(
        design, outcome, optimizer=boundary_solution
    )
    expected_residual = residual @ residual / (len(outcome) - len(beta))
    expected_covariance = expected_residual * np.linalg.inv(design.matrix.T @ design.matrix)
    np.testing.assert_allclose(actual_beta, beta, rtol=0, atol=1e-12)
    np.testing.assert_allclose(covariance, expected_covariance, rtol=1e-12, atol=1e-12)
    np.testing.assert_allclose(variances, [expected_residual, *np.zeros(len(design.groups))])
    np.testing.assert_allclose(np.expm1(np.asarray(calls))[:, 0], [0.1, 1.0, 10.0])
    assert [attempt["accepted"] for attempt in solver["attempts"]] == [False, False, True]
    assert solver["attempts"][1]["reason"] == "controlled optimizer failure"
    assert solver["selected_attempt"] == 2
    assert solver["fallback_estimator_used"] is False


@pytest.mark.parametrize("version", [None, "1.16.0"])
def test_missing_or_unreviewed_optional_runtime_fails_closed(design, monkeypatch, version):
    def package_version(name):
        if version is None:
            raise reml.importlib.metadata.PackageNotFoundError(name)
        return version

    monkeypatch.setattr(reml.importlib.metadata, "version", package_version)
    with pytest.raises(ValueError, match=r"SciPy|scipy"):
        reml.fit_reml_vector(design, np.array([row.outcome for row in design.rows]))
