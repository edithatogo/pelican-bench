from __future__ import annotations

import pytest

from pelicanbench.models import TrajectoryEvent
from pelicanbench.trajectory import evaluate_trajectory, trajectory_utility

pytestmark = pytest.mark.edge


def event(index, score=0.5):
    return TrajectoryEvent(
        index=index, timestamp=f"t{index}", action={}, state_hash=f"state:{index}", score=score
    )


@pytest.mark.parametrize("indices", [[1, 0], [0, 0], [0, 2, 1]])
def test_reordered_or_duplicate_steps_cannot_change_the_reported_learning_curve(indices):
    with pytest.raises(ValueError, match="strictly increasing"):
        evaluate_trajectory(event(index) for index in indices)


def test_step_limit_is_applied_before_a_stream_is_fully_consumed():
    consumed = 0

    def events():
        nonlocal consumed
        for index in range(100_000):
            consumed += 1
            yield event(index)

    with pytest.raises(ValueError, match="10,000"):
        evaluate_trajectory(events())
    assert consumed == 10_001


@pytest.mark.parametrize("name", ["cost", "alpha_improvement", "beta_cost", "gamma_regression"])
@pytest.mark.parametrize(
    "value", [float("nan"), float("inf"), -1.0, True, "1", pytest.param(10**1000, id="overflow")]
)
def test_utility_requires_finite_nonnegative_numeric_parameters(name, value):
    with pytest.raises(ValueError, match="finite nonnegative"):
        trajectory_utility(evaluate_trajectory([event(0)]), **{name: value})


def test_utility_rejects_overflow_without_publishing_nonfinite_output():
    events = [event(0, 1.0), event(1, 0.0), event(2, 1.0), event(3, 0.0)]
    with pytest.raises(ValueError, match="finite utility"):
        trajectory_utility(evaluate_trajectory(events), gamma_regression=1e308)


def test_valid_monotonic_partial_trace_preserves_existing_mean_score_proxy():
    result = evaluate_trajectory([event(0, 0.2), event(2, None), event(4, 0.8)])
    assert result.area_under_curve == pytest.approx(0.5)
    assert result.improvement == pytest.approx(0.6)
    assert result.scored_steps == 2
    assert result.steps == 3
