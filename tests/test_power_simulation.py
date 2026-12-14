import json
from math import sqrt
from statistics import NormalDist

import pytest

from pelicanbench.io import content_hash
from pelicanbench.power_simulation import simulate_design_power


def _spec(**overrides):
    return {
        "replicate_options": [3, 5, 7],
        "seed": 712,
        "target_power": 0.8,
        "tasks_per_model": 64,
        "baseline_probability": 0.5,
        "effect_size": 0.15,
        "intraclass_correlation": 0.1,
        "failure_probability": 0.0,
        "simulations": 1_000,
        **overrides,
    }


def test_legacy_spec_cannot_manufacture_a_power_decision(root):
    actual = simulate_design_power(
        json.loads((root / "benchmark/design/power-simulation.json").read_text())
    )
    assert actual["status"] == "insufficient-design-assumptions"
    assert not actual["decision_eligible"]
    assert actual["recommended_replicates"] is None
    assert actual["scenarios"] == []
    assert "effect_size" in actual["missing_assumptions"]
    assert not actual["empirical_evidence"]
    assert actual["evidence_level"] == "E2"
    assert not actual["empirical_release_claim_permitted"]


def test_power_agrees_with_independent_large_sample_normal_reference():
    # Independent reference for two unclustered binary proportions: known population
    # variances and the normal tail under an alternative mean difference of 0.1.
    spec = _spec(
        replicate_options=[3],
        tasks_per_model=128,
        baseline_probability=0.4,
        effect_size=0.1,
        intraclass_correlation=0.0,
        simulations=8_000,
    )
    report = simulate_design_power(spec)
    assert report["evidence_level"] == "E2"
    assert not report["empirical_release_claim_permitted"]
    row = report["scenarios"][0]
    normal = NormalDist()
    standard_error = sqrt((0.4 * 0.6 + 0.5 * 0.5) / (128 * 3))
    critical = normal.inv_cdf(0.975)
    reference = (
        1
        - normal.cdf(critical - 0.1 / standard_error)
        + normal.cdf(-critical - 0.1 / standard_error)
    )
    assert abs(row["estimated_power"] - reference) < 0.025
    assert 0.035 < row["null"]["rejection_rate"] < 0.065
    assert row["power_interval"][0] < row["estimated_power"] < row["power_interval"][1]
    assert row["alternative"]["underidentified"] == 0
    assert report["spec_hash"] == content_hash(spec)


def test_null_alternative_and_positive_dependence_change_the_result():
    null = simulate_design_power(_spec(effect_size=0, simulations=3_000))
    assert all(0.025 < row["estimated_power"] < 0.08 for row in null["scenarios"])
    assert null["recommended_replicates"] is None
    independent = simulate_design_power(
        _spec(replicate_options=[7], intraclass_correlation=0, effect_size=0.2)
    )
    dependent = simulate_design_power(
        _spec(replicate_options=[7], intraclass_correlation=0.9, effect_size=0.2)
    )
    assert (
        independent["scenarios"][0]["estimated_power"]
        > dependent["scenarios"][0]["estimated_power"] + 0.2
    )


def test_replay_and_option_order_preserve_simulation_cells():
    spec = _spec()
    first = simulate_design_power(spec)
    assert first == simulate_design_power(spec)
    reordered = simulate_design_power({**spec, "replicate_options": [7, 3, 5]})
    assert first["scenarios"] == reordered["scenarios"]
    assert first["spec_hash"] != reordered["spec_hash"]
    changed_seed = simulate_design_power({**spec, "seed": 713})
    assert first["scenarios"] != changed_seed["scenarios"]


def test_failed_generations_stay_in_denominator_and_cannot_establish_power():
    report = simulate_design_power(_spec(replicate_options=[3], failure_probability=1.0))
    row = report["scenarios"][0]
    for hypothesis in ("null", "alternative"):
        result = row[hypothesis]
        assert result["retained_failures"] == result["planned_outcomes"] == 1_000 * 64 * 3 * 2
        assert result["underidentified"] == 1_000
        assert result["rejections"] == 0
    assert not report["decision_eligible"]
    assert report["recommended_replicates"] is None


@pytest.mark.parametrize(
    "change",
    [
        {"replicate_options": []},
        {"replicate_options": [3, 3]},
        {"replicate_options": [True]},
        {"replicate_options": [3.5]},
        {"baseline_probability": 0},
        {"baseline_probability": float("nan")},
        {"effect_size": float("inf")},
        {"effect_size": 0.8},
        {"intraclass_correlation": -0.1},
        {"failure_probability": "false"},
        {"alpha": 0},
        {"target_power": 1},
        {"seed": -1},
        {"simulations": 999},
        {"tasks_per_model": 19},
        {"tasks_per_model": 10_000, "simulations": 100_000},
    ],
)
def test_invalid_or_unbounded_designs_are_rejected(change):
    with pytest.raises(ValueError):
        simulate_design_power(_spec(**change))
