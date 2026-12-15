"""Analytical checks for the scorer's bounded trapezoidal occupancy response."""

from __future__ import annotations

import pytest

from pelicanbench.scoring import _range_score

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (-2.0, 0.0),
        (1.0, 0.0),
        (2.0, 0.0),
        (3.0, 0.25),
        (4.0, 0.5),
        (5.0, 0.75),
        (6.0, 1.0),
        (8.0, 1.0),
        (10.0, 1.0),
        (12.0, 0.75),
        (14.0, 0.5),
        (16.0, 0.25),
        (18.0, 0.0),
        (20.0, 0.0),
    ],
)
def test_range_score_piecewise_contract(value: float, expected: float) -> None:
    # A nonzero origin and unequal, non-unit ramps expose errors that the
    # convenient [0,1] case hides. Expected values are analytical quarter steps.
    actual = _range_score(value, low=2.0, ideal_low=6.0, ideal_high=10.0, high=18.0)
    assert actual == pytest.approx(expected)
    assert 0.0 <= actual <= 1.0


@pytest.mark.parametrize(("value", "expected"), [(4.0, 0.5), (8.0, 1.0), (14.0, 0.5)])
def test_range_score_preserves_response_under_translation_and_scale(
    value: float, expected: float
) -> None:
    for scale, shift in ((1.0, 37.0), (3.0, -5.0)):
        assert _range_score(
            value * scale + shift,
            low=2.0 * scale + shift,
            ideal_low=6.0 * scale + shift,
            ideal_high=10.0 * scale + shift,
            high=18.0 * scale + shift,
        ) == pytest.approx(expected)
