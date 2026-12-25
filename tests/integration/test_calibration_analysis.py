"""Offline synthetic qualification of the T07 analysis join, never human evidence."""

from __future__ import annotations

import runpy
from copy import deepcopy
from dataclasses import asdict

import pytest

from pelicanbench.calibration_analysis import _pairwise, analyse_calibration_bundle
from pelicanbench.human_study_exchange import prepare_human_calibration_study
from pelicanbench.io import content_hash, read_json
from pelicanbench.semantic import questions_for_task

pytestmark = pytest.mark.integration


@pytest.fixture
def study(root, tmp_path):
    # Reuse the received synthetic exchange fixture and stage receipts unchanged.
    helpers = runpy.run_path(str(root / "tests/integration/test_human_study_exchange.py"))
    inputs = helpers["inputs"].__wrapped__(tmp_path)
    prepared = prepare_human_calibration_study(**inputs)
    bundle = inputs["output_directory"]
    return {
        "returns": helpers["_returns"](bundle),
        "bundle_directory": bundle,
        "expected_manifest_hash": prepared["manifest_hash"],
        "panel": {
            "judges": [
                {"judge_id": "fixture/judge", "family": "fixture", "roles": ["prompt-aware-atomic"]}
            ]
        },
        "canary_manifest": {"canaries": [], "prespecified_ordering_checks": []},
        "bootstrap_samples": 100,
        "crossed_bootstrap_draws": 19,
        "seed": 17,
    }


def test_existing_synthetic_exchange_analysis_preserves_missingness_and_nonpromotion(study):
    report = analyse_calibration_bundle(**study)
    assert report == analyse_calibration_bundle(**study)
    assert report["return_validation"]["complete"]
    assert report["missing_assignments"] == 0
    assert report["repeat_records"] == 5
    assert report["evidence_level"] == "E2"
    assert not report["empirical_release_claim_permitted"]
    assert not report["confirmatory_eligible"]
    assert not report["production_eligible"]
    assert report["crossed_effects"]["status"] == "unavailable"
    assert report["atomic_calibration"]["status"].startswith("unavailable")
    assert all(panel["recognition_brier_score"] is None for panel in report["human"])
    public = next(panel for panel in report["human"] if panel["panel"] == "public")
    assert public["criterion_ratings"]["animal_rating_1_to_5"]["estimate"] == 4
    assert all(item["comparison_graph_connected"] for item in report["pairwise"])
    assert "model-secret" not in str(report)
    assert "bird" not in str(report["human"])
    assert all(row["rater_hash"] not in str(report) for row in study["returns"])


def test_invalid_or_partial_returns_are_not_silently_filled(study):
    partial = {**study, "returns": study["returns"][:1]}
    report = analyse_calibration_bundle(**partial)
    assert not report["return_validation"]["complete"]
    assert report["missing_assignments"] > 0
    assert report["pairwise"] == []
    changed = deepcopy(study["returns"])
    changed[0]["response"]["recognition_confidence"] = 1
    with pytest.raises(ValueError, match="receipt"):
        analyse_calibration_bundle(**{**study, "returns": changed})


def test_pairwise_orientation_and_disconnected_design():
    candidates = {name: {"model_id": name} for name in "abcd"}
    row = {
        "stage": "pairwise-preference",
        "panel": "public",
        "rater_hash": "opaque",
        "response": {"pairwise_winner": "A"},
    }
    assignment = {
        "repeat_of": None,
        "source_artifact_ids": ["a", "b"],
        "source_task_id": "task",
        "criterion": "quality",
    }
    result = _pairwise([(row, assignment)], candidates, 100, 17)
    swapped = _pairwise(
        [
            (
                {**row, "response": {"pairwise_winner": "B"}},
                {**assignment, "source_artifact_ids": ["b", "a"]},
            )
        ],
        candidates,
        100,
        17,
    )
    assert result == swapped
    disconnected = _pairwise(
        [
            (row, assignment),
            (row, {**assignment, "source_artifact_ids": ["c", "d"], "source_task_id": "other"}),
        ],
        candidates,
        100,
        17,
    )
    assert disconnected[0]["bradley_terry"] is None
    assert disconnected[0]["ranking_status"] == "unavailable-disconnected-graph"


def _atomic_inputs(study, heritage):
    task = heritage.model_copy(
        update={
            "task_id": "task-bird",
            "scenario_id": "task-bird",
            "prompt": "Depict the private pelican scene.",
        }
    )
    question_hash = content_hash([asdict(question) for question in questions_for_task(task)])
    plan = read_json(study["bundle_directory"] / "restricted/study-plan.json")
    artifacts = [
        item for item in plan["artifact_manifest"]["artifacts"] if item["task_id"] == "task-bird"
    ]
    labels = [
        {
            "task_id": item["task_id"],
            "artifact_id": item["artifact_id"],
            "question_id": "animal-present",
            "render_hash": item["sha256"],
            "question_set_hash": question_hash,
            "outcome": index,
            "adjudication_id": f"fixture-label-{index}",
        }
        for index, item in enumerate(artifacts)
    ]
    scores = [
        {
            "task_id": label["task_id"],
            "artifact_id": label["artifact_id"],
            "dimension": label["question_id"],
            "render_hash": label["render_hash"],
            "question_set_hash": question_hash,
            "judge_id": "fixture/judge",
            "judge_revision": "fixture-v1",
            "role": "prompt-aware-atomic",
            "score": 0.1 + 0.8 * label["outcome"],
        }
        for label in labels
    ]
    return {
        **study,
        "judge_observations": scores,
        "atomic_outcomes": labels,
        "atomic_tasks": [task.model_dump(mode="json")],
    }


