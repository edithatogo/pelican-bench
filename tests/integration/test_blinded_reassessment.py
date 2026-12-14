from copy import deepcopy
from hashlib import sha256
from math import sqrt
from statistics import NormalDist

import numpy as np
import pytest

from pelicanbench.io import content_hash
from pelicanbench.reassessment import _pooled_estimates, blinded_reassessment, plan_replicate_wave


def _study(patterns=((0, 1, 0), (1, 0, 1)), *, tasks=64, models=6):
    identifiers = [
        "cluster:" + sha256(str(index).encode()).hexdigest() for index in range(tasks * models)
    ]
    rows = [
        {"cluster_id": identifier, "replicate": replicate, "outcome": outcome}
        for index, identifier in enumerate(identifiers)
        for replicate, outcome in enumerate(patterns[index % len(patterns)], 1)
    ]
    policy = {
        "replicates": 3,
        "core_models": models,
        "confidence": 0.95,
        "power": 0.8,
        "maximum_desired_mde": 0.15,
        "expected_cluster_ids": identifiers,
        "bootstrap_iterations": 1_000,
        "seed": 712,
        "blinded_reassessment": {
            "enabled": True,
            "task_set_change": False,
            "permitted_options": [3, 5, 7],
        },
    }
    return rows, policy


def test_anova_icc_matches_hand_calculated_balanced_example():
    # Four clusters with successes 0,1,2,3: MS_between=5/9, MS_within=1/6.
    # ICC=(5/9-1/6)/(5/9+2/6)=7/16; the pooled Bernoulli variance is 1/4.
    icc, variance = _pooled_estimates(np.asarray([0.0, 1.0, 2.0, 3.0]), 3)
    assert float(icc) == pytest.approx(7 / 16)
    assert float(variance) == pytest.approx(0.25)


@pytest.mark.parametrize(("maximum_mde", "expected"), [(0.15, 3), (0.12, 5), (0.10, 7)])
def test_selects_smallest_option_using_observed_variance(maximum_mde, expected):
    rows, policy = _study()
    policy["maximum_desired_mde"] = maximum_mde
    report = blinded_reassessment(rows, tasks_per_model=64, policy=policy)
    assert report["evidence_level"] == "E2"
    assert not report["empirical_release_claim_permitted"]
    assert report["intraclass_correlation"] == 0
    assert report["pooled_binary_variance"] == pytest.approx(0.25)
    assert report["recommended_replicates"] == expected
    assert report["target_met"]
    normal = NormalDist()
    for option in report["options"]:
        reference = (normal.inv_cdf(0.975) + normal.inv_cdf(0.8)) * sqrt(
            0.5 / (64 * option["replicates"])
        )
        assert option["worst_case_mde"] == pytest.approx(reference)
    assert report["wave"]["cell_count"] == 6 * 64 * (expected - 3)
    assert report["wave"]["new_replicate_indices"] == list(range(4, expected + 1))
    assert report["initial_wave_analysis_required"]
    assert report["wave"]["preserve_initial_wave"]
    assert report["wave_commitment"] == content_hash(report["wave"])


def test_perfect_dependence_keeps_maximum_and_reports_unmet_target():
    rows, policy = _study(patterns=((0, 0, 0), (1, 1, 1)))
    report = blinded_reassessment(rows, tasks_per_model=64, policy=policy)
    assert report["intraclass_correlation"] == 1
    assert report["recommended_replicates"] == 7
    assert not report["target_met"]
    assert all(option["effective_n_per_model"] == 64 for option in report["options"])


def test_order_invariance_and_binding_of_observations_and_policy():
    rows, policy = _study()
    report = blinded_reassessment(rows, tasks_per_model=64, policy=policy)
    assert report == blinded_reassessment(reversed(rows), tasks_per_model=64, policy=policy)
    changed = deepcopy(rows)
    changed[0]["outcome"] = 1 - changed[0]["outcome"]
    updated = blinded_reassessment(changed, tasks_per_model=64, policy=policy)
    assert updated["input_hash"] != report["input_hash"]
    assert updated["wave_commitment"] != report["wave_commitment"]
    policy["maximum_desired_mde"] = 0.12
    revised = blinded_reassessment(rows, tasks_per_model=64, policy=policy)
    assert revised["policy_hash"] != report["policy_hash"]
    assert revised["input_hash"] == report["input_hash"]


@pytest.mark.parametrize(
    "fault",
    [
        "empty",
        "missing",
        "duplicate",
        "unblinded",
        "comparative",
        "unknown_cluster",
        "invalid_outcome",
        "invalid_replicate",
        "all_zero",
    ],
)
def test_unblinded_incomplete_or_unidentified_inputs_are_rejected(fault):
    rows, policy = _study()
    if fault == "empty":
        rows = []
    elif fault == "missing":
        rows.pop()
    elif fault == "duplicate":
        rows.append(dict(rows[0]))
    elif fault == "unblinded":
        rows[0]["model_alias"] = "SYS-A"
    elif fault == "comparative":
        rows[0]["rank"] = 1
    elif fault == "unknown_cluster":
        rows[0]["cluster_id"] = "model/task-name"
    elif fault == "invalid_outcome":
        rows[0]["outcome"] = "false"
    elif fault == "invalid_replicate":
        rows[0]["replicate"] = True
    else:
        for row in rows:
            row["outcome"] = 0
    with pytest.raises(ValueError):
        blinded_reassessment(rows, tasks_per_model=64, policy=policy)


@pytest.mark.parametrize(
    "change",
    [
        {"core_models": 0},
        {"core_models": True},
        {"confidence": float("nan")},
        {"power": 1},
        {"maximum_desired_mde": -0.2},
        {"seed": -1},
        {"bootstrap_iterations": 999},
        {"expected_cluster_ids": []},
        {"replicate_options": [3, 6, 7]},
        {"replicate_options": [3.0, 5, 7]},
        {"current_replicates": 5},
        {"target_replicates": 5},
        {
            "blinded_reassessment": {
                "enabled": "true",
                "task_set_change": False,
                "permitted_options": [3, 5, 7],
            }
        },
        {
            "blinded_reassessment": {
                "enabled": True,
                "task_set_change": False,
                "permitted_options": [3, 3],
            }
        },
    ],
)
def test_invalid_policies_are_rejected(change):
    rows, policy = _study()
    with pytest.raises(ValueError):
        blinded_reassessment(rows, tasks_per_model=64, policy={**policy, **change})


def test_legacy_summary_cannot_select_a_wave():
    with pytest.raises(ValueError):
        blinded_reassessment(
            [{"model_alias": "SYS-A", "pooled_variance": 0.12}],
            tasks_per_model=64,
            policy={"current_replicates": 3, "target_replicates": 5},
        )


def test_wave_counts_are_additive():
    assert (
        plan_replicate_wave(models=7, tasks=64, current_replicates=3, target_replicates=5)[
            "cell_count"
        ]
        == 896
    )


@pytest.mark.parametrize(
    "field,value",
    [
        ("models", 0),
        ("tasks", -1),
        ("tasks", 1.5),
        ("models", True),
        ("current_replicates", 0),
        ("target_replicates", 3),
    ],
)
def test_wave_plan_rejects_invalid_denominators(field, value):
    values = {"models": 7, "tasks": 64, "current_replicates": 3, "target_replicates": 5}
    with pytest.raises(ValueError):
        plan_replicate_wave(**(values | {field: value}))
