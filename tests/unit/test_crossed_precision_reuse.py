"""Independent algebra and operation bounds for the advisory REML GLS reuse."""

from __future__ import annotations

import itertools
import runpy
from pathlib import Path

import numpy as np
import pytest

from pelicanbench import crossed_reml as reml
from pelicanbench import crossed_scalable as scalable
from pelicanbench.crossed_candidate import CrossedSpecification


def _groups() -> dict[str, scalable.Group]:
    units = tuple(itertools.product(range(4), range(2), range(2)))
    return {
        "scenario": scalable.group_labels(str(artifact // 2) for artifact, _, _ in units),
        "replicate_artifact": scalable.group_labels(str(artifact) for artifact, _, _ in units),
        "rater": scalable.group_labels(str(evaluator) for _, evaluator, _ in units),
        "evaluator_artifact": scalable.group_labels(
            f"{artifact}/{evaluator}" for artifact, evaluator, _ in units
        ),
    }


@pytest.mark.parametrize("evaluator_variance", [0.0, 0.9])
@pytest.mark.parametrize("pair_variance", [0.0, 0.2])
def test_reusable_gls_result_matches_independent_dense_solve_and_public_tuple(
    evaluator_variance: float, pair_variance: float
):
    groups = _groups()
    variances = np.array([0.5, 0.7, 0.3, evaluator_variance, pair_variance])
    matrix = np.column_stack((np.ones(16), np.arange(16) % 3))
    outcome = 2.5 + 0.4 * matrix[:, 1] + np.sin(np.arange(16))
    covariance = variances[0] * np.eye(16)
    for variance, group in zip(variances[1:], groups.values(), strict=True):
        covariance += variance * (group.codes[:, None] == group.codes[None, :])
    weighted_design = np.linalg.solve(covariance, matrix)
    information = matrix.T @ weighted_design
    expected_beta = np.linalg.solve(information, matrix.T @ np.linalg.solve(covariance, outcome))
    expected_covariance = np.linalg.inv(information)

    result = scalable._grouped_gls_result(
        matrix, outcome, scalable.GroupedPrecision(groups, variances)
    )
    np.testing.assert_allclose(result.weighted_design, weighted_design, rtol=1e-11, atol=1e-11)
    np.testing.assert_allclose(result.beta, expected_beta, rtol=1e-11, atol=1e-11)
    np.testing.assert_allclose(result.covariance, expected_covariance, rtol=1e-11, atol=1e-11)
    assert result.precision_residual < 1e-10

    public_result = scalable.grouped_gls(
        matrix, outcome, scalable.GroupedPrecision(groups, variances)
    )
    assert isinstance(public_result, tuple)
    assert len(public_result) == 3
    np.testing.assert_array_equal(public_result[0], result.beta)
    np.testing.assert_array_equal(public_result[1], result.covariance)
    assert public_result[2] == result.precision_residual


def test_reusable_gls_result_preserves_precision_residual_rejection(monkeypatch):
    precision = scalable.GroupedPrecision(_groups(), np.array([0.5, 0.7, 0.3, 0.9, 0.2]))
    monkeypatch.setattr(precision, "apply", lambda values: np.zeros_like(values))
    with pytest.raises(ValueError, match="explicit numerical residual bound"):
        scalable._grouped_gls_result(np.ones((16, 1)), np.full(16, 2.5), precision)


def test_profile_state_requires_only_batched_design_and_residual_precision_actions(
    root: Path, monkeypatch
):
    generate = runpy.run_path(str(root / "scripts/verify_crossed_candidate.py"))["synthetic_rows"]
    rows = generate(20261215, setting="repeated")
    specification = CrossedSpecification(
        outcome_id=rows[0].outcome_id, assessment_kind="human", evaluator_artifact_interaction=True
    )
    design = scalable.prepare_design(rows, specification)
    outcome = np.asarray([row.outcome for row in design.rows])
    applied_shapes = []
    original = scalable.GroupedPrecision.apply

    def observe(precision, values):
        applied_shapes.append(values.shape)
        return original(precision, values)

    monkeypatch.setattr(scalable.GroupedPrecision, "apply", observe)
    objective = reml.ProfileREML(design, outcome)
    objective.state(np.log1p([2.0, 0.5, 0.4, 0.2]))
    n, p = design.matrix.shape
    assert applied_shapes == [(n, p + 1), (n,)]