def test_atomic_binary_labels_are_explicit_question_and_render_bound(study, heritage):
    inputs = _atomic_inputs(study, heritage)
    report = analyse_calibration_bundle(**inputs)
    atomic = report["atomic_calibration"]
    assert atomic["status"] == "available"
    assert atomic["adjudicated_outcomes"] == 2
    assert atomic["judges"][0]["brier"]["estimate"] == pytest.approx(0.01)
    assert atomic["judges"][0]["brier"]["interval"] is None  # Only one task.
    assert atomic["judges"][0]["expected_calibration_error"] == pytest.approx(0.1)
    reordered = {
        **inputs,
        "judge_observations": list(reversed(inputs["judge_observations"])),
        "atomic_outcomes": list(reversed(inputs["atomic_outcomes"])),
    }
    assert report == analyse_calibration_bundle(**reordered)
    assert not report["empirical_release_claim_permitted"]

    assert "model-secret" not in str(report)
    assert "task-bird" not in str(report)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("outcome", True),
        ("outcome", 4),
        ("question_id", "unknown"),
        ("render_hash", "sha256:" + "0" * 64),
        ("question_set_hash", "sha256:" + "0" * 64),
    ],
)
def test_atomic_invalid_labels_cannot_enter_calibration(study, heritage, field, value):
    inputs = _atomic_inputs(study, heritage)
    inputs["atomic_outcomes"][0][field] = value
    with pytest.raises(ValueError, match=r"atomic|task|render|question"):
        analyse_calibration_bundle(**inputs)


def test_duplicate_and_unlabelled_atomic_rows_remain_explicit(study, heritage):
    inputs = _atomic_inputs(study, heritage)
    with pytest.raises(ValueError, match="duplicate"):
        analyse_calibration_bundle(**{**inputs, "atomic_outcomes": inputs["atomic_outcomes"] * 2})
    report = analyse_calibration_bundle(**{**inputs, "atomic_outcomes": []})
    assert report["atomic_calibration"]["unmatched_predictions"] == 2
    assert report["atomic_calibration"]["judges"] == []
    inputs["judge_observations"][0]["render_hash"] = "sha256:" + "0" * 64
    with pytest.raises(ValueError, match="task/render"):
        analyse_calibration_bundle(**inputs)


def test_analysis_resources_are_bounded_before_study_work(study):
    with pytest.raises(ValueError, match="work limit"):
        analyse_calibration_bundle(
            **{**study, "returns": study["returns"] * 100, "bootstrap_samples": 20_000}
        )
    with pytest.raises(ValueError, match="seed"):
        analyse_calibration_bundle(**{**study, "seed": True})


def test_atomic_catalogue_and_numeric_score_bindings_fail_closed(study, heritage):
    inputs = _atomic_inputs(study, heritage)
    inputs["atomic_tasks"][0]["prompt"] = "An unrelated task."
    with pytest.raises(ValueError, match="prompt/scenario"):
        analyse_calibration_bundle(**inputs)


def test_verified_context_join_retains_repeats_outcomes_and_design_refusals(study, heritage):
    inputs = _atomic_inputs(study, heritage)
    plan = read_json(study["bundle_directory"] / "restricted/study-plan.json")
    contexts = []
    for selection in plan["design"]["selections"]:
        candidate = selection["candidate"]
        contexts.append(
            {
                **{
                    key: candidate[key]
                    for key in ("artifact_id", "task_id", "model_id", "scenario_id")
                },
                "animal": "pelican" if candidate["task_id"] == "task-bird" else "cat",
                "mobile_object": "bicycle",
                "interface_class": "steered",
                "prompt_formulation": "fixture",
                "replicate": 1,
                "task_panel": "fixture-calibration",
                "condition_id": "fixture-condition",
                "wave_id": "fixture-wave",
            }
        )
    report = analyse_calibration_bundle(**inputs, artifact_contexts=contexts)
    effects = report["crossed_effects"]
    expected_human = sum(row["stage"] == "prompt-aware-criteria" for row in study["returns"]) * 3
    assert effects["observations"] == expected_human + len(inputs["judge_observations"])
    assert {item["stratum"]["assessment_kind"] for item in effects["strata"]} == {
        "human",
        "automatic",
    }
    assert len(effects["strata"]) == 4
    assert all(
        item["evaluator_artifact_interaction"]
        for item in effects["strata"]
        if item["stratum"]["assessment_kind"] == "human"
    )
    assert effects["status"] == "unavailable"  # The small fixture cannot identify the full model.
    assert all(item["reason"] for item in effects["strata"])
    assert "model-secret" not in str(report)
    assert not effects["uncertainty_coverage_qualified"]
    partial = analyse_calibration_bundle(**inputs, artifact_contexts=contexts[:-1])
    assert partial["crossed_effects"]["missing_artifacts"] == 1
    contexts[0]["model_id"] = "wrong-model"
    with pytest.raises(ValueError, match="conflicts with the prepared design"):
        analyse_calibration_bundle(**inputs, artifact_contexts=contexts)
    inputs = _atomic_inputs(study, heritage)
    inputs["judge_observations"][0]["score"] = "0.5"
    with pytest.raises(ValueError, match="numeric JSON"):
        analyse_calibration_bundle(**inputs)
