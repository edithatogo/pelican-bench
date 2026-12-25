"""The T07 adapter delegates estimation without changing the candidate evidence gates."""

from __future__ import annotations

import runpy

import pytest

from pelicanbench.calibration_effects import analyse_calibration_effects
from pelicanbench.crossed_candidate import CrossedObservation, CrossedSpecification
from pelicanbench.crossed_scalable import fit_crossed_scalable

pytestmark = pytest.mark.integration


@pytest.fixture
def observations(root):
    generate = runpy.run_path(str(root / "scripts/verify_crossed_candidate.py"))["synthetic_rows"]
    return [row.model_dump(mode="json") for row in generate(20261215)]


def test_supported_candidate_reuses_estimator_and_retains_uncertainty_limits(observations):
    actual = analyse_calibration_effects(observations, bootstrap_draws=19, seed=17)
    expected = fit_crossed_scalable(
        [CrossedObservation.model_validate(row) for row in observations],
        specification=CrossedSpecification(
            outcome_id=observations[0]["outcome_id"], assessment_kind="human"
        ),
        bootstrap_draws=19,
        seed=17,
    )
    assert actual["strata"][0]["fit"] == expected
    assert actual["status"] == "candidate-estimates"
    assert actual["evidence_level"] == "E2"
    assert not actual["confirmatory_eligible"]
    assert not actual["empirical_release_claim_permitted"]
    assert not actual["production_eligible"]
    assert not expected["uncertainty_coverage_qualified"]
    assert expected["bootstrap"]["requested"] == 19
    assert actual == analyse_calibration_effects(
        reversed(observations), bootstrap_draws=19, seed=17
    )


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("assessment_kind", "automatic"),
        ("outcome_id", "another-outcome"),
        ("task_panel", "another-panel"),
        ("condition_id", "another-condition"),
        ("wave_id", "another-wave"),
    ],
)
def test_strata_are_separate_even_when_that_leaves_each_unestimable(observations, field, value):
    first = observations[:1]
    second = [{**first[0], "observation_id": "another-observation", field: value}]
    report = analyse_calibration_effects([*first, *second], bootstrap_draws=0)
    assert report["status"] == "unavailable"
    assert len(report["strata"]) == 2
    assert all(item["observations"] == 1 for item in report["strata"])
    assert all(item["status"] == "unavailable" for item in report["strata"])


def test_one_judge_per_family_is_not_made_estimable(observations):
    rows = [
        {**row, "assessment_kind": "automatic", "evaluator_group": row["evaluator_id"]}
        for row in observations
    ]
    report = analyse_calibration_effects(rows, bootstrap_draws=0)
    assert report["status"] == "unavailable"
    assert "absorbed" in report["strata"][0]["reason"]
    assert "fit" not in report["strata"][0]


def test_actual_repeats_reuse_the_existing_evaluator_artifact_component(root):
    generate = runpy.run_path(str(root / "scripts/verify_crossed_candidate.py"))["synthetic_rows"]
    rows = [row.model_dump(mode="json") for row in generate(20261215, setting="repeated")]
    result = analyse_calibration_effects(rows, bootstrap_draws=0)["strata"][0]
    assert result["evaluator_artifact_interaction"]
    assert result["status"] == "candidate-estimates"
    assert "evaluator_artifact" in result["fit"]["variance_components"]
    assert result["fit"]["bootstrap"]["status"] == "not-requested"


def test_fit_failure_and_partial_estimability_are_retained(observations):
    zero = [{**row, "outcome": 0.0} for row in observations]
    refused = analyse_calibration_effects(zero, bootstrap_draws=0)
    assert refused["status"] == "unavailable"
    assert "residual" in refused["strata"][0]["reason"]
    incomplete = {
        **observations[0],
        "observation_id": "second-wave-only-row",
        "wave_id": "second-wave",
    }
    mixed = analyse_calibration_effects([*observations, incomplete], bootstrap_draws=0)
    assert mixed["status"] == "partially-estimable"
    assert mixed["fitted_strata"] == 1
    assert len(mixed["strata"]) == 2


def test_invalid_identity_and_duplicate_rows_raise_before_estimation(observations):
    with pytest.raises(ValueError, match="duplicate observation_id"):
        analyse_calibration_effects([observations[0], observations[0]], bootstrap_draws=0)
    altered = {**observations[0], "observation_id": "new-observation"}
    with pytest.raises(ValueError, match="duplicate artifact/evaluator"):
        analyse_calibration_effects([observations[0], altered], bootstrap_draws=0)
    altered = {**observations[1], "animal": "inconsistent-animal"}
    with pytest.raises(ValueError, match="inconsistent scenario"):
        analyse_calibration_effects([observations[0], altered], bootstrap_draws=0)
    with pytest.raises(ValueError):
        analyse_calibration_effects([{**observations[0], "outcome": True}], bootstrap_draws=0)
    with pytest.raises(ValueError, match="Extra inputs"):
        analyse_calibration_effects(
            [{**observations[0], "email": "not-an-accepted-field"}], bootstrap_draws=0
        )
    with pytest.raises(ValueError, match="object"):
        analyse_calibration_effects([None], bootstrap_draws=0)


@pytest.mark.parametrize(
    "options",
    [
        {"bootstrap_draws": True},
        {"bootstrap_draws": 18},
        {"bootstrap_draws": 2000},
        {"seed": True},
        {"seed": -1},
        {"seed": 2**32},
    ],
)
def test_invalid_computation_settings_do_not_disappear_as_unavailable(options):
    with pytest.raises(ValueError):
        analyse_calibration_effects([], **options)


def test_empty_input_and_resource_limits_are_explicit(observations):
    empty = analyse_calibration_effects([], bootstrap_draws=0)
    assert empty["status"] == "unavailable"
    assert empty["observations"] == 0
    assert empty["strata"] == []
    with pytest.raises(ValueError, match="observation bound"):
        analyse_calibration_effects([observations[0]] * 8193, bootstrap_draws=0)
    with pytest.raises(ValueError, match="bootstrap work"):
        analyse_calibration_effects([observations[0]] * 2001, bootstrap_draws=1999)
    many_strata = [
        {**observations[0], "observation_id": f"row-{index}", "wave_id": f"wave-{index}"}
        for index in range(65)
    ]
    with pytest.raises(ValueError, match="stratum bound"):
        analyse_calibration_effects(many_strata, bootstrap_draws=0)
