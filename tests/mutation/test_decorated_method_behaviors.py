"""Behavioral contracts for methods omitted by the pinned native mutation engine."""

from __future__ import annotations

from copy import deepcopy
from dataclasses import FrozenInstanceError
from xml.etree import ElementTree

import pytest

from pelicanbench.canvas import CanvasEnvironment
from pelicanbench.human_study import CalibrationSession, ResponseValidation
from pelicanbench.qualification import JudgeQualificationOutcome, ModelQualificationOutcome
from pelicanbench.simon_corpus import SimonCorpusPolicy

pytestmark = pytest.mark.mutation


def _add(canvas: CanvasEnvironment, identifier: str = "one") -> None:
    canvas.step(
        {"type": "add", "id": identifier, "element": {"tag": "circle", "attributes": {"r": 2}}}
    )


def _blind_response() -> dict[str, object]:
    return {
        "animal_open_text": "pelican",
        "mobile_object_open_text": "bicycle",
        "relation_open_text": "riding",
        "recognition_confidence": 0.8,
    }


def test_canvas_reset_clears_all_observable_history() -> None:
    canvas = CanvasEnvironment()
    _add(canvas)
    canvas.step({"type": "checkpoint", "id": "saved"})
    result = canvas.reset()
    assert canvas.elements == {}
    assert canvas.history == []
    assert canvas.checkpoints == {}
    assert canvas.events == []
    assert result == CanvasEnvironment().state()
    assert not hasattr(canvas, "__dict__")


def test_canvas_state_returns_detached_values_and_observed_steps() -> None:
    canvas = CanvasEnvironment()
    _add(canvas)
    state = canvas.state()
    assert state["steps"] == 1
    assert state["elements"]["one"]["attributes"]["r"] == 2
    state["elements"]["one"]["attributes"]["r"] = 99
    assert canvas.elements["one"]["attributes"]["r"] == 2
    assert canvas.state()["state_hash"] == state["state_hash"]


def test_canvas_capacity_failure_preserves_state_and_undo_history() -> None:
    canvas = CanvasEnvironment(max_elements=1)
    _add(canvas)
    before = deepcopy(canvas)
    with pytest.raises(ValueError, match="element limit"):
        _add(canvas, "two")
    assert canvas == before


def test_canvas_restore_detaches_checkpoint_and_preserves_undo() -> None:
    canvas = CanvasEnvironment()
    _add(canvas)
    canvas.step({"type": "checkpoint", "id": "saved"})
    saved = deepcopy(canvas.checkpoints["saved"])
    canvas.step({"type": "delete", "id": "one"})
    before_restore = deepcopy(canvas.elements)
    assert canvas.restore("saved")["elements"] == saved
    canvas.step({"type": "update", "id": "one", "changes": {"attributes": {"r": 9}}})
    assert canvas.checkpoints["saved"] == saved
    canvas.step({"type": "undo"})
    canvas.step({"type": "undo"})
    assert canvas.elements == before_restore


def test_canvas_svg_escapes_attribute_content_without_new_attributes() -> None:
    canvas = CanvasEnvironment()
    canvas.step(
        {
            "type": "add",
            "id": "safe",
            "element": {"tag": "circle", "attributes": {"aria-label": 'bird "quoted" <wing>'}},
        }
    )
    svg = canvas.to_svg()
    assert "&quot;quoted&quot; &lt;wing&gt;" in svg
    parsed = ElementTree.fromstring(svg)
    assert parsed[0].attrib == {"id": "safe", "aria-label": 'bird "quoted" <wing>'}


def test_canvas_static_sanitizer_rejects_each_active_attribute_scheme() -> None:
    for value in ("url(https://example.org/a)", "javascript:alert(1)", "data:image/svg+xml,x"):
        with pytest.raises(ValueError, match="active or external"):
            CanvasEnvironment._sanitize_element({"attributes": {"fill": value}}, partial=True)
    assert CanvasEnvironment._sanitize_element({"attributes": {"fill": "blue"}}, partial=True) == {
        "attributes": {"fill": "blue"}
    }


def test_session_property_state_and_blind_before_prompt_order() -> None:
    session = CalibrationSession("assignment", "artifact")
    assert session.completed_stages == ()
    assert session.next_stage == "blind-recognition"
    assert session.prompt_disclosure_permitted is False
    with pytest.raises(ValueError, match="in order"):
        session.submit("prompt-aware-criteria", {})
    first = session.submit("blind-recognition", _blind_response())
    assert first.previous_receipt_hash is None
    assert session.completed_stages == ("blind-recognition",)
    assert session.next_stage == "prompt-aware-criteria"
    assert session.prompt_disclosure_permitted is True
    assert not hasattr(session, "__dict__")


def test_session_locked_response_and_export_retain_receipt() -> None:
    session = CalibrationSession("assignment", "artifact")
    receipt = session.submit("blind-recognition", _blind_response())
    before = session.export()
    with pytest.raises(ValueError, match="already locked"):
        session.submit("blind-recognition", _blind_response())
    assert session.export() == before
    assert before["completed_stages"] == ["blind-recognition"]
    assert before["receipts"] == [receipt.as_dict()]
    assert before["responses"] == {"blind-recognition": _blind_response()}


def test_response_validation_property_and_export_preserve_invalidity() -> None:
    valid = ResponseValidation("blind-recognition", (), (), ())
    invalid = ResponseValidation("blind-recognition", ("animal_open_text",), (), ())
    assert valid.valid is True
    assert invalid.valid is False
    assert valid.as_dict()["valid"] is True
    assert invalid.as_dict()["valid"] is False


def test_model_outcome_rejects_inconsistent_evidence_and_attempts() -> None:
    base = {
        "cell_id": "cell",
        "retained": True,
        "eventual_success": True,
        "valid_svg": True,
        "secure_render": True,
        "first_attempt_success": True,
    }
    valid = ModelQualificationOutcome(**base)
    assert valid.attempts == 1
    assert not hasattr(valid, "__dict__")
    with pytest.raises(FrozenInstanceError):
        valid.attempts = 2  # type: ignore[misc]
    for changes in ({"attempts": 0}, {"eventual_success": False}, {"valid_svg": False}):
        with pytest.raises(ValueError):
            ModelQualificationOutcome(**(base | changes))


def test_judge_outcome_requires_booleans_and_bounded_numeric_agreement() -> None:
    base = {
        "cell_id": "cell",
        "schema_valid": True,
        "output_complete": True,
        "source_independent": True,
        "prompt_leakage": False,
        "task_correct": True,
    }
    for agreement in (0.0, 1.0, None):
        assert (
            JudgeQualificationOutcome(**base, human_agreement=agreement).human_agreement
            == agreement
        )
    for changes in ({"schema_valid": 1}, {"human_agreement": True}, {"human_agreement": -0.1}):
        with pytest.raises(ValueError):
            JudgeQualificationOutcome(**(base | changes))


def test_simon_policy_enforces_every_positive_bound() -> None:
    valid = SimonCorpusPolicy(max_feed_bytes=1, max_entries=1, max_entry_text_chars=1)
    assert not hasattr(valid, "__dict__")
    for name in ("max_feed_bytes", "max_entries", "max_entry_text_chars"):
        with pytest.raises(ValueError, match=name):
            SimonCorpusPolicy(**{name: 0})
