"""Agreement must be invariant to randomized A/B presentation and distinct by rater."""

import pytest

from pelicanbench.human_eval import PairwiseVote, inter_rater_agreement

pytestmark = pytest.mark.unit


def test_reversed_presentation_compares_the_same_artifact_winner():
    votes = [
        PairwiseVote("task", "a", "b", "a", "rater-1"),
        PairwiseVote("task", "b", "a", "a", "rater-2"),
    ]
    report = inter_rater_agreement(votes)
    assert report.items == 1
    assert report.pairwise_comparisons == 1
    assert report.observed_agreement == 1
    assert report.kappa == 1


def test_orientation_and_input_order_do_not_change_agreement():
    original = [
        PairwiseVote("task", "a", "b", "a", "rater-1"),
        PairwiseVote("task", "a", "b", "b", "rater-2"),
        PairwiseVote("task", "a", "b", "tie", "rater-3"),
        PairwiseVote("task", "a", "b", "tie", "rater-4"),
    ]
    reversed_order = [
        PairwiseVote(v.task_id, v.right_id, v.left_id, v.winner, v.rater_hash, v.criterion)
        for v in reversed(original)
    ]
    assert inter_rater_agreement(original) == inter_rater_agreement(reversed_order)
    assert inter_rater_agreement(original).observed_agreement == pytest.approx(1 / 6)


@pytest.mark.parametrize("winner", ["a", "b", "tie"])
@pytest.mark.parametrize("alternatives", [("a", "b"), ("b", "a")])
def test_duplicate_rater_cannot_be_counted_as_inter_rater_agreement(winner, alternatives):
    with pytest.raises(ValueError, match="same rater"):
        inter_rater_agreement(
            [
                PairwiseVote("task", "a", "b", "a", "rater-1"),
                PairwiseVote("task", *alternatives, winner, "rater-1"),
            ]
        )


def test_same_rater_can_assess_different_tasks_and_criteria():
    votes = [
        PairwiseVote(task, "a", "b", winner, rater, criterion)
        for task in ("t1", "t2")
        for criterion in ("anatomy", "mechanics")
        for rater, winner in (("r1", "a"), ("r2", "b"))
    ]
    report = inter_rater_agreement(votes)
    assert report.items == 4
    assert report.pairwise_comparisons == 4
    assert report.kappa == -1


def test_singleton_items_do_not_change_marginals_of_comparable_items():
    paired = [
        PairwiseVote("paired", "a", "b", "a", "r1"),
        PairwiseVote("paired", "a", "b", "b", "r2"),
    ]
    singleton = PairwiseVote("singleton", "c", "d", "c", "r1")
    report = inter_rater_agreement([*paired, singleton])
    assert report.observed_agreement == inter_rater_agreement(paired).observed_agreement
    assert report.expected_agreement == inter_rater_agreement(paired).expected_agreement
    assert report.kappa == -1
