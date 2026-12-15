"""Metrics for agentic drawing trajectories and governed skill acquisition."""

from __future__ import annotations

import math
from collections.abc import Iterable
from dataclasses import dataclass
from itertools import islice, pairwise
from statistics import mean
from typing import cast

from .models import TrajectoryEvent

MAX_TRAJECTORY_EVENTS = 10_000


@dataclass(frozen=True, slots=True)
class TrajectoryMetrics:
    steps: int
    scored_steps: int
    initial_score: float | None
    final_score: float | None
    best_score: float | None
    improvement: float | None
    area_under_curve: float | None
    regressions: int
    recoveries: int
    repeated_state_fraction: float
    error_rate: float


def evaluate_trajectory(events: Iterable[TrajectoryEvent]) -> TrajectoryMetrics:
    """Summarise an ordered trace; the legacy AUC field is a mean of scored steps."""
    values = list(islice(events, MAX_TRAJECTORY_EVENTS + 1))
    if len(values) > MAX_TRAJECTORY_EVENTS:
        raise ValueError("trajectory exceeds 10,000 events")
    if any(left.index >= right.index for left, right in pairwise(values)):
        raise ValueError("trajectory event indices must be unique and strictly increasing")
    scores = [event.score for event in values if event.score is not None]
    regressions = 0
    recoveries = 0
    previous: float | None = None
    best = float("-inf")
    was_below_best = False
    for score in scores:
        assert score is not None  # nosec B101
        if previous is not None and score < previous:
            regressions += 1
        if score < best:
            was_below_best = True
        elif was_below_best and score >= best:
            recoveries += 1
            was_below_best = False
        best = max(best, score)
        previous = score
    state_hashes = [event.state_hash for event in values]
    repeated = len(state_hashes) - len(set(state_hashes))
    initial = scores[0] if scores else None
    final = scores[-1] if scores else None
    return TrajectoryMetrics(
        steps=len(values),
        scored_steps=len(scores),
        initial_score=initial,
        final_score=final,
        best_score=max(scores) if scores else None,
        improvement=(final - initial) if final is not None and initial is not None else None,
        area_under_curve=mean(scores) if scores else None,
        regressions=regressions,
        recoveries=recoveries,
        repeated_state_fraction=repeated / max(1, len(state_hashes)),
        error_rate=sum(event.error is not None for event in values) / max(1, len(values)),
    )


def trajectory_utility(
    metrics: TrajectoryMetrics,
    *,
    cost: float = 0.0,
    alpha_improvement: float = 0.5,
    beta_cost: float = 0.01,
    gamma_regression: float = 0.02,
) -> float:
    for value in cast(tuple[object, ...], (cost, alpha_improvement, beta_cost, gamma_regression)):
        try:
            valid = (
                not isinstance(value, bool)
                and isinstance(value, (int, float))
                and math.isfinite(value)
                and value >= 0
            )
        except OverflowError:
            valid = False
        if not valid:
            raise ValueError("trajectory utility parameters must be finite nonnegative numbers")
    auc = metrics.area_under_curve or 0.0
    improvement = metrics.improvement or 0.0
    utility = (
        auc
        + alpha_improvement * improvement
        - beta_cost * cost
        - gamma_regression * metrics.regressions
    )
    if not math.isfinite(utility):
        raise ValueError("trajectory parameters do not produce a finite utility")
    return utility
