"""T20 drift policy validation and independent numerical checks."""

from math import log

import pytest

from pelicanbench.drift import compare_distributions


@pytest.mark.parametrize(
    "options",
    [
        {"bins": 0},
        {"bins": -1},
        {"bins": True},
        {"bins": 1.0},
        {"warn_threshold": float("nan")},
        {"bridge_threshold": float("nan")},
        {"warn_threshold": float("inf")},
        {"bridge_threshold": float("inf")},
        {"warn_threshold": -0.1},
        {"bridge_threshold": -0.1},
        {"warn_threshold": 0.5, "bridge_threshold": 0.25},
        {"warn_threshold": False},
        {"bridge_threshold": True},
        {"warn_threshold": "0.1"},
        {"bridge_threshold": None},
    ],
)
def test_invalid_drift_policy_is_rejected(options):
    with pytest.raises(ValueError):
        compare_distributions([0.1] * 20, [0.9] * 20, **options)


def test_drift_matches_two_cell_reference_and_invariants():
    baseline = [0.0] * 18 + [1.0] * 2
    candidate = [0.0] * 15 + [1.0] * 5
    report = compare_distributions(baseline, candidate, bins=2)
    epsilon = 1e-6
    expected = -0.15 * log((0.75 + epsilon) / (0.9 + epsilon)) + 0.15 * log(
        (0.25 + epsilon) / (0.1 + epsilon)
    )
    assert report.population_stability_index == pytest.approx(expected)
    assert report.baseline_mean == 0.1
    assert report.candidate_mean == 0.25
    assert report.mean_shift == pytest.approx(0.15)
    assert report.maximum_bin_shift == pytest.approx(0.15)
    assert report.action == "investigate-and-recalibrate"
    assert report == compare_distributions(reversed(baseline), reversed(candidate), bins=2)
    assert report == compare_distributions(baseline * 2, candidate * 3, bins=2)
    reverse = compare_distributions(candidate, baseline, bins=2)
    assert reverse.population_stability_index == pytest.approx(expected)
    assert reverse.mean_shift == pytest.approx(-report.mean_shift)
    assert reverse.action == report.action


@pytest.mark.parametrize(
    ("warning_factor", "bridge_factor", "action"),
    [
        (2, 3, "none"),
        (1, 2, "investigate-and-recalibrate"),
        (0, 1, "new-major-release-and-bridge-study"),
        (1, 1, "new-major-release-and-bridge-study"),
        (0, 0, "new-major-release-and-bridge-study"),
    ],
)
def test_drift_threshold_boundaries_preserve_bridge_precedence(
    warning_factor, bridge_factor, action
):
    baseline = [0.0] * 18 + [1.0] * 2
    candidate = [0.0] * 15 + [1.0] * 5
    psi = compare_distributions(baseline, candidate, bins=2).population_stability_index
    report = compare_distributions(
        baseline,
        candidate,
        bins=2,
        warn_threshold=warning_factor * psi,
        bridge_threshold=bridge_factor * psi,
    )
    assert report.action == action


def test_native_integer_policy_values_remain_supported():
    report = compare_distributions([0.1], [0.9], bins=1, warn_threshold=1, bridge_threshold=2)
    assert report.population_stability_index == 0
    assert report.action == "none"
    report = compare_distributions([0.1], [0.9], warn_threshold=10**400, bridge_threshold=10**401)
    assert report.action == "none"
