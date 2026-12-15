"""Wall-clock expiry and capacity recovery against the actual SDK server."""

from __future__ import annotations

import asyncio
import json
import time
from typing import Any


async def exercise_lifetimes(port: int) -> list[dict[str, Any]]:
    from websockets.asyncio.client import connect
    from websockets.exceptions import ConnectionClosed

    endpoint = f"ws://127.0.0.1:{port}/ws"

    async def reset_and_check(wire, label: str) -> None:
        await wire.send(json.dumps({"type": "reset", "data": {"episode_id": label, "seed": 7}}))
        result = json.loads(await asyncio.wait_for(wire.recv(), 5))
        if result["type"] != "observation":
            raise ValueError(f"{label}: reset failed")
        if result["data"]["observation"]["canvas"]["elements"] != {}:
            raise ValueError(f"{label}: a recovered session inherited state")

    async def idle() -> dict[str, Any]:
        async with connect(endpoint, proxy=None, max_size=262144) as wire:
            await reset_and_check(wire, "idle-session")
            started = time.monotonic()
            # SDK 1.0.0 reaps a 30-second idle session every 7.5 seconds.
            await asyncio.sleep(40)
            await wire.send(json.dumps({"type": "state"}))
            response = json.loads(await asyncio.wait_for(wire.recv(), 5))
            if response["type"] != "error" or response["data"]["code"] != "SESSION_ERROR":
                raise ValueError("idle session remained active after the reaping window")
            if "expired" not in response["data"]["message"].lower():
                raise ValueError("unexpected idle expiry response")
            elapsed = time.monotonic() - started
        async with connect(endpoint, proxy=None, max_size=262144) as fresh:
            await reset_and_check(fresh, "after-idle-expiry")
        return {
            "check": "idle-expiry-and-empty-capacity-recovery",
            "passed": True,
            "observed_after_seconds": elapsed,
            "response": response,
        }

    async def absolute() -> dict[str, Any]:
        async with connect(endpoint, proxy=None, max_size=262144) as wire:
            connected = time.monotonic()
            await reset_and_check(wire, "absolute-session")
            for index in range(11):
                await asyncio.sleep(max(0, connected + 10 * (index + 1) - time.monotonic()))
                await wire.send(json.dumps({"type": "state"}))
                state = json.loads(await asyncio.wait_for(wire.recv(), 5))
                if state["type"] != "state":
                    raise ValueError("active session ended before its absolute limit")
            try:
                await asyncio.wait_for(wire.recv(), 20)
            except ConnectionClosed as closed:
                elapsed = time.monotonic() - connected
                code = closed.code
            else:
                raise ValueError("absolute session did not close")
            # SDK cancellation cleanup may send its normal 1000 close before
            # the enclosing lifetime middleware can send policy code 1008.
            if not 119 <= elapsed <= 125 or code not in {1000, 1008}:
                raise ValueError("absolute session expiry exceeded the qualified bounds")
        async with connect(endpoint, proxy=None, max_size=262144) as fresh:
            await reset_and_check(fresh, "after-absolute-expiry")
        return {
            "check": "absolute-expiry-with-activity-and-empty-capacity-recovery",
            "passed": True,
            "elapsed_seconds": elapsed,
            "close_code": code,
            "successful_keepalive_state_responses": 11,
        }

    return list(await asyncio.gather(idle(), absolute()))
