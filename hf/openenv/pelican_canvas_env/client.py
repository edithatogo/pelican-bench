"""Typed client using the official OpenEnv WebSocket implementation."""

from typing import Any

from openenv.core.client_types import StepResult
from openenv.core.env_client import EnvClient

from .models import CanvasAction, CanvasObservation, CanvasState


class PelicanCanvasClient(EnvClient[CanvasAction, CanvasObservation, CanvasState]):
    def _step_payload(self, action: CanvasAction) -> dict[str, Any]:
        return action.model_dump(mode="json", exclude_unset=True)

    def _parse_result(self, payload: dict[str, Any]) -> StepResult[CanvasObservation]:
        observation = CanvasObservation.model_validate(
            {
                **payload["observation"],
                "reward": payload["reward"],
                "done": payload["done"],
            }
        )
        return StepResult(observation=observation, reward=payload["reward"], done=payload["done"])

    def _parse_state(self, payload: dict[str, Any]) -> CanvasState:
        return CanvasState.model_validate(payload)
