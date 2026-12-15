"""Longitudinal summaries of historical model outputs and commentary."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from itertools import islice
from math import isfinite
from statistics import mean
from typing import Any

from .models import HistoricalObservation

# ponytail: descriptive offline analysis has finite observation and annotation budgets.
MAX_OBSERVATIONS = 10_000
MAX_ANNOTATION_VALUES = 1_000_000


@dataclass(frozen=True, slots=True)
class Trend:
    metric: str
    count: int
    first: float
    last: float
    slope_per_observation: float
    mean: float


def _numeric_annotations(observation: HistoricalObservation) -> dict[str, float]:
    result: dict[str, float] = {}
    for key, value in observation.annotations.items():
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            continue
        try:
            number = float(value)
        except OverflowError as exc:
            raise ValueError("numeric annotations must be finite") from exc
        if not isfinite(number):
            raise ValueError("numeric annotations must be finite")
        result[key] = number
    return result


def _observation_time(value: str | None) -> datetime | None:
    if value is None:
        return None
    try:
        instant = datetime.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("observation date must be ISO formatted") from exc
    if instant.tzinfo is None:
        if len(value) != 10:
            raise ValueError("observation timestamps require an explicit timezone")
        instant = instant.replace(tzinfo=UTC)
    return instant.astimezone(UTC)


def _ordered_observations(
    observations: Iterable[HistoricalObservation],
) -> list[HistoricalObservation]:
    values = list(islice(observations, MAX_OBSERVATIONS + 1))
    if len(values) > MAX_OBSERVATIONS:
        raise ValueError("longitudinal analysis supports at most 10,000 observations per batch")
    if len({item.observation_id for item in values}) != len(values):
        raise ValueError("observation identifiers must be unique within a timeline")
    if sum(len(item.annotations) for item in values) > MAX_ANNOTATION_VALUES:
        raise ValueError("longitudinal annotations exceed the bounded analysis budget")
    # Preserve stable input order for equal/unknown dates and the established
    # per-observation slope; timezone spelling must not reverse actual chronology.
    values.sort(
        key=lambda item: _observation_time(item.observed_at) or datetime.min.replace(tzinfo=UTC)
    )
    return values


def metric_trends(observations: Iterable[HistoricalObservation]) -> list[Trend]:
    values = _ordered_observations(observations)
    metrics: dict[str, list[float]] = defaultdict(list)
    for observation in values:
        for key, value in _numeric_annotations(observation).items():
            metrics[key].append(value)
    output: list[Trend] = []
    for metric, series in sorted(metrics.items()):
        series_mean = mean(series)
        if len(series) < 2:
            slope = 0.0
        else:
            x_mean = (len(series) - 1) / 2
            denominator = sum((index - x_mean) ** 2 for index in range(len(series)))
            slope = (
                sum((index - x_mean) * (value - series_mean) for index, value in enumerate(series))
                / denominator
                if denominator
                else 0.0
            )
        if not isfinite(slope) or not isfinite(series_mean):
            raise ValueError("numeric annotations must produce finite summary statistics")
        output.append(Trend(metric, len(series), series[0], series[-1], slope, series_mean))
    return output


def timeline_summary(observations: Iterable[HistoricalObservation]) -> dict[str, Any]:
    values = _ordered_observations(observations)
    models = Counter(item.model_id or "unknown" for item in values)
    rights = Counter(item.rights_status for item in values)
    dated = [
        instant for item in values if (instant := _observation_time(item.observed_at)) is not None
    ]
    return {
        "observations": len(values),
        "models": dict(sorted(models.items())),
        "rights_statuses": dict(sorted(rights.items())),
        "first_observation": min(dated).isoformat() if dated else None,
        "last_observation": max(dated).isoformat() if dated else None,
        "undated_observations": len(values) - len(dated),
        "trend_unit": "per available observation; not elapsed calendar time or causal model improvement",
        "metrics": [asdict(trend) for trend in metric_trends(values)],
    }
