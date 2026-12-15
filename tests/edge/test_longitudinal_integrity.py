from __future__ import annotations

import pytest

from pelicanbench.longitudinal import metric_trends, timeline_summary
from pelicanbench.models import HistoricalObservation

pytestmark = pytest.mark.edge


def observation(identifier, when, value):
    return HistoricalObservation(
        observation_id=identifier,
        source_id="fixture-original",
        observed_at=when,
        annotations={"element_count": value},
    )


def test_timezone_offsets_are_sorted_by_instant_and_date_only_values_remain_supported():
    early = observation("early", "2026-01-01T01:00:00+02:00", 2)
    late = observation("late", "2026-01-01T00:00:00Z", 8)
    trend = metric_trends([late, early])[0]
    assert (trend.first, trend.last, trend.slope_per_observation) == (2, 8, 6)
    day = observation("day", "2026-01-02", 10)
    summary = timeline_summary([day, late, early])
    assert summary["first_observation"] == "2025-12-31T23:00:00+00:00"
    assert summary["last_observation"] == "2026-01-02T00:00:00+00:00"


@pytest.mark.parametrize("value", [float("nan"), float("inf"), -float("inf"), 10**1_000])
def test_nonfinite_numeric_observations_fail_before_a_trend_is_published(value):
    with pytest.raises(ValueError, match="finite"):
        timeline_summary([observation("one", "2026-01-01", value)])


@pytest.mark.parametrize("when", ["not-a-date", "2026-01-01T12:00:00"])
def test_ambiguous_or_malformed_dates_are_not_silently_ordered(when):
    with pytest.raises(ValueError, match=r"date|timezone"):
        metric_trends([observation("one", when, 1)])


def test_repeated_artifact_identity_cannot_inflate_observation_count():
    item = observation("same", "2026-01-01", 1)
    with pytest.raises(ValueError, match="unique"):
        timeline_summary([item, item])


def test_finite_inputs_cannot_publish_an_overflowed_slope():
    with pytest.raises(ValueError, match="finite summary"):
        metric_trends(
            [
                observation("one", "2026-01-01", 1e308),
                observation("two", "2026-01-02", -1e308),
            ]
        )


def test_observation_limit_applies_to_streams_before_consuming_them_all():
    consumed = 0

    def observations():
        nonlocal consumed
        for index in range(100_000):
            consumed += 1
            yield observation(str(index), "2026-01-01", index)

    with pytest.raises(ValueError, match="10,000"):
        metric_trends(observations())
    assert consumed == 10_001
