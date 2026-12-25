"""Deterministic controls for the advisory interval comparison."""

from __future__ import annotations

import runpy
from itertools import pairwise
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
MODULE = runpy.run_path(str(ROOT / "scripts/t09_interval_alternatives.py"))
intervals = MODULE["intervals"]
satterthwaite_df = MODULE["satterthwaite_df"]


def test_asymmetric_roots_and_reflected_percentiles():
    estimates = np.linspace(0.0, 4.0, 99)
    errors = np.full(99, 2.0)
    result = intervals(1.0, 0.5, list(zip(estimates, errors, strict=True)), 99)
    low, high = np.quantile(estimates, [0.025, 0.975])
    assert result["percentile"] == pytest.approx([low, high])
    assert result["basic"] == pytest.approx([2 - high, 2 - low])
    assert result["bootstrap-t"] == pytest.approx([1 - (high - 1) / 4, 1 - (low - 1) / 4])
    q = np.quantile(np.abs((estimates - 1) / 2), 0.95)
    assert result["absolute-bootstrap-t"] == pytest.approx([1 - q / 2, 1 + q / 2])
    assert result["normal"] == pytest.approx(
        [1 - NormalDist().inv_cdf(0.975) / 2, 1 + NormalDist().inv_cdf(0.975) / 2]
    )


def test_failed_refits_remain_in_requested_denominator():
    result = intervals(0.0, 1.0, [(0.1, 1.0)] * 18, 19)
    assert result["normal"] is not None
    for name in ("percentile", "basic", "bootstrap-t", "absolute-bootstrap-t", "bias-corrected"):
        assert result[name] is None
    result = intervals(0.0, 1.0, [(0.1, 1.0)] * 19, 19)
    assert result["bootstrap-t"] is not None
    assert result["bias-corrected"] is None


def test_bias_correction_and_unresolved_tail():
    draws = [(float(x), 1.0) for x in np.linspace(-2, 2, 399)]
    symmetric = intervals(0.0, 1.0, draws, 399)
    assert symmetric["bias-corrected"] == pytest.approx(symmetric["percentile"])
    assert intervals(-3.0, 1.0, draws, 399)["bias-corrected"] is None
    assert intervals(0.0, 1.0, [(1.0, 1.0)] * 399, 399)["bias-corrected"] is None


@pytest.mark.parametrize(
    "estimate,se,draws,requested",
    [
        (float("nan"), 1.0, [], 0),
        (0.0, 0.0, [], 0),
        (0.0, 1.0, [(1.0, 0.0)], 19),
        (0.0, 1.0, [(float("inf"), 1.0)], 19),
        (0.0, 1.0, [(1.0, 1.0)] * 20, 19),
        (0.0, 1.0, [], True),
    ],
)
def test_invalid_numerics_reject(estimate, se, draws, requested):
    with pytest.raises(ValueError):
        intervals(estimate, se, draws, requested)


def test_no_refits_and_optional_t_critical_values():
    result = intervals(2.0, 0.25, [], 0, residual_t=2.5, satterthwaite_t=3.0)
    assert result["residual-t"] == [1.375, 2.625]
    assert result["satterthwaite-expected-information"] == [1.25, 2.75]
    assert result["bootstrap-t"] is None
    with pytest.raises(ValueError):
        intervals(2.0, 0.25, [], 0, residual_t=float("inf"))


def test_satterthwaite_residual_only_reduces_to_exact_residual_df():
    x = np.column_stack((np.ones(12), np.arange(12)))
    df = satterthwaite_df(x, [np.eye(12)], np.array([2.0]))
    assert df == pytest.approx([10.0, 10.0])


def test_balanced_random_intercept_mean_has_group_df():
    groups = np.repeat(np.arange(6), 4)
    kernels = [np.eye(24), (groups[:, None] == groups).astype(float)]
    df = satterthwaite_df(np.ones((24, 1)), kernels, np.array([1.0, 2.0]))
    assert df == pytest.approx([5.0])


def test_satterthwaite_rejects_boundaries_aliasing_and_size():
    x = np.ones((12, 1))
    identity = np.eye(12)
    assert satterthwaite_df(x, [identity, np.ones((12, 12))], np.array([1.0, 0.0])) is None
    assert satterthwaite_df(x, [identity, identity], np.array([1.0, 1.0])) is None
    assert satterthwaite_df(np.ones((257, 1)), [], np.array([])) is None


def test_refit_shape_rejects_without_reinterpreting_samples():
    with pytest.raises(ValueError, match="exactly an estimate"):
        intervals(0.0, 1.0, [(0.1, 1.0, 0.2, 1.0)] * 19, 19)


def test_satterthwaite_rejects_rank_deficiency():
    assert satterthwaite_df(np.ones((12, 2)), [np.eye(12)], np.array([1.0])) is None


def test_seed_ranges_exclude_previous_and_each_other(monkeypatch):
    import json

    monkeypatch.syspath_prepend(str(ROOT / "scripts"))
    verifier = runpy.run_path(str(ROOT / "scripts/verify_t09_inference_alternatives.py"))
    plan = json.loads((ROOT / verifier["PLAN"]).read_text())
    ranges = verifier["seed_ranges"](plan)
    assert all(left[1] < right[0] for left, right in pairwise(ranges))
    plan["setting_seed_stride"] = 1000
    with pytest.raises(ValueError, match="overlapping"):
        verifier["seed_ranges"](plan)


def test_expected_information_against_contrast_space_and_finite_difference():
    scenario = np.repeat(np.arange(4), 6)
    evaluator = np.tile(np.repeat(np.arange(3), 2), 4)
    x = np.column_stack((np.ones(24), np.tile([0.0, 1.0], 12)))
    kernels = [
        np.eye(24),
        (scenario[:, None] == scenario).astype(float),
        (evaluator[:, None] == evaluator).astype(float),
    ]
    theta = np.array([1.0, 2.0, 0.5])
    q = np.linalg.qr(x, mode="complete")[0][:, 2:]

    def covariance(values):
        return sum((v * k for v, k in zip(values, kernels, strict=True)), np.zeros((24, 24)))

    def variance(values):
        return np.diag(np.linalg.inv(x.T @ np.linalg.solve(covariance(values), x)))

    restricted = q.T @ covariance(theta) @ q
    components = [np.linalg.solve(restricted, q.T @ k @ q) for k in kernels]
    information = np.array([[np.trace(a @ b) / 2 for b in components] for a in components])
    eps = 1e-5
    gradients = np.stack(
        [(variance(theta + eps * d) - variance(theta - eps * d)) / (2 * eps) for d in np.eye(3)]
    )
    expected = (
        2 * variance(theta) ** 2 / np.diag(gradients.T @ np.linalg.solve(information, gradients))
    )
    assert satterthwaite_df(x, kernels, theta) == pytest.approx(expected, rel=1e-7)
