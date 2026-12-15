from __future__ import annotations

import pytest

from pelicanbench.statistics import Observation, replicate_reliability

pytestmark = pytest.mark.edge


def observations(scores):
    return [
        Observation("synthetic", animal, "bicycle", value, replicate=replicate)
        for animal, values in scores.items()
        for replicate, value in enumerate(values, 1)
    ]


@pytest.mark.parametrize(
    "scores",
    [
        {"pelican": [0.5]},
        {"pelican": [0.4], "cat": [0.8]},
        {"pelican": [0.4, 0.6]},
        {"pelican": [0.4, 0.6], "cat": [0.8]},
        {"pelican": [0.5, 0.5], "cat": [0.5, 0.5]},
    ],
)
def test_unreplicated_or_zero_information_data_cannot_claim_perfect_reliability(scores):
    with pytest.raises(ValueError, match=r"replicat|variance|cells"):
        replicate_reliability(observations(scores))


def test_adequately_replicated_diagnostic_matches_hand_computation():
    result = replicate_reliability(observations({"pelican": [0.2, 0.4], "cat": [0.6, 0.8]}))
    # Cell means .3/.7 => between variance .04; both within variances are .01.
    assert result.between_cell_variance == pytest.approx(0.04)
    assert result.within_cell_variance == pytest.approx(0.01)
    assert result.reliability == pytest.approx(0.8)


def test_perfect_reliability_requires_actual_replicates_and_between_cell_information():
    result = replicate_reliability(observations({"pelican": [0.2, 0.2], "cat": [0.8, 0.8]}))
    assert result.reliability == 1.0
