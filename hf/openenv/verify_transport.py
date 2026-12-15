#!/usr/bin/env python3
"""Qualify the real official OpenEnv client/server on a bounded public fixture."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import http.client
import importlib.metadata
import json
import os
import platform
import socket
import subprocess  # nosec B404
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SURFACE = Path(__file__).resolve().parent
SDK_VERSION = "1.0.0"
SDK_SOURCE = "62dcba436b3b3bedcf8c9871abfc8d4b5603f1e4"
SDK_WHEEL_SHA256 = "a5075408c55416fcf2b4a1f6383fe9e3878c467c1ccd69051e712360f286156b"


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def http_probe(port: int, path: str) -> tuple[int, dict]:
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=1)
    try:
        connection.request("GET", path)
        response = connection.getresponse()
        data = response.read(256 * 1024 + 1)
        require(len(data) <= 256 * 1024, "HTTP probe exceeded response budget")
        return response.status, json.loads(data)
    finally:
        connection.close()


async def exercise(port: int) -> dict:
    # Imports deliberately use the separately installed official SDK. There is
    # no local substitute for EnvClient or its WebSocket implementation.
    from pelican_canvas_env import CanvasAction, PelicanCanvasClient
    from pelican_canvas_env.models import MAX_ACTIONS, MAX_EPISODES, MAX_MESSAGE_BYTES, MAX_MESSAGES
    from websockets.asyncio.client import connect
    from websockets.exceptions import ConnectionClosed, InvalidStatus

    from pelicanbench.io import content_hash

    base_url = f"http://127.0.0.1:{port}"
    websocket_url = f"ws://127.0.0.1:{port}/ws"
    observations = []

    def client():
        return PelicanCanvasClient(
            base_url=base_url, connect_timeout_s=5, message_timeout_s=5, max_message_size_mb=0.25
        )

    def retain(label, result):
        payload = result.observation.model_dump(mode="json")
        require(
            content_hash(payload["canvas"]["elements"]) == payload["canvas"]["state_hash"],
            "transport changed canonical visible-state bytes",
        )
        observations.append({"check": label, "observation": payload})
        return payload

    async with client() as first, client() as second:
        original = retain("first-reset", await first.reset(seed=7, episode_id="fixture-first"))
        retain("second-reset", await second.reset(seed=7, episode_id="fixture-second"))
        added = retain(
            "add",
            await first.step(
                CanvasAction(
                    type="add",
                    id="wheel",
                    element={"tag": "circle", "attributes": {"cx": 20, "cy": 20, "r": 10}},
                )
            ),
        )
        require((await second.state()).element_count == 0, "concurrent sessions share canvas state")
        try:
            async with client() as excess:
                await excess.reset()
        except (RuntimeError, ConnectionError) as exc:
            require(
                "capacity" in str(exc).lower() or "maximum" in str(exc).lower(),
                "unexpected third-session error",
            )
        else:
            raise ValueError("third concurrent session exceeded the declared limit")
        failed = retain(
            "invalid-group",
            await first.step(
                CanvasAction(type="group", ids=["wheel", "missing"], group="assembly")
            ),
        )
        require(
            failed["canvas"] == added["canvas"] and failed["error"] is not None,
            "rejected action mutated canvas",
        )
        retain(
            "group", await first.step(CanvasAction(type="group", ids=["wheel"], group="assembly"))
        )
        restored = retain("undo", await first.step(CanvasAction(type="undo")))
        require(
            restored["canvas"]["elements"] == added["canvas"]["elements"],
            "undo did not restore the pre-group state",
        )
        for index in range(MAX_ACTIONS - restored["action_attempts"]):
            result = await first.step(CanvasAction(type="checkpoint", id=f"checkpoint-{index}"))
        exhausted = retain("action-budget-exhausted", result)
        require(
            exhausted["done"] and exhausted["actions_remaining"] == 0,
            "episode did not terminate at its action limit",
        )
        blocked = retain(
            "post-terminal-action", await first.step(CanvasAction(type="delete", id="wheel"))
        )
        require(
            blocked["canvas"] == exhausted["canvas"] and blocked["error"] is not None,
            "post-terminal action mutated state",
        )
        for index in range(MAX_EPISODES - 1):
            reset = retain(f"bounded-reset-{index}", await first.reset(seed=7))
            require(
                reset["canvas"] == original["canvas"], "reset changed deterministic empty state"
            )
        previous = await first.state()
        try:
            await first.reset()
        except RuntimeError as exc:
            require("episode limit" in str(exc), "unexpected reset quota error")
        else:
            raise ValueError("session accepted too many episodes")
        require(await first.state() == previous, "rejected reset mutated session state")

    async with client() as fresh:
        retain("capacity-reused-after-close", await fresh.reset())
        require(
            (await fresh.state()).element_count == 0,
            "reconnected client inherited a previous canvas",
        )

    # The actual SDK must reject malformed wire actions before canvas mutation.
    async with connect(websocket_url, proxy=None, max_size=256 * 1024) as wire:
        await wire.send(json.dumps({"type": "reset", "data": {"episode_id": "wire-validation"}}))
        require(json.loads(await wire.recv())["type"] == "observation", "wire reset failed")
        for action in (
            {"type": "add", "id": "x", "element": {"tag": "script"}},
            {"type": "undo", "metadata": {"unexpected": True}},
            {"type": "call_tool", "name": "unreviewed"},
        ):
            await wire.send(json.dumps({"type": "step", "data": action}))
            require(
                json.loads(await wire.recv())["type"] == "error",
                "SDK accepted an invalid typed action",
            )
        await wire.send(json.dumps({"type": "state"}))
        unchanged = json.loads(await wire.recv())["data"]
        require(
            unchanged["element_count"] == 0 and unchanged["step_count"] == 0,
            "invalid wire action reached canvas",
        )

    for label, payload, count in (
        ("oversize-message", "x" * (MAX_MESSAGE_BYTES + 1), 1),
        ("message-budget", json.dumps({"type": "state"}), MAX_MESSAGES + 1),
    ):
        async with connect(websocket_url, proxy=None, max_size=256 * 1024) as wire:
            try:
                for _ in range(count):
                    await wire.send(payload)
                    await wire.recv()
            except ConnectionClosed as exc:
                require(exc.code == 1009, f"unexpected close for {label}")
            else:
                raise ValueError(f"transport failed to enforce {label}")

    try:
        async with connect(websocket_url, origin="https://example.invalid", proxy=None):
            raise ValueError("browser origin was allowed on the qualification transport")
    except InvalidStatus as exc:
        require(exc.response.status_code == 403, "unexpected origin rejection status")
    for unreviewed in ("mcp", "validation_open", "validation_read", "unknown"):
        async with connect(websocket_url, proxy=None) as wire:
            await wire.send(json.dumps({"type": unreviewed, "data": {}}))
            try:
                await wire.recv()
            except ConnectionClosed as exc:
                require(exc.code == 1008, "unexpected capability rejection code")
            else:
                raise ValueError("unreviewed wire capability reached the SDK")
    from verify_session_lifetimes import exercise_lifetimes

    lifetimes = await exercise_lifetimes(port)
    return {
        "passed": True,
        "checks": [
            "official-sdk-client-round-trip",
            "typed-schema-validation",
            "canonical-state-hash-preserved",
            "concurrent-session-isolation",
            "two-session-capacity",
            "invalid-group-atomicity",
            "group-and-undo",
            "episode-action-limit",
            "reset-limit",
            "capacity-reuse-after-close",
            "malformed-wire-rejection",
            "message-byte-limit",
            "message-count-limit",
            "browser-origin-rejection",
            "unreviewed-wire-capability-rejection",
        ]
        + [result["check"] for result in lifetimes],
        "observations": observations,
        "lifetimes": lifetimes,
    }


def source_identity() -> dict:
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True, timeout=10).strip()  # nosec B603, B607

    files = sorted(
        [
            path
            for path in SURFACE.rglob("*")
            if path.is_file()
            and (path.suffix in {".py", ".toml", ".lock", ".md"} or path.name == "py.typed")
            and "__pycache__" not in path.parts
        ]
    )
    files.extend(
        ROOT / f"src/pelicanbench/{name}"
        for name in (
            "__init__.py",
            "models.py",
            "io.py",
            "canvas.py",
            "environments.py",
            "optional_runtime.py",
            "py.typed",
        )
    )
    files.append(SURFACE / "runtime-sources.json")
    files.append(ROOT / ".github/workflows/openenv-transport.yml")
    dirty = bool(git("status", "--porcelain=v1", "--untracked-files=all"))
    if os.environ.get("GITHUB_ACTIONS") == "true":
        require(not dirty, "hosted qualification requires a clean committed checkout")
    return {
        "commit": git("rev-parse", "HEAD"),
        "tree": git("rev-parse", "HEAD^{tree}"),
        "working_tree_dirty": dirty,
        "files": [
            {
                "path": path.relative_to(ROOT).as_posix(),
                "sha256": "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest(),
            }
            for path in files
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    result = {
        "schema_version": "openenv-transport-qualification-v1",
        "passed": False,
        "evidence_level": "E2",
        "independent_reproduction": False,
        "empirical_claim": False,
        "model_calls": 0,
        "provider_cost_usd": 0,
        "remote_deployment_performed": False,
        "publication_eligible": False,
    }
    # The replay speaks only to its own loopback process. Disable ambient proxy
    # discovery and optional analytics for this process before importing the SDK.
    for name in (
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "ALL_PROXY",
        "http_proxy",
        "https_proxy",
        "all_proxy",
    ):
        os.environ.pop(name, None)
    os.environ.update(
        HF_HUB_OFFLINE="1",
        HF_HUB_DISABLE_TELEMETRY="1",
        GRADIO_ANALYTICS_ENABLED="False",
        DO_NOT_TRACK="1",
    )
    try:
        require(
            importlib.metadata.version("openenv") == SDK_VERSION, "unexpected official SDK version"
        )
        result["source"] = source_identity()
        from pelican_canvas_env import JSON_RUNTIME

        result["json_runtime"] = JSON_RUNTIME
        result["sdk"] = {
            "package": "openenv",
            "version": SDK_VERSION,
            "source_commit": SDK_SOURCE,
            "wheel_sha256": SDK_WHEEL_SHA256,
            "provenance_url": "https://pypi.org/project/openenv/1.0.0/",
        }
        result["environment"] = {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "packages": sorted(
                [
                    {"name": distribution.metadata["Name"], "version": distribution.version}
                    for distribution in importlib.metadata.distributions()
                ],
                key=lambda row: row["name"].casefold(),
            ),
        }
        with (
            socket.socket() as listener,
            (output / "server.log").open("x", encoding="utf-8") as log,
        ):
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            port = listener.getsockname()[1]
            environment = {
                key: os.environ[key]
                for key in (
                    "PATH",
                    "HF_HUB_OFFLINE",
                    "HF_HUB_DISABLE_TELEMETRY",
                    "GRADIO_ANALYTICS_ENABLED",
                    "DO_NOT_TRACK",
                )
                if key in os.environ
            }
            environment["ENABLE_WEB_INTERFACE"] = "false"
            command = [
                sys.executable,
                "-m",
                "uvicorn",
                "app:app",
                "--fd",
                str(listener.fileno()),
                "--ws-max-size",
                "16384",
                "--log-level",
                "warning",
                "--no-access-log",
            ]
            server = subprocess.Popen(
                command,
                cwd=SURFACE,
                env=environment,
                pass_fds=(listener.fileno(),),
                stdout=log,
                stderr=subprocess.STDOUT,
            )  # nosec B603
            try:
                deadline = time.monotonic() + 30
                while True:
                    require(server.poll() is None, "OpenEnv server exited before readiness")
                    try:
                        if http_probe(port, "/health")[0] == 200:
                            break
                    except (OSError, ValueError):
                        pass
                    require(
                        time.monotonic() < deadline, "OpenEnv server readiness deadline exceeded"
                    )
                    time.sleep(0.1)
                require(
                    http_probe(port, "/schema")[0] == 200, "official SDK schema endpoint missing"
                )
                require(http_probe(port, "/web")[0] == 404, "unreviewed web UI exposed")
                verification = asyncio.run(asyncio.wait_for(exercise(port), timeout=165))
                result.update(verification)
            finally:
                server.terminate()
                try:
                    server.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait(timeout=5)
        result["limitations"] = [
            "Local CPU fixture transport qualification, not native application or model qualification.",
            "No public Space, pinned container image, authentication service or egress sandbox is established.",
            "The replay covers real idle and absolute expiry, but does not establish a quota across reconnecting public users.",
        ]
    except Exception as exc:
        result["error_type"] = type(exc).__name__
        result["error"] = str(exc)[-2000:]
    result["elapsed_seconds"] = time.monotonic() - started
    result["server_log_sha256"] = (
        "sha256:" + hashlib.sha256((output / "server.log").read_bytes()).hexdigest()
        if (output / "server.log").exists()
        else None
    )
    (output / "qualification.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                key: result[key]
                for key in (
                    "passed",
                    "evidence_level",
                    "model_calls",
                    "remote_deployment_performed",
                    "elapsed_seconds",
                )
            }
            | {"error": result.get("error"), "checks": result.get("checks", [])},
            sort_keys=True,
        )
    )
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
