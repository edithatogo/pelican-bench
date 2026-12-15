"""In-memory practice controller for the separately versioned accessibility UI.

This controller has no assignment service, persistence, consent or study authority.
It reuses the normative stage validator instead of trusting hidden UI controls.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from .human_study import CalibrationSession

PRACTICE_PROMPT = "Generate an SVG of a pelican riding a bicycle"
PRACTICE_DESCRIPTION = (
    "A line drawing shows a white bird with a long orange bill and a pale throat pouch, "
    "above a bicycle with two circular wheels. Its legs reach toward the pedals and "
    "one wing reaches toward the handlebar. This is an authored description of a "
    "public practice fixture, not a human rating or a correctness judgement."
)


@dataclass(frozen=True, slots=True)
class PracticeView:
    """Only the information permitted at the current practice stage."""

    next_stage: str | None
    completed_stages: tuple[str, ...]
    prompt: str | None
    description: str | None
    text_support: bool
    blind_recognition: bool


@dataclass(slots=True)
class PracticeCalibration:
    """An isolated practice session; discard it to clear all practice responses."""

    text_support: bool = False
    _session: CalibrationSession = field(
        default_factory=lambda: CalibrationSession("practice-only", "public-practice-fixture"),
        init=False,
        repr=False,
    )

    def __post_init__(self) -> None:
        if type(self.text_support) is not bool:
            raise ValueError("text_support must be a boolean")

    def view(self) -> PracticeView:
        """Do not disclose a prompt before the server has locked the first response."""
        disclosed = self._session.prompt_disclosure_permitted
        return PracticeView(
            next_stage=self._session.next_stage,
            completed_stages=self._session.completed_stages,
            prompt=PRACTICE_PROMPT if disclosed else None,
            description=PRACTICE_DESCRIPTION if disclosed or self.text_support else None,
            text_support=self.text_support,
            blind_recognition=not self.text_support,
        )

    def submit(self, stage: str, response: Mapping[str, Any]) -> PracticeView:
        """Lock a valid stage once; invalid or out-of-order requests leave state intact."""
        self._session.submit(stage, response)
        return self.view()
