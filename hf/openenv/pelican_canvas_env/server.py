"""Loopback qualification server with bounded sessions and no browser UI."""

from __future__ import annotations

import asyncio
import json
from contextlib import suppress
from typing import cast

# SDK 1.0.0 leaves Environment's generics unspecified in this public factory.
from openenv.core.env_server.http_server import (
    create_fastapi_app,  # pyright: ignore[reportUnknownVariableType]
)
from openenv.core.env_server.types import ConcurrencyConfig
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from .environment import PelicanCanvasEnvironment
from .models import (
    MAX_MESSAGE_BYTES,
    MAX_MESSAGES,
    MAX_SESSION_SECONDS,
    MAX_SESSIONS,
    CanvasAction,
    CanvasObservation,
    CanvasReset,
    CanvasState,
)


class BoundedSession:
    """Enforce resource limits before the SDK parses arbitrary incoming messages."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "websocket":
            await self.app(scope, receive, send)
            return
        if scope["path"] != "/ws" or scope.get("query_string"):
            await send({"type": "websocket.close", "code": 1008})
            return
        # The qualification command binds only loopback. Refuse cross-origin
        # browser use even if this ASGI app is accidentally mounted elsewhere.
        if any(key.lower() == b"origin" for key, _ in scope.get("headers", [])):
            await send({"type": "websocket.close", "code": 1008})
            return
        received = 0

        async def bounded_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "websocket.receive":
                received += 1
                data = message.get("bytes") or (message.get("text") or "").encode("utf-8")
                if received > MAX_MESSAGES or len(data) > MAX_MESSAGE_BYTES:
                    await send({"type": "websocket.close", "code": 1009})
                    return {"type": "websocket.disconnect", "code": 1009}
                # The official /ws route also supports MCP and validation
                # controls. Exclude those capabilities before SDK dispatch.
                try:
                    envelope = json.loads(message.get("text") or "")
                except (ValueError, RecursionError):
                    envelope = None
                if not isinstance(envelope, dict) or cast(dict[str, object], envelope).get(
                    "type"
                ) not in (
                    "reset",
                    "step",
                    "state",
                    "close",
                ):
                    await send({"type": "websocket.close", "code": 1008})
                    return {"type": "websocket.disconnect", "code": 1008}
            return message

        try:
            await asyncio.wait_for(self.app(scope, bounded_receive, send), MAX_SESSION_SECONDS)
        except TimeoutError:
            with suppress(RuntimeError):
                await send({"type": "websocket.close", "code": 1008})


def build_app() -> ASGIApp:
    application = create_fastapi_app(
        PelicanCanvasEnvironment,
        CanvasAction,
        CanvasObservation,
        concurrency_config=ConcurrencyConfig(max_concurrent_envs=MAX_SESSIONS, session_timeout=30),
        env_name="pelican_canvas",
        state_cls=CanvasState,
        reset_cls=CanvasReset,
        mode="simulation",
    )
    # Only the qualified session transport and read-only probes are exposed.
    # HTTP compatibility mutation routes and optional UI/MCP routes are excluded.
    application.router.routes = [
        route
        for route in application.router.routes
        if getattr(route, "path", None) in {"/ws", "/health", "/schema"}
    ]
    return BoundedSession(application)
