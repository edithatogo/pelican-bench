"""Strict, bounded transport models for public deterministic drawing fixtures."""

from __future__ import annotations

from typing import Annotated, Any, Literal, Self

from openenv.core.env_server.types import Action, Observation, ResetRequest, State
from pydantic import BaseModel, ConfigDict, Field, field_serializer, model_validator

MAX_ELEMENTS = 16
MAX_ACTIONS = 32
MAX_EPISODES = 4
MAX_SESSIONS = 2
MAX_MESSAGE_BYTES = 16_384
MAX_MESSAGES = 128
MAX_SESSION_SECONDS = 120

Identifier = Annotated[
    str, Field(strict=True, min_length=1, max_length=64, pattern=r"^[A-Za-z0-9][A-Za-z0-9_.:-]*$")
]
AttributeName = Annotated[str, Field(strict=True, min_length=1, max_length=64)]
AttributeValue = (
    Annotated[int, Field(strict=True, ge=-1_000_000, le=1_000_000)]
    | Annotated[float, Field(strict=True, allow_inf_nan=False, ge=-1_000_000, le=1_000_000)]
    | Annotated[str, Field(strict=True, max_length=256)]
)
Tag = Literal["g", "path", "circle", "ellipse", "rect", "line", "polyline", "polygon"]


class ElementFields(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    attributes: dict[AttributeName, AttributeValue] = Field(default_factory=dict, max_length=16)
    text: Annotated[str, Field(max_length=256)] | None = None
    group: Identifier | None = None


class ElementChanges(ElementFields):
    tag: Tag | None = None


class Element(ElementFields):
    tag: Tag


class CanvasAction(Action):
    model_config = ConfigDict(extra="forbid", strict=True)
    metadata: dict[str, Any] = Field(default_factory=dict, max_length=0)
    type: Literal["add", "update", "delete", "group", "ungroup", "checkpoint", "undo"]
    id: Identifier | None = None
    ids: list[Identifier] = Field(default_factory=list, max_length=MAX_ELEMENTS)
    group: Identifier | None = None
    element: Element | None = None
    changes: ElementChanges | None = None

    @model_validator(mode="after")
    def action_fields(self) -> Self:
        allowed = {
            "add": {"type", "id", "element"},
            "update": {"type", "id", "changes"},
            "delete": {"type", "id"},
            "group": {"type", "ids", "group"},
            "ungroup": {"type", "ids"},
            "checkpoint": {"type", "id"},
            "undo": {"type"},
        }[self.type]
        if self.model_fields_set - {"metadata"} - allowed:
            raise ValueError("fields do not match the selected action")
        required: set[str] = allowed - {"type"}
        if self.type == "checkpoint":
            required = set()
        if any(getattr(self, name) is None for name in required):
            raise ValueError("selected action is missing a required field")
        if self.type in {"group", "ungroup"} and (
            not self.ids or len(self.ids) != len(set(self.ids))
        ):
            raise ValueError("grouping requires a nonempty list of distinct identifiers")
        return self

    def canvas_payload(self) -> dict[str, Any]:
        return self.model_dump(mode="json", exclude={"metadata"}, exclude_unset=True)


class CanvasSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    elements: dict[Identifier, Element] = Field(max_length=MAX_ELEMENTS)
    state_hash: Annotated[str, Field(pattern=r"^sha256:[0-9a-f]{64}$")]
    steps: Annotated[int, Field(ge=0, le=MAX_ACTIONS)]
    checkpoints: list[Identifier] = Field(max_length=MAX_ACTIONS)

    @field_serializer("elements")
    def serialize_elements(self, value: dict[str, Element]) -> dict[str, Any]:
        # Preserve the canonical hash's exact visible fields; optional model
        # defaults must not appear as new fields in a transported canvas state.
        return {name: element.model_dump(exclude_unset=True) for name, element in value.items()}


class CanvasObservation(Observation):
    model_config = ConfigDict(extra="forbid", strict=True)
    canvas: CanvasSnapshot
    error: Annotated[str, Field(max_length=512)] | None = None
    action_attempts: Annotated[int, Field(ge=0, le=MAX_ACTIONS)]
    actions_remaining: Annotated[int, Field(ge=0, le=MAX_ACTIONS)]


class CanvasState(State):
    model_config = ConfigDict(extra="forbid", strict=True)
    episode_id: Identifier | None = None
    step_count: Annotated[int, Field(ge=0, le=MAX_ACTIONS)] = 0
    episodes_started: Annotated[int, Field(ge=0, le=MAX_EPISODES)] = 0
    canvas_state_hash: Annotated[str, Field(pattern=r"^sha256:[0-9a-f]{64}$")]
    element_count: Annotated[int, Field(ge=0, le=MAX_ELEMENTS)]
    done: bool


class CanvasReset(ResetRequest):
    model_config = ConfigDict(extra="forbid", strict=True)
    seed: Annotated[int, Field(ge=0, le=2**32 - 1)] | None = None
    episode_id: Identifier | None = None
