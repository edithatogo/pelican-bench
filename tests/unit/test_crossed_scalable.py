"""Independent algebra, source-compatibility and failure tests for advisory T09 v2."""

from __future__ import annotations

import itertools
import runpy
from pathlib import Path

import numpy as np
import pytest

from pelicanbench import crossed_scalable as scalable
from pelicanbench.crossed_candidate import CrossedSpecification, fit_crossed_candidate


@pytest.fixture
def generate(root: Path):
    return runpy.run_path(str(root / "scripts/verify_crossed_candidate.py"))["synthetic_rows"]


def _groups():
    units = list(itertools.product(range(4), range(2), range(2)))
    return {
        "scenario": scalable.group_labels([str(artifact // 2) for artifact, _, _ in units]),
        "replicate_artifact": scalable.group_labels([str(a) for a, _, _ in units]),
        "rater": scalable.group_labels([str(e) for _, e, _ in units]),
        "evaluator_artifact": scalable.group_labels([f"{a}/{e}" for a, e, _ in units]),
    }


def _dense_kernel(group):
    # Independently assemble covariance by scientific identity, not the operator.
    return (group.codes[:, None] == group.codes[None, :]).astype(float)


def test_grouped_projected_moments_equal_direct_trace_identity():
    groups = _groups()
    x = np.column_stack((np.ones(16), np.arange(16) % 3))
    q, _ = np.linalg.qr(x, mode="reduced")
    p = np.eye(16) - q @ q.T
    kernels = [np.eye(16), *[_dense_kernel(g) for g in groups.values()]]
    expected = np.array([[np.trace(p @ a @ p @ b) for b in kernels] for a in kernels])
    actual = scalable.projected_moment_gram(q, tuple(groups.values()))
    np.testing.assert_allclose(actual, expected, rtol=1e-12, atol=1e-12)


@pytest.mark.parametrize("pair_variance", [0.0, 0.2])
@pytest.mark.parametrize("evaluator_variance", [0.0, 0.9])
def test_nested_and_crossed_precision_matches_dense_inverse(pair_variance, evaluator_variance):
    groups = _groups()
    variances = np.array([0.5, 0.7, 0.3, evaluator_variance, pair_variance])
    covariance = 0.5 * np.eye(16)
    for variance, group in zip(variances[1:], groups.values(), strict=True):
        covariance += variance * _dense_kernel(group)
    rhs = np.column_stack((np.ones(16), np.arange(16), np.sin(np.arange(16))))
    precision = scalable.GroupedPrecision(groups, variances)
    expected = np.linalg.solve(covariance, rhs)
    np.testing.assert_allclose(precision.apply(rhs), expected, rtol=1e-11, atol=1e-11)
    np.testing.assert_allclose(precision.covariance_action(expected), rhs, rtol=1e-11, atol=1e-11)


def test_grouped_gls_retains_exact_shared_effect_variance():
    # Two independent scenario effects, each shared by eight observations.
    # Var(mean) = residual/n + scenario/2 + artifact/4 + rater/2 + pair/8.
    groups = _groups()
    variances = np.array([0.5, 0.7, 0.3, 0.9, 0.2])
    precision = scalable.GroupedPrecision(groups, variances)
    beta, covariance, residual = scalable.grouped_gls(np.ones((16, 1)), np.full(16, 2.5), precision)
    assert beta[0] == pytest.approx(2.5)
    assert covariance[0, 0] == pytest.approx(0.5 / 16 + 0.7 / 2 + 0.3 / 4 + 0.9 / 2 + 0.2 / 8)
    assert residual < 1e-10


def test_precision_rejects_non_nested_identity_and_nonpositive_residual():
    groups = _groups()
    groups["scenario"] = scalable.group_labels([str(index % 3) for index in range(16)])
    with pytest.raises(ValueError, match="nested"):
        scalable.GroupedPrecision(groups, np.array([0.5, 0.7, 0.3, 0.9, 0.2]))
    with pytest.raises(ValueError, match="residual"):
        scalable.GroupedPrecision(_groups(), np.array([0.0, 0.7, 0.3, 0.9, 0.2]))


@pytest.mark.parametrize("setting", ["balanced", "imbalanced", "repeated", "target"])
def test_point_estimates_match_unchanged_dense_predecessor(generate, setting):
    rows = generate(20261215, setting=setting)
    spec = CrossedSpecification(
        outcome_id="synthetic-continuous-dimension",
        assessment_kind="human",
        evaluator_artifact_interaction=setting == "repeated",
        target_interaction=("pelican", "bicycle") if setting == "target" else None,
    )
    expected = fit_crossed_candidate(rows, specification=spec)
    actual = scalable.fit_crossed_scalable(rows, specification=spec, bootstrap_draws=0)
    assert actual["column_names"] == expected["column_names"]
    for name, value in expected["coefficients"].items():
        assert actual["coefficients"][name]["estimate"] == pytest.approx(
            value["estimate"], abs=1e-9
        )
    np.testing.assert_allclose(
        list(actual["variance_components"].values()),
        list(expected["variance_components"].values()),
        rtol=1e-7,
        atol=1e-12,
    )
    np.testing.assert_allclose(
        actual["conditional_coefficient_covariance"],
        expected["conditional_coefficient_covariance"],
        rtol=1e-7,
        atol=1e-12,
    )
    assert actual["confirmatory_eligible"] is False
    assert actual["uncertainty_coverage_qualified"] is False
    assert actual["empirical_release_claim_permitted"] is False


def test_bootstrap_refits_variances_and_is_order_invariant(generate, monkeypatch):
    rows = generate(20261215)
    spec = CrossedSpecification(outcome_id=rows[0].outcome_id, assessment_kind="human")
    original = scalable.estimate_variances
    witnessed = []

    def witness(design, values):
        result = original(design, values)
        witnessed.append(tuple(result))
        return result

    monkeypatch.setattr(scalable, "estimate_variances", witness)
    report = scalable.fit_crossed_scalable(rows, specification=spec, bootstrap_draws=19, seed=47)
    assert len(witnessed) == 20
    assert len(set(witnessed)) > 1
    assert report["bootstrap"]["requested"] == 19
    assert len(report["bootstrap"]["draws"]) == 19
    again = scalable.fit_crossed_scalable(
        list(reversed(rows)), specification=spec, bootstrap_draws=19, seed=47
    )
    assert report == again


def test_failed_bootstrap_draws_are_retained_and_never_replaced(generate, monkeypatch):
    rows = generate(20261215)
    spec = CrossedSpecification(outcome_id=rows[0].outcome_id, assessment_kind="human")
    original = scalable.estimate_variances
    calls = 0

    def controlled_failure(design, values):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise ValueError("deliberate variance refit failure")
        return original(design, values)

    monkeypatch.setattr(scalable, "estimate_variances", controlled_failure)
    report = scalable.fit_crossed_scalable(rows, specification=spec, bootstrap_draws=19, seed=47)
    assert calls == 20
    assert report["bootstrap"]["status"] == "insufficient-successful-refits"
    assert report["bootstrap"]["draws"][0]["status"] == "rejected"
    assert report["bootstrap"]["draws"][0]["reason"] == "deliberate variance refit failure"
    assert all(v["bootstrap_interval"] is None for v in report["coefficients"].values())


def test_original_zero_residual_and_family_nonidentification_still_reject(generate):
    rows = generate(20263227, setting="repeated")
    spec = CrossedSpecification(
        outcome_id=rows[0].outcome_id,
        assessment_kind="human",
        evaluator_artifact_interaction=True,
    )
    with pytest.raises(ValueError, match="residual"):
        scalable.fit_crossed_scalable(rows, specification=spec, bootstrap_draws=0)
    one_per_family = [
        row.model_copy(update={"assessment_kind": "automatic", "evaluator_group": row.evaluator_id})
        for row in generate(20261215)
    ]
    spec = CrossedSpecification(outcome_id=rows[0].outcome_id, assessment_kind="automatic")
    with pytest.raises(ValueError, match=r"absorbed|unidentified"):
        scalable.fit_crossed_scalable(one_per_family, specification=spec, bootstrap_draws=0)


def test_no_observation_square_allocations_are_needed(generate, monkeypatch):
    rows = generate(20261215)
    size = len(rows)
    for name in ("empty", "zeros", "ones", "eye"):
        original = getattr(np, name)

        def guard(shape, *args, _original=original, _name=name, **kwargs):
            if _name == "eye":
                assert shape != size, "observation-square identity allocation"
            elif isinstance(shape, tuple):
                assert shape != (size, size), "observation-square allocation"
            return _original(shape, *args, **kwargs)

        monkeypatch.setattr(np, name, guard)
    report = scalable.fit_crossed_scalable(
        rows,
        specification=CrossedSpecification(outcome_id=rows[0].outcome_id, assessment_kind="human"),
        bootstrap_draws=0,
    )
    assert report["observations"] == size


@pytest.mark.parametrize("draws,seed", [(True, 1), (18, 1), (2000, 1), (19, True), (19, -1)])
def test_bootstrap_resource_and_type_bounds_precede_fitting(generate, draws, seed):
    rows = generate(20261215)
    with pytest.raises(ValueError, match=r"bootstrap|seed"):
        scalable.fit_crossed_scalable(
            rows,
            specification=CrossedSpecification(
                outcome_id=rows[0].outcome_id, assessment_kind="human"
            ),
            bootstrap_draws=draws,
            seed=seed,
        )
