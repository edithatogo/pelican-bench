"""One existing PelicanCanvas wrapper per real OpenEnv client session."""

from __future__ import annotations

from typing import Any
from uuid import uuid4

from openenv.core.env_server.interfaces import Environment

from pelicanbench.canvas import CanvasEnvironment
from pelicanbench.environments import PelicanCanvasOpenEnv

from .models import (
    MAX_ACTIONS,
    MAX_ELEMENTS,
    MAX_EPISODES,
    CanvasAction,
    CanvasObservation,
    CanvasReset,
    CanvasSnapshot,
    CanvasState,
)


class PelicanCanvasEnvironment(Environment[CanvasAction, CanvasObservation, CanvasState]):
    SUPPORTS_CONCURRENT_SESSIONS = True

    def __init__(self) -> None:
        super().__init__()
        self.canvas = PelicanCanvasOpenEnv(CanvasEnvironment(max_elements=MAX_ELEMENTS))
        self.episode_id: str | None = None
        self.episodes_started = 0
        self.attempts = 0

    def _observation(self, *, reward: float, error: str | None = None) -> CanvasObservation:
        snapshot = self.canvas.state()
        snapshot["checkpoints"] = list(snapshot["checkpoints"])
        return CanvasObservation(
            canvas=CanvasSnapshot.model_validate(snapshot),
            reward=reward,
            done=self.episode_id is None or self.attempts >= MAX_ACTIONS,
            error=error,
            action_attempts=self.attempts,
            actions_remaining=MAX_ACTIONS - self.attempts,
        )

    def reset(
        self, seed: int | None = None, episode_id: str | None = None, **kwargs: Any
    ) -> CanvasObservation:
        parameters = CanvasReset.model_validate({"seed": seed, "episode_id": episode_id, **kwargs})
        if self.episodes_started >= MAX_EPISODES:
            raise ValueError("session episode limit reached; close this client")
        self.canvas.reset()
        self.episode_id = parameters.episode_id or f"episode-{uuid4().hex}"
        self.episodes_started += 1
        self.attempts = 0
        return self._observation(reward=0.0)

    def step(
        self, action: CanvasAction, timeout_s: float | None = None, **kwargs: Any
    ) -> CanvasObservation:
        if kwargs:
            raise ValueError("unexpected step options")
        if self.episode_id is None:
            return self._observation(reward=-0.05, error="reset is required before step")
        if self.attempts >= MAX_ACTIONS:
            return self._observation(reward=-0.05, error="episode action limit reached")
        self.attempts += 1
        result = self.canvas.step(action.canvas_payload())
        return self._observation(reward=result["reward"], error=result.get("error"))

    @property
    def state(self) -> CanvasState:
        snapshot = self.canvas.state()
        return CanvasState(
            episode_id=self.episode_id,
            step_count=self.attempts,
            episodes_started=self.episodes_started,
            canvas_state_hash=snapshot["state_hash"],
            element_count=len(snapshot["elements"]),
            done=self.episode_id is None or self.attempts >= MAX_ACTIONS,
        )

    def close(self) -> None:
        self.canvas.reset()
        self.episode_id = None
