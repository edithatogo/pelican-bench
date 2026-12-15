"""Reference UI state must not substitute a hidden widget for a stage lock."""

import pytest

from pelicanbench.human_reference import PRACTICE_PROMPT, PracticeCalibration

pytestmark = pytest.mark.unit


def response(stage):
    return {
        "blind-recognition": {
            "animal_open_text": "bird",
            "mobile_object_open_text": "bicycle",
            "relation_open_text": "riding",
            "recognition_confidence": 70,
        },
        "prompt-aware-criteria": {
            "animal_defects": "No definite defect observed",
            "object_defects": "Unclear frame geometry",
            "interaction_defects": "Unclear contact",
            "animal_rating_1_to_5": 3,
            "object_rating_1_to_5": 2,
            "interaction_rating_1_to_5": 2,
            "criterion_confidence": 60,
        },
        "pairwise-preference": {"pairwise_winner": "tie"},
    }[stage]


def test_reference_disclosure_waits_for_valid_immutable_response():
    session = PracticeCalibration()
    assert session.view().prompt is None
    assert session.view().description is None
    initial = session.view()
    with pytest.raises(ValueError, match="missing_fields"):
        session.submit("blind-recognition", {})
    assert session.view() == initial
    view = session.submit("blind-recognition", response("blind-recognition"))
    assert view.prompt == PRACTICE_PROMPT
    assert view.description
    assert view.next_stage == "prompt-aware-criteria"
    with pytest.raises(ValueError, match="already locked"):
        session.submit("blind-recognition", response("blind-recognition"))
    assert session.view() == view


@pytest.mark.parametrize("stage", ["prompt-aware-criteria", "pairwise-preference", "unknown"])
def test_callbacks_cannot_bypass_server_stage_order(stage):
    session = PracticeCalibration()
    initial = session.view()
    with pytest.raises(ValueError):
        session.submit(stage, response(stage) if stage != "unknown" else {})
    assert session.view() == initial


def test_reference_sessions_are_isolated_and_all_stages_lock_once():
    first, second = PracticeCalibration(), PracticeCalibration()
    for stage in ("blind-recognition", "prompt-aware-criteria", "pairwise-preference"):
        view = first.submit(stage, response(stage))
        with pytest.raises(ValueError, match="already locked"):
            first.submit(stage, response(stage))
    assert view.next_stage is None
    assert len(view.completed_stages) == 3
    assert second.view().next_stage == "blind-recognition"
    assert second.view().completed_stages == ()
    assert second.view().prompt is None


def test_text_supported_practice_is_explicitly_separate_from_visual_recognition():
    session = PracticeCalibration(text_support=True)
    view = session.view()
    assert view.description
    assert view.prompt is None
    assert view.text_support
    assert not view.blind_recognition
    assert PracticeCalibration().view().blind_recognition
    session.submit("blind-recognition", response("blind-recognition"))
    assert not session.view().blind_recognition


@pytest.mark.parametrize("value", ["true", 1, None])
def test_reference_mode_is_not_coerced(value):
    with pytest.raises(ValueError, match="boolean"):
        PracticeCalibration(text_support=value)


@pytest.mark.parametrize(
    "field,value",
    [
        ("recognition_confidence", True),
        ("recognition_confidence", 101),
        ("animal_open_text", "x" * 2001),
        ("email", "test@example.invalid"),
    ],
)
def test_invalid_practice_submission_preserves_prior_state(field, value):
    session = PracticeCalibration()
    candidate = response("blind-recognition")
    candidate[field] = value
    with pytest.raises(ValueError):
        session.submit("blind-recognition", candidate)
    assert session.view().completed_stages == ()
