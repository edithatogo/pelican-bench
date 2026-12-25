#!/usr/bin/env python3
"""Run and remove the pinned, disposable, no-model Penpot qualification stack."""

from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import math
import os
import re
import secrets
import select
import socket
import socketserver
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request
import zipfile
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager, suppress
from decimal import Decimal
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
PROJECT = "pelicanbench-penpot-qualification"
MAX_LOG_BYTES = 2 * 1024 * 1024
OBSERVATION_ERRORS = (
    OSError,
    ValueError,
    KeyError,
    IndexError,
    TypeError,
    RuntimeError,
    subprocess.SubprocessError,
)


def redact(text: str, private_values: list[str]) -> str:
    """Remove generated disposable credentials before any text evidence is written."""
    for value in private_values:
        if len(value) >= 8:
            text = text.replace(value, "[REDACTED]")
    text = re.sub(
        r"((?:userToken|password|auth-token|authorization|secret)[\"']?\s*[:=]\s*[\"']?)([^\s&\"',}]+)",
        r"\1[REDACTED]",
        text,
        flags=re.IGNORECASE,
    )
    return re.sub(r"Bearer\s+[A-Za-z0-9_.~+/=-]+", "Bearer [REDACTED]", text)


def execute(arguments: list[str], *, timeout: int = 60) -> subprocess.CompletedProcess[str]:
    """Execute a fixed local command without passing it through a shell."""
    return subprocess.run(
        arguments,
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )


def select_loopback_transport(
    container: dict[str, Any],
    network: dict[str, Any],
    expected_container_id: str,
    expected_image_id: str,
) -> dict[str, Any]:
    """Select only the exact owned frontend when Docker omits its requested mapping."""
    name = f"{PROJECT}_qualification"
    expected_ports = {"8080/tcp": [{"HostIp": "127.0.0.1", "HostPort": "9001"}]}
    try:
        labels = container["Config"]["Labels"]
        endpoint = container["NetworkSettings"]["Networks"][name]
        address = ipaddress.IPv4Address(endpoint["IPAddress"])
        membership = ipaddress.IPv4Interface(
            network["Containers"][expected_container_id]["IPv4Address"]
        )
        subnets = network["IPAM"]["Config"]
        if (
            not re.fullmatch(r"[a-f0-9]{64}", expected_container_id)
            or not re.fullmatch(r"sha256:[a-f0-9]{64}", expected_image_id)
            or container["Id"] != expected_container_id
            or container["Image"] != expected_image_id
            or container["State"]["Running"] is not True
            or labels["com.docker.compose.project"] != PROJECT
            or labels["com.docker.compose.service"] != "penpot-frontend"
            or network["Name"] != name
            or network["Driver"] != "bridge"
            or network["Internal"] is not True
            or set(container["NetworkSettings"]["Networks"]) != {name}
            or endpoint["NetworkID"] != network["Id"]
            or membership.ip != address
            or not address.is_private
            or address.is_loopback
            or address.is_link_local
            or address.is_unspecified
            or address.is_multicast
            or len(subnets) != 1
            or membership.network != ipaddress.IPv4Network(subnets[0]["Subnet"])
            or address
            in {
                membership.network.network_address,
                membership.network.broadcast_address,
                ipaddress.IPv4Address(subnets[0]["Gateway"]),
            }
            or container["HostConfig"]["PortBindings"] != expected_ports
        ):
            raise ValueError("frontend ownership, private network or target identity mismatch")
        effective_ports = container["NetworkSettings"]["Ports"]
        if effective_ports == expected_ports:
            mode = "docker-published-loopback"
        elif effective_ports in ({}, {"8080/tcp": None}, {"8080/tcp": []}):
            mode = "bounded-host-loopback-relay"
        else:
            raise ValueError("unexpected effective frontend port mapping")
    except (KeyError, TypeError, IndexError) as error:
        raise ValueError("missing inspected frontend or network identity") from error
    return {
        "mode": mode,
        "container_id": expected_container_id,
        "image_id": expected_image_id,
        "network_id": network["Id"],
        "network_name": name,
        "network_internal": True,
        "requested_ports": expected_ports,
        "effective_ports": effective_ports,
        "target_host": str(address),
        "target_port": 8080,
        "listen_host": "127.0.0.1",
        "listen_port": 9001,
    }


class LoopbackRelay(socketserver.ThreadingTCPServer):
    """Bounded opaque transport from host loopback to one inspected private IPv4."""

    allow_reuse_address = False
    daemon_threads = False
    block_on_close = True
    request_queue_size = 32

    def __init__(
        self,
        target_host: str,
        *,
        target_port: int = 8080,
        listen_port: int = 9001,
        maximum_connections: int = 32,
        maximum_forward_bytes: int = 1024 * 1024 * 1024,
        idle_seconds: float = 180,
    ) -> None:
        address = ipaddress.IPv4Address(target_host)
        if (
            not address.is_private
            or address.is_unspecified
            or address.is_multicast
            or address.is_link_local
            or type(target_port) is not int
            or type(listen_port) is not int
            or type(maximum_connections) is not int
            or type(maximum_forward_bytes) is not int
            or type(idle_seconds) not in {int, float}
            or not 1 <= target_port <= 65535
            or listen_port not in {0, 9001}
            or not 1 <= maximum_connections <= 32
            or not 1 <= maximum_forward_bytes <= 1024 * 1024 * 1024
            or not math.isfinite(idle_seconds)
            or not 0 < idle_seconds <= 180
        ):
            raise ValueError("relay target or resource bounds are invalid")
        self._target = (str(address), target_port)
        self._maximum_connections = maximum_connections
        self._maximum_forward_bytes = maximum_forward_bytes
        self._idle_seconds = idle_seconds
        self._permit = threading.BoundedSemaphore(maximum_connections)
        self._lock = threading.Lock()
        self._closing = threading.Event()
        self._sockets: set[socket.socket] = set()
        self._thread: threading.Thread | None = None
        self._active = self._peak = self._rejections = self._reserved = 0
        self._idle_closes = self._transport_errors = 0
        self._byte_limit_exceeded = self._shutdown_succeeded = False
        # The handler is never instantiated: process_request_thread owns forwarding.
        super().__init__(("127.0.0.1", listen_port), socketserver.BaseRequestHandler)

    def start(self) -> None:
        """Start only this instance's loopback listener, with no detached process."""
        if self._thread is not None or self._closing.is_set():
            raise RuntimeError("relay cannot be restarted")
        self._thread = threading.Thread(
            target=self.serve_forever, kwargs={"poll_interval": 0.05}, daemon=False
        )
        try:
            self._thread.start()
        except RuntimeError:
            self.close()
            raise

    def __enter__(self) -> LoopbackRelay:
        self.start()
        return self

    def __exit__(self, *arguments: object) -> None:
        self.close()

    def process_request(self, request: socket.socket, client_address: Any) -> None:
        """Reserve concurrency before creating a worker; overflow gets no worker."""
        if not self._permit.acquire(blocking=False):
            with self._lock:
                self._rejections += 1
            self.shutdown_request(request)
            return
        with self._lock:
            if self._closing.is_set():
                self._permit.release()
                self.shutdown_request(request)
                return
            self._sockets.add(request)
            self._active += 1
            self._peak = max(self._peak, self._active)
        try:
            super().process_request(request, client_address)
        except RuntimeError:
            self._release(request)
            raise

    def _release(self, request: socket.socket) -> None:
        self.shutdown_request(request)
        with self._lock:
            self._sockets.discard(request)
            self._active -= 1
        self._permit.release()

    def process_request_thread(self, request: socket.socket, client_address: Any) -> None:
        """Copy bounded chunks and preserve half-close for HTTP and WebSocket traffic."""
        upstream = None
        try:
            upstream = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            request.settimeout(3)
            upstream.settimeout(3)
            with self._lock:
                self._sockets.add(upstream)
            if self._closing.is_set():
                return
            upstream.connect(self._target)
            readers = [request, upstream]
            peers = {request: upstream, upstream: request}
            last_activity = time.monotonic()
            while readers and not self._closing.is_set():
                remaining = self._idle_seconds - (time.monotonic() - last_activity)
                if remaining <= 0:
                    with self._lock:
                        self._idle_closes += 1
                    return
                ready, _, _ = select.select(readers, [], [], min(0.1, remaining))
                for source in ready:
                    data = source.recv(65536)
                    if not data:
                        readers.remove(source)
                        with suppress(OSError):
                            peers[source].shutdown(socket.SHUT_WR)
                        continue
                    with self._lock:
                        if self._reserved + len(data) > self._maximum_forward_bytes:
                            self._byte_limit_exceeded = True
                            return
                        self._reserved += len(data)
                    peers[source].sendall(data)
                    last_activity = time.monotonic()
        except (OSError, ValueError):
            # Structural counters only; never retain HTTP headers or payload bytes.
            with self._lock:
                self._transport_errors += 1
        finally:
            if upstream is not None:
                upstream.close()
                with self._lock:
                    self._sockets.discard(upstream)
            self._release(request)

    def close(self) -> None:
        """Stop acceptance and all active sockets before any container teardown."""
        self._closing.set()
        with self._lock:
            connections = tuple(self._sockets)
        for connection in connections:
            with suppress(OSError):
                connection.shutdown(socket.SHUT_RDWR)
            connection.close()
        if self._thread is not None and self._thread.is_alive():
            self.shutdown()
        self.server_close()  # Joins bounded workers; their connect/send timeouts are three seconds.
        if self._thread is not None and self._thread.ident is not None:
            self._thread.join(timeout=5)
        with self._lock:
            self._shutdown_succeeded = (
                self.socket.fileno() == -1
                and self._active == 0
                and (self._thread is None or not self._thread.is_alive())
            )
        if not self._shutdown_succeeded:
            raise RuntimeError("loopback relay shutdown did not complete")

    def snapshot(self) -> dict[str, Any]:
        """Return bounded numeric observations without recording transferred data."""
        with self._lock:
            return {
                "maximum_connections": self._maximum_connections,
                "maximum_forward_bytes": self._maximum_forward_bytes,
                "idle_seconds": self._idle_seconds,
                "connect_send_timeout_seconds": 3,
                "maximum_chunk_bytes": 65536,
                "active_connections": self._active,
                "peak_connections": self._peak,
                "connection_rejections": self._rejections,
                "reserved_forward_bytes": self._reserved,
                "byte_limit_exceeded": self._byte_limit_exceeded,
                "idle_closes": self._idle_closes,
                "transport_errors": self._transport_errors,
                "shutdown_succeeded": self._shutdown_succeeded,
            }


class NoReadinessRedirect(urllib.request.HTTPRedirectHandler):
    """Never move a readiness request away from its declared loopback endpoint."""

    def redirect_request(
        self,
        req: object,
        fp: object,
        code: int,
        msg: str,
        headers: object,
        newurl: str,
    ) -> None:
        """Reject redirects instead of constructing a second HTTP request."""
        return None


def readiness_opener() -> urllib.request.OpenerDirector:
    """Use neither environment proxies nor the default automatic redirect handler."""
    return urllib.request.build_opener(urllib.request.ProxyHandler({}), NoReadinessRedirect())


def wait_for_readiness(
    report: dict[str, Any],
    *,
    maximum_seconds: float = 300,
    clock: Callable[[], float] = time.monotonic,
    pause: Callable[[float], None] = time.sleep,
) -> None:
    """Retain bounded observations while requiring the original fixed-origin HTTP 200."""
    observed: dict[str, Any] = {
        "url": "http://127.0.0.1:9001/readyz",
        "maximum_seconds": maximum_seconds,
        "proxy_policy": "disabled",
        "redirect_policy": "reject",
        "proxy_environment_present": [
            name
            for name in (
                "HTTP_PROXY",
                "http_proxy",
                "HTTPS_PROXY",
                "https_proxy",
                "ALL_PROXY",
                "all_proxy",
            )
            if os.environ.get(name)
        ],
        "attempts": 0,
        "observations": [],
        "ready": False,
    }
    report["readiness"] = observed
    opener = readiness_opener()
    started = clock()
    while True:
        observed["attempts"] += 1
        item: dict[str, Any] = {
            "attempt": observed["attempts"],
            "elapsed_seconds": round(clock() - started, 3),
        }
        try:
            with opener.open("http://127.0.0.1:9001/readyz", timeout=3) as ready:
                item["http_status"] = ready.status
                observed["ready"] = ready.status == 200
        except urllib.error.HTTPError as error:
            item["http_status"] = error.code
            item["error_type"] = type(error).__name__
            item["redirect_location_present"] = bool(
                error.headers and error.headers.get("Location")
            )
            error.close()
        except (OSError, urllib.error.URLError) as error:
            # Never retain arbitrary exception bodies or proxy/credential values.
            reason = getattr(error, "reason", error)
            item["error_type"] = type(error).__name__
            item["reason_type"] = type(reason).__name__
            if isinstance(getattr(reason, "errno", None), int):
                item["errno"] = reason.errno
        observed["observations"].append(item)
        del observed["observations"][:-12]
        if observed["ready"]:
            return
        if clock() - started >= maximum_seconds:
            raise TimeoutError(f"Penpot did not become ready within {maximum_seconds:g} seconds")
        pause(2)


def collect_readiness_diagnostics(
    report: dict[str, Any],
    compose: list[str],
    *,
    save_text: Callable[[str, str], None],
) -> None:
    """Observe the failed boundary without changing readiness, networking or deployment."""
    records: list[dict[str, Any]] = []
    report["readiness_diagnostics"] = records
    bash = [
        *compose,
        "exec",
        "-T",
        "penpot-frontend",
        "/bin/bash",
        "--noprofile",
        "--norc",
        "-c",
    ]
    probes = (
        ("published-port", [*compose, "port", "penpot-frontend", "8080"]),
        (
            "frontend-loopback-health",
            [
                *bash,
                "exec 3<>/dev/tcp/127.0.0.1/8080 || exit 1; "
                "printf '%s\\r\\n' 'GET /readyz HTTP/1.1' 'Host: 127.0.0.1:8080' "
                "'Connection: close' '' >&3; "
                "IFS= read -r -t 3 -n 1024 status <&3 || exit 1; printf '%s\\n' \"$status\"",
            ],
        ),
        (
            "backend-internal-health",
            [
                *bash,
                "exec 3<>/dev/tcp/penpot-backend/6060 || exit 1; "
                "printf '%s\\r\\n' 'GET /readyz HTTP/1.1' 'Host: penpot-backend:6060' "
                "'Connection: close' '' >&3; "
                "IFS= read -r -t 3 -n 1024 status <&3 || exit 1; printf '%s\\n' \"$status\"",
            ],
        ),
    )
    for name, command in probes:
        record: dict[str, Any] = {"name": name}
        records.append(record)
        try:
            result = execute(command, timeout=10)
            record["returncode"] = result.returncode
            match = re.search(r"^HTTP/[0-9.]+ ([0-9]{3})(?:\s|$)", result.stdout)
            if match:
                record["http_status"] = int(match[1])
            save_text(f"readiness-{name}.log", result.stdout + result.stderr)
        except OBSERVATION_ERRORS as error:
            record["error_type"] = type(error).__name__
            if isinstance(error, subprocess.TimeoutExpired):
                record["timeout_seconds"] = error.timeout


def _native_require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(f"native project {message}")


def _native_equal(left: Any, right: Any) -> bool:
    """Preserve JSON types while allowing equal finite integer/float representations."""
    if type(left) in (int, float) and type(right) in (int, float):
        return left == right
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(
            _native_equal(value, right[key]) for key, value in left.items()
        )
    if isinstance(left, list):
        return len(left) == len(right) and all(map(_native_equal, left, right))
    return left == right


def _native_json(data: bytes) -> dict[str, Any]:
    """Read bounded unambiguous JSON; duplicate keys and nonfinite numbers are invalid."""
    _native_require(0 < len(data) <= 2 * 1024 * 1024, "JSON size outside bound")

    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in items:
            _native_require(key not in result, "JSON contains a duplicate key")
            result[key] = value
        return result

    def finite(value: str) -> float:
        number = float(value)
        _native_require(math.isfinite(number), "JSON contains a nonfinite number")
        return number

    try:
        result = json.loads(
            data, object_pairs_hook=pairs, parse_float=finite, parse_constant=finite
        )
    except (UnicodeError, json.JSONDecodeError) as error:
        raise ValueError("native project JSON is malformed") from error
    _native_require(isinstance(result, dict), "JSON object required")
    return result


def _native_path(value: str) -> list[str | Decimal]:
    """Compare the pinned serializer's explicit M/L/C/Z commands without rounding."""
    _native_require(isinstance(value, str) and 0 < len(value) <= 1024 * 1024, "path bound")
    token = r"[MLCZ]|[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?"
    matches = list(re.finditer(token, value))
    tokens = [match.group() for match in matches]
    previous_end = 0
    for index, match in enumerate(matches):
        gap = value[previous_end : match.start()]
        between_numbers = (
            index > 0 and tokens[index - 1] not in "MLCZ" and tokens[index] not in "MLCZ"
        )
        if between_numbers:
            valid_gap = re.fullmatch(r"[ \t\r\n]*(?:,[ \t\r\n]*)?", gap) is not None
            valid_gap = valid_gap and (bool(gap) or tokens[index].startswith(("+", "-", ".")))
        else:
            valid_gap = re.fullmatch(r"[ \t\r\n]*", gap) is not None
        _native_require(valid_gap, "unparsed path content or invalid separator")
        previous_end = match.end()
    _native_require(
        re.fullmatch(r"[ \t\r\n]*", value[previous_end:]) is not None,
        "unparsed path content or trailing separator",
    )
    _native_require(bool(tokens) and tokens[0] == "M", "path must begin with M")
    result: list[str | Decimal] = []
    index = 0
    arity = {"M": 2, "L": 2, "C": 6, "Z": 0}
    while index < len(tokens):
        command = tokens[index]
        _native_require(command in arity, "path command or arity mismatch")
        count = arity[command]
        arguments = tokens[index + 1 : index + 1 + count]
        _native_require(
            len(arguments) == count and not any(item in arity for item in arguments),
            "path command or arity mismatch",
        )
        result.extend([command, *(Decimal(item) for item in arguments)])
        index += 1 + count
    return result


def _native_styles(value: Any, kind: str) -> list[dict[str, Any]]:
    _native_require(isinstance(value, list), "style list required")
    result = []
    for row in value:
        _native_require(isinstance(row, dict), "style object required")
        # The pinned Plugin API exposes absent optional fields as null, and exposes
        # the stored equal-sided stroke widths as strokeWidthType="simple".
        item = {key: val for key, val in row.items() if val is not None}
        if kind == "strokes" and "strokeWidthType" not in item:
            _native_require(
                "strokeWidth" in item
                and all(
                    _native_equal(item.get("strokeWidth" + side), item["strokeWidth"])
                    for side in ("Top", "Right", "Bottom", "Left")
                ),
                "missing simple stroke-width representation",
            )
            item["strokeWidthType"] = "simple"
        result.append(item)
    return result


def _native_geometry(shape: dict[str, Any], expected: dict[str, Any], *, path: bool) -> None:
    keys = ("x", "y", "width", "height")
    values = [expected[key] for key in keys]
    _native_require(
        all(type(value) in (int, float) and math.isfinite(value) for value in values),
        "finite geometry required",
    )
    x, y, width, height = values
    _native_require(width >= 0 and height >= 0, "negative geometry extent")
    _native_require(
        _native_equal(
            shape["selrect"],
            {
                **dict(zip(keys, values, strict=True)),
                "x1": x,
                "y1": y,
                "x2": x + width,
                "y2": y + height,
            },
        )
        and _native_equal(
            shape["points"],
            [
                {"x": x, "y": y},
                {"x": x + width, "y": y},
                {"x": x + width, "y": y + height},
                {"x": x, "y": y + height},
            ],
        )
        and all(_native_equal(shape[key], None if path else expected[key]) for key in keys),
        "geometry differs from recorded state",
    )
    identity = {"a": 1, "b": 0, "c": 0, "d": 1, "e": 0, "f": 0}
    _native_require(
        _native_equal(shape["transform"], identity)
        and _native_equal(shape["transformInverse"], identity)
        and _native_equal(shape["rotation"], 0)
        and shape["flipX"] is None
        and shape["flipY"] is None,
        "unexpected transform in the restored reference scene",
    )


def _native_state(path: Path) -> tuple[dict[str, Any], bytes]:
    _native_require(
        not path.is_symlink() and path.is_file() and path.stat().st_size <= 2 * 1024 * 1024,
        "missing or unbounded recorded state",
    )
    data = path.read_bytes()
    return _native_json(data), data


def _native_snapshot(output: Path, number: int, phase: str, scenario: str) -> tuple[dict, bytes]:
    state, data = _native_state(output / f"context-{number}-{phase}.json")
    _native_require(
        state.get("schema_version") == "0.1.0"
        and state.get("condition_id") == "penpot-app"
        and state.get("scenario_id") == scenario
        and state.get("attempt_id") == f"native-{scenario}"
        and state.get("experiment_id") == "pelican-cycling-context/0.1"
        and state.get("media_stage") == "static-2d",
        "state context identity mismatch",
    )
    ids = state.get("shape_ids")
    shapes = state.get("shapes")
    uuid = r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}"
    _native_require(
        isinstance(ids, list)
        and 1 <= len(ids) <= 1024
        and all(isinstance(item, str) and re.fullmatch(uuid, item) for item in ids)
        and len(set(ids)) == len(ids)
        and isinstance(shapes, list)
        and all(isinstance(shape, dict) for shape in shapes)
        and [shape.get("id") for shape in shapes] == ids,
        "state shape identities are missing, duplicated or reordered",
    )
    identity = [state.get(key) for key in ("file_id", "page_id", "board_id", "frame_id")]
    _native_require(
        all(isinstance(item, str) and re.fullmatch(uuid, item) for item in identity)
        and len(set(identity)) == 4
        and state["frame_id"] in ids
        and not set(identity[:3]).intersection(ids)
        and "00000000-0000-0000-0000-000000000000" not in [*identity, *ids],
        "state file/page/board/frame identities are invalid",
    )
    return state, data


def _native_document(
    native: zipfile.ZipFile, state: dict[str, Any], expected_ids: set[str]
) -> dict[str, Any]:
    """Bind a one-file, one-page fixture to its exact editable v3 object inventory."""
    names = set(native.namelist())

    def read(name: str) -> dict[str, Any]:
        _native_require(name in names, "required editable member is missing")
        _native_require(
            native.getinfo(name).file_size <= 2 * 1024 * 1024, "JSON size outside bound"
        )
        return _native_json(native.read(name))

    file_id, page_id = state["file_id"], state["page_id"]
    prefix = f"files/{file_id}/pages/{page_id}/"
    _native_require(
        {name for name in names if re.fullmatch(r"files/[^/]+\.json", name)}
        == {f"files/{file_id}.json"}
        and {name for name in names if re.fullmatch(r"files/[^/]+/pages/[^/]+\.json", name)}
        == {prefix[:-1] + ".json"}
        and {name for name in names if "/pages/" in name and name != prefix[:-1] + ".json"}
        == {prefix + shape_id + ".json" for shape_id in expected_ids},
        "editable file/page/shape member inventory differs from the state",
    )
    manifest, file = read("manifest.json"), read(f"files/{file_id}.json")
    page = read(prefix[:-1] + ".json")
    _native_require(
        manifest.get("type") == "penpot/export-files"
        and type(manifest.get("version")) is int
        and manifest.get("version") == 1
        and manifest.get("generatedBy") == "penpot/2.20.0"
        and len(manifest.get("files", [])) == 1
        and manifest["files"][0].get("id") == file_id
        and manifest["files"][0].get("name") == state["attempt_id"]
        and manifest.get("relations") == []
        and file.get("id") == file_id
        and file.get("name") == state["attempt_id"]
        and page.get("id") == page_id,
        "manifest or file/page identity mismatch",
    )
    objects = {shape_id: read(prefix + shape_id + ".json") for shape_id in expected_ids}
    for shape_id, shape in objects.items():
        _native_require(
            shape.get("id") == shape_id and shape.get("pageId") == page_id,
            "object identity differs from its member and page",
        )
    return {"page": page, "objects": objects}


def _native_scene(native: zipfile.ZipFile, state: dict[str, Any]) -> dict[str, Any]:
    """Bind the static reference fixture to its geometry, styles and hierarchy."""
    zero = "00000000-0000-0000-0000-000000000000"
    board_id, frame_id = state["board_id"], state["frame_id"]
    scene = _native_document(native, state, {zero, board_id, *state["shape_ids"]})
    objects = scene["objects"]
    root, board = objects[zero], objects[board_id]
    for shape, children in ((root, [board_id]), (board, state["shape_ids"])):
        _native_require(
            shape.get("type") == "frame"
            and shape.get("parentId") == zero
            and shape.get("frameId") == zero
            and shape.get("shapes") == children,
            "root/board hierarchy or stacking order mismatch",
        )
    _native_require(
        board.get("name") == f"PelicanBench-reference-{state['attempt_id']}"
        and _native_equal(board.get("fills"), [{"fillColor": "#ffffff", "fillOpacity": 1}])
        and board.get("strokes") == []
        and board.get("hideFillOnExport", False) is False,
        "reference board identity or style mismatch",
    )
    _native_geometry(board, {"x": 0, "y": 0, "width": 640, "height": 480}, path=False)
    _native_geometry(root, {"x": 0, "y": 0, "width": 0.01, "height": 0.01}, path=False)
    allowed = {
        "id",
        "name",
        "type",
        "x",
        "y",
        "width",
        "height",
        "selrect",
        "points",
        "transform",
        "transformInverse",
        "rotation",
        "flipX",
        "flipY",
        "parentId",
        "frameId",
        "pageId",
        "fills",
        "strokes",
        "constraintsH",
        "constraintsV",
        "proportion",
        "proportionLock",
    }
    for recorded in state["shapes"]:
        shape = objects[recorded["id"]]
        kind = recorded["type"]
        _native_require(
            kind in ("path", "ellipse")
            and shape.get("type") == {"path": "path", "ellipse": "circle"}[kind]
            and shape.get("name") == recorded["name"]
            and shape.get("parentId") == board_id
            and shape.get("frameId") == board_id
            and set(shape) == (allowed | ({"content"} if kind == "path" else set())),
            "shape type, identity, hierarchy or field set mismatch",
        )
        _native_geometry(shape, recorded, path=kind == "path")
        for style in ("fills", "strokes"):
            _native_require(
                _native_equal(
                    _native_styles(shape[style], style), _native_styles(recorded[style], style)
                ),
                "shape style differs from recorded state",
            )
        if kind == "path":
            _native_require(
                _native_path(shape["content"]) == _native_path(recorded["d"]),
                "path commands or coordinates differ from recorded state",
            )
    _native_require(
        objects[frame_id]["name"] == "bicycle-frame" and objects[frame_id]["type"] == "path",
        "original editable bicycle frame required",
    )
    return scene


def _native_colour_change(before: dict[str, Any]) -> dict[str, Any]:
    _native_require(
        bool(before["strokes"])
        and all(stroke.get("strokeColor") == "#2575c4" for stroke in before["strokes"]),
        "blue starting frame required",
    )
    return {
        **before,
        "strokes": [{**stroke, "strokeColor": "#db3545"} for stroke in before["strokes"]],
    }


@contextmanager
def _native_archive(archive: Path) -> Iterator[zipfile.ZipFile]:
    """Apply the same bounded, non-extracting archive contract to each native fixture."""
    if archive.is_symlink() or not archive.is_file():
        raise ValueError(f"missing native project: {archive.name}")
    _native_require(64 <= archive.stat().st_size <= 16 * 1024 * 1024, "archive size outside bound")
    with zipfile.ZipFile(archive) as native:
        members = native.infolist()
        _native_require(0 < len(members) <= 10_000, "member count outside bound")
        _native_require(
            sum(member.file_size for member in members) <= 64 * 1024 * 1024,
            "expansion outside bound",
        )
        _native_require(
            len(set(native.namelist())) == len(members)
            and all(
                "\\" not in member.filename
                and not set(member.filename.split("/")).intersection({"", ".", ".."})
                for member in members
            ),
            "duplicate or ambiguous member path",
        )
        _native_require(native.testzip() is None, "failed its CRC check")
        yield native


def verify_native_exports(output: Path) -> list[dict[str, Any]]:
    """Verify bounded ZIP integrity and editable scene/state correspondence without extraction."""
    results: list[dict[str, Any]] = []
    scenarios = json.loads((HERE / "runtime.json").read_text())["scenario_ids"]
    _native_require(
        len(scenarios) == 4 and len(set(scenarios)) == 4, "four distinct contexts required"
    )
    for number, scenario in enumerate(scenarios, 1):
        observations = []
        for phase in ("initial", "final"):
            archive = output / f"context-{number}-{phase}.penpot"
            with _native_archive(archive) as native:
                members = native.infolist()
                try:
                    state, state_bytes = _native_snapshot(output, number, phase, scenario)
                    scene = _native_scene(native, state)
                except (KeyError, TypeError, IndexError) as error:
                    raise ValueError("native project malformed semantic record") from error
                observations.append((state, scene))
            results.append(
                {
                    "path": archive.name,
                    "bytes": archive.stat().st_size,
                    "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
                    "members": len(members),
                    "crc_verified": True,
                    "extracted": False,
                    "semantic_verification": {
                        "contract_version": "0.1.0",
                        "state_path": f"context-{number}-{phase}.json",
                        "state_sha256": hashlib.sha256(state_bytes).hexdigest(),
                        "file_id": state["file_id"],
                        "page_id": state["page_id"],
                        "board_id": state["board_id"],
                        "frame_id": state["frame_id"],
                        "shape_count": len(state["shape_ids"]),
                        "identity_geometry_paths_styles_and_hierarchy_verified": True,
                    },
                }
            )
        (initial, first), (final, last) = observations
        _native_require(
            _native_equal(
                {key: value for key, value in initial.items() if key not in {"shapes", "svg"}},
                {key: value for key, value in final.items() if key not in {"shapes", "svg"}},
            )
            and _native_equal(
                final["shapes"],
                [
                    _native_colour_change(shape) if shape["id"] == initial["frame_id"] else shape
                    for shape in initial["shapes"]
                ],
            )
            and _native_equal(last["page"], first["page"])
            and _native_equal(
                last["objects"],
                {
                    key: _native_colour_change(shape) if key == initial["frame_id"] else shape
                    for key, shape in first["objects"].items()
                },
            ),
            "initial/final objects differ beyond the frame-only colour change",
        )
        for record in results[-2:]:
            record["semantic_verification"]["frame_only_colour_change"] = True
    return results


def verify_prototype_export(output: Path) -> dict[str, Any]:
    """Verify the separate timed board-interaction fixture's persistence, never playback."""
    state, initial_bytes = _native_state(output / "prototype-initial.json")
    reopened, reopened_bytes = _native_state(output / "prototype-reopened.json")
    _native_require(_native_equal(state, reopened), "prototype state changed after reopening")
    runtime = json.loads((HERE / "runtime.json").read_text())
    fixed = {
        "schema_version": "0.1.0",
        "condition_id": "penpot-app",
        "attempt_id": "native-prototype-transition",
        "application_version": runtime["application_version"],
        "application_qualified": False,
        "evidence_kind": "reference-fixture",
    }
    _native_require(
        set(state) == set(fixed) | {"file_id", "page_id", "board_ids", "boards"}
        and all(_native_equal(state.get(key), value) for key, value in fixed.items()),
        "prototype state contract mismatch",
    )
    board_ids, boards = state["board_ids"], state["boards"]
    _native_require(
        isinstance(board_ids, list)
        and len(board_ids) == 2
        and isinstance(boards, list)
        and len(boards) == 2,
        "prototype requires exactly two boards",
    )
    identities = [state["file_id"], state["page_id"], *board_ids]
    zero = "00000000-0000-0000-0000-000000000000"
    _native_require(
        all(
            isinstance(item, str)
            and re.fullmatch(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", item)
            and item != zero
            for item in identities
        )
        and len(set(identities)) == 4,
        "prototype file/page/board identities are invalid",
    )
    api_interaction = {
        "trigger": "after-delay",
        "delay": 600,
        "action": {
            "type": "navigate-to",
            "destination": board_ids[1],
            "preserveScrollPosition": False,
            "animation": {"type": "dissolve", "duration": 250, "easing": "linear"},
        },
    }
    stored_interaction = {
        "eventType": "after-delay",
        "actionType": "navigate",
        "destination": board_ids[1],
        "positionRelativeTo": None,
        "preserveScroll": False,
        "delay": 600,
        "animation": {"animationType": "dissolve", "duration": 250, "easing": "linear"},
    }
    archive = output / "prototype.penpot"
    with _native_archive(archive) as native:
        try:
            scene = _native_document(native, state, {zero, *board_ids})
            root = scene["objects"][zero]
            _native_require(
                root.get("type") == "frame"
                and root.get("parentId") == zero
                and root.get("frameId") == zero
                and root.get("shapes") == board_ids
                and root.get("interactions", []) == [],
                "prototype root hierarchy mismatch",
            )
            _native_geometry(root, {"x": 0, "y": 0, "width": 0.01, "height": 0.01}, path=False)
            for index, (name, x, colour) in enumerate(
                (("start", 0, "#2575c4"), ("end", 400, "#db3545"))
            ):
                recorded = boards[index]
                expected = {
                    "id": board_ids[index],
                    "name": f"PelicanBench-prototype-{name}",
                    "type": "board",
                    "x": x,
                    "y": 0,
                    "width": 320,
                    "height": 240,
                    "interactions": [api_interaction] if index == 0 else [],
                }
                _native_require(
                    isinstance(recorded, dict)
                    and set(recorded) == set(expected) | {"fills", "strokes"}
                    and all(
                        _native_equal(recorded.get(key), value) for key, value in expected.items()
                    )
                    and _native_equal(
                        _native_styles(recorded["fills"], "fills"),
                        [{"fillColor": colour, "fillOpacity": 1}],
                    )
                    and recorded["strokes"] == [],
                    "prototype board or interaction differs from the declared fixture",
                )
                shape = scene["objects"][board_ids[index]]
                _native_require(
                    shape.get("type") == "frame"
                    and shape.get("name") == expected["name"]
                    and shape.get("parentId") == zero
                    and shape.get("frameId") == zero
                    and shape.get("shapes") == []
                    and shape.get("hideFillOnExport", False) is False
                    and _native_equal(
                        shape.get("interactions", []),
                        [stored_interaction] if index == 0 else [],
                    ),
                    "prototype native board hierarchy or interaction mismatch",
                )
                _native_geometry(shape, recorded, path=False)
                for style in ("fills", "strokes"):
                    _native_require(
                        _native_equal(
                            _native_styles(shape[style], style),
                            _native_styles(recorded[style], style),
                        ),
                        "prototype native board style differs from recorded state",
                    )
        except (KeyError, TypeError, IndexError, AttributeError) as error:
            raise ValueError("native project malformed prototype record") from error
        members = len(native.infolist())
    return {
        "contract_version": "0.1.0",
        "path": archive.name,
        "bytes": archive.stat().st_size,
        "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
        "members": members,
        "crc_verified": True,
        "extracted": False,
        "file_id": state["file_id"],
        "page_id": state["page_id"],
        "board_ids": board_ids,
        "page": scene["page"],
        "state_sha256": {
            "prototype-initial.json": hashlib.sha256(initial_bytes).hexdigest(),
            "prototype-reopened.json": hashlib.sha256(reopened_bytes).hexdigest(),
        },
        "native_persistence_qualified": True,
        "playback_qualified": False,
        "application_replay_executed": False,
        "independent_reproduction": False,
    }


def finalize_runtime(
    report: dict[str, Any],
    compose: list[str],
    services: Sequence[str],
    *,
    owns_project: bool,
    save_text: Callable[[str, str], None],
    relay: LoopbackRelay | None = None,
) -> None:
    """Attempt teardown and the terminal receipt even when diagnostics fail."""
    native_qualified = report["application_qualified"] is True
    report["application_qualified"] = False
    report["cleanup_required"] = owns_project
    report["cleanup_succeeded"] = False
    report["observation_failures"] = []
    report["observation_failure_count"] = 0
    observations_complete = cleanup_complete = sources_complete = False

    def failed(service: str, operation: str, error: BaseException) -> None:
        # Keep bounded structural diagnostics, never arbitrary command/error bodies.
        report["application_qualified"] = False
        report["observation_failure_count"] += 1
        if len(report["observation_failures"]) < 32:
            record: dict[str, Any] = {
                "service": service,
                "operation": operation,
                "error_type": type(error).__name__,
            }
            if isinstance(error, subprocess.CalledProcessError):
                record["returncode"] = error.returncode
            elif isinstance(error, subprocess.TimeoutExpired):
                record["timeout_seconds"] = error.timeout
            report["observation_failures"].append(record)

    def checked(command: list[str]) -> subprocess.CompletedProcess[str]:
        result = execute(command, timeout=10)
        if result.returncode:
            raise subprocess.CalledProcessError(result.returncode, command)
        return result

    try:
        if relay is not None:
            try:
                relay.close()
                observed = relay.snapshot()
                if observed["byte_limit_exceeded"] or observed["connection_rejections"]:
                    raise ValueError("loopback relay resource budget was exceeded")
            except OBSERVATION_ERRORS as error:
                failed("runtime", "loopback-relay-shutdown", error)
            finally:
                report.setdefault("loopback_transport", {})["relay"] = relay.snapshot()
        for service in services if owns_project else []:
            try:
                logs = checked([*compose, "logs", "--no-color", "--tail", "2000", service])
                save_text(f"container-{service}.log", logs.stdout + logs.stderr)
            except OBSERVATION_ERRORS as error:
                failed(service, "logs", error)
            try:
                containers = checked([*compose, "ps", "--all", "--quiet", service])
                ids = containers.stdout.split()
                if len(ids) > 1 or any(not re.fullmatch(r"[a-f0-9]{12,64}", item) for item in ids):
                    raise ValueError("expected at most one container for this unscaled service")
            except OBSERVATION_ERRORS as error:
                failed(service, "ps", error)
                continue
            for container_id in ids:
                try:
                    result = checked(["docker", "inspect", container_id])
                    container = json.loads(result.stdout)[0]
                    host = container["HostConfig"]
                    if not isinstance(host, dict):
                        raise ValueError("invalid container HostConfig")
                    report["containers"].append(
                        {
                            "service": service,
                            "image": container["Image"],
                            "state": container["State"],
                            "host_limits": {
                                key: host.get(key)
                                for key in (
                                    "Memory",
                                    "NanoCpus",
                                    "PidsLimit",
                                    "CapDrop",
                                    "CapAdd",
                                    "SecurityOpt",
                                    "PortBindings",
                                )
                            },
                        }
                    )
                except OBSERVATION_ERRORS as error:
                    failed(service, "inspect", error)
        observations_complete = True
    finally:
        # Diagnostic subprocesses, parsers and log retention cannot bypass teardown.
        try:
            if owns_project:
                try:
                    cleanup = execute(
                        [*compose, "down", "--volumes", "--remove-orphans", "--timeout", "10"],
                        timeout=90,
                    )
                    report["cleanup_succeeded"] = cleanup.returncode == 0
                    report["cleanup_returncode"] = cleanup.returncode
                    save_text("cleanup.log", cleanup.stdout + cleanup.stderr)
                    if cleanup.returncode:
                        raise subprocess.CalledProcessError(cleanup.returncode, cleanup.args)
                except OBSERVATION_ERRORS as error:
                    failed("runtime", "cleanup", error)
            else:
                report["application_qualified"] = False
            cleanup_complete = True
        finally:
            # Source-inspection errors also cannot suppress the terminal failure receipt.
            report["source_hashes"] = {}
            try:
                for source in (
                    HERE / "runtime.json",
                    HERE / "compose.json",
                    HERE / "run_native.py",
                    HERE / "native.mjs",
                    HERE / "reference.mjs",
                    ROOT / ".github/workflows/penpot-native.yml",
                ):
                    try:
                        report["source_hashes"][str(source.relative_to(ROOT))] = hashlib.sha256(
                            source.read_bytes()
                        ).hexdigest()
                    except OBSERVATION_ERRORS as error:
                        failed("runtime", f"source-hash:{source.name}", error)
                sources_complete = True
            finally:
                report["application_qualified"] = bool(
                    native_qualified
                    and owns_project
                    and report["cleanup_succeeded"]
                    and observations_complete
                    and cleanup_complete
                    and sources_complete
                    and report["observation_failure_count"] == 0
                )
                save_text("runtime-qualification.json", json.dumps(report, indent=2) + "\n")


def main() -> int:
    """Keep failure evidence, remove disposable services and return the observed result."""
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument(
        "--verify-exports",
        type=Path,
        help="read back eight existing projects and states; no application launch",
    )
    mode.add_argument(
        "--verify-prototype-export",
        type=Path,
        help="read back a retained native prototype and its states; no application launch",
    )
    args = parser.parse_args()
    if args.verify_exports is not None:
        print(
            json.dumps(
                {
                    "application_replay_executed": False,
                    "native_exports": verify_native_exports(args.verify_exports),
                },
                indent=2,
            )
        )
        return 0
    if args.verify_prototype_export is not None:
        print(json.dumps(verify_prototype_export(args.verify_prototype_export), indent=2))
        return 0
    output = args.output.resolve()
    if output.exists():
        raise ValueError("use a fresh output directory; qualification never replaces evidence")
    output.mkdir(parents=True, mode=0o700)
    runtime = json.loads((HERE / "runtime.json").read_text())
    compose_config = json.loads((HERE / "compose.json").read_text())
    image_refs = [service["image"] for service in compose_config["services"].values()]
    if set(image_refs) != set(runtime["images"].values()) or len(image_refs) != 6:
        raise ValueError("compose must contain exactly the six declared immutable images")
    report: dict[str, Any] = {
        "schema_version": "0.1.0",
        "qualification_kind": "disposable-actual-application-reference-fixture",
        "application_qualified": False,
        "model_calls": 0,
        "production_deployment": False,
        "independent_reproduction": False,
        "runtime": runtime,
        "source_commit": execute(["git", "rev-parse", "HEAD"]).stdout.strip(),
        "source_tree": execute(["git", "rev-parse", "HEAD^{tree}"]).stdout.strip(),
        "github_run_id": os.environ.get("GITHUB_RUN_ID"),
        "github_run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        "steps": [],
        "images": {},
        "containers": [],
        "failures": [],
    }
    with tempfile.TemporaryDirectory(prefix="pelican-penpot-private-") as temporary:
        private = Path(temporary)
        environment = private / "compose.env"
        private_file = private / "redaction.json"
        values = [secrets.token_urlsafe(64), secrets.token_urlsafe(32)]
        environment.write_text(
            f"PENPOT_QUALIFICATION_SECRET={values[0]}\n"
            f"PENPOT_QUALIFICATION_DB_PASSWORD={values[1]}\n"
        )
        private_file.write_text(json.dumps(values))
        environment.chmod(0o600)
        private_file.chmod(0o600)
        compose = [
            "docker",
            "compose",
            "--project-name",
            PROJECT,
            "--env-file",
            str(environment),
            "--file",
            str(HERE / "compose.json"),
        ]

        def current_secrets() -> list[str]:
            return json.loads(private_file.read_text())

        def save_text(name: str, text: str) -> None:
            clean = redact(text, current_secrets())
            data = clean.encode()
            # Logs are explicitly tail-bounded; scientific action artifacts are not truncated.
            if len(data) > MAX_LOG_BYTES:
                data = b"[LOG PREFIX OMITTED AT 2 MiB RETENTION LIMIT]\n" + data[-MAX_LOG_BYTES:]
            with (output / name).open("xb") as retained:
                retained.write(data)

        def step(
            name: str, command: list[str], timeout: int = 60
        ) -> subprocess.CompletedProcess[str]:
            result = execute(command, timeout=timeout)
            save_text(f"{name}.log", result.stdout + result.stderr)
            report["steps"].append({"name": name, "returncode": result.returncode})
            if result.returncode:
                raise RuntimeError(
                    f"{name} failed with exit code {result.returncode}; see retained log"
                )
            return result

        owns_project = False
        relay = None
        try:
            existing = execute(
                ["docker", "ps", "-aq", "--filter", f"label=com.docker.compose.project={PROJECT}"]
            )
            if existing.returncode or existing.stdout.strip():
                raise RuntimeError("qualification project must be absent before this fresh run")
            owns_project = True
            step("pull", [*compose, "pull"], 600)
            for service, ref in runtime["images"].items():
                result = step(f"image-{service}", ["docker", "image", "inspect", ref])
                image = json.loads(result.stdout)[0]
                if (
                    ref not in image["RepoDigests"]
                    or image["Architecture"] != "amd64"
                    or image["Os"] != "linux"
                ):
                    raise ValueError(f"runtime image/platform mismatch: {service}")
                labels = image["Config"].get("Labels") or {}
                if service in {
                    "penpot-frontend",
                    "penpot-backend",
                    "penpot-mcp",
                    "penpot-exporter",
                }:
                    if (
                        labels.get("org.opencontainers.image.revision")
                        != runtime["upstream_commit"]
                    ):
                        raise ValueError(f"Penpot source revision mismatch: {service}")
                    if labels.get("bundle_version") != runtime["application_version"]:
                        raise ValueError(f"Penpot version mismatch: {service}")
                report["images"][service] = {
                    "reference": ref,
                    "id": image["Id"],
                    "platform": "linux/amd64",
                    "user": image["Config"].get("User"),
                    "labels": labels,
                }
            step("start", [*compose, "up", "--detach", "--no-build", "--pull", "never"], 240)
            network = step(
                "network-isolation", ["docker", "network", "inspect", f"{PROJECT}_qualification"]
            )
            observed_network = json.loads(network.stdout)[0]
            if not observed_network["Internal"]:
                raise ValueError("qualification network must actually be internal")
            frontend = step("frontend-container-id", [*compose, "ps", "--quiet", "penpot-frontend"])
            frontend_id = frontend.stdout.strip()
            if not re.fullmatch(r"[a-f0-9]{64}", frontend_id):
                raise ValueError("expected exactly one full frontend container identity")
            inspected = step("frontend-transport", ["docker", "inspect", frontend_id])
            transport = select_loopback_transport(
                json.loads(inspected.stdout)[0],
                observed_network,
                frontend_id,
                report["images"]["penpot-frontend"]["id"],
            )
            report["loopback_transport"] = transport
            if transport["mode"] == "bounded-host-loopback-relay":
                relay = LoopbackRelay(transport["target_host"])
                relay.start()
            # No proxy, redirect or arbitrary endpoint; the server must become ready on loopback.
            try:
                wait_for_readiness(report)
            except TimeoutError:
                collect_readiness_diagnostics(report, compose, save_text=save_text)
                raise
            finally:
                save_text("readiness.json", json.dumps(report["readiness"], indent=2) + "\n")
            step(
                "native-replay",
                [
                    "timeout",
                    "--signal=TERM",
                    "--kill-after=10s",
                    "1200s",
                    "node",
                    str(HERE / "native.mjs"),
                    str(output),
                    str(private_file),
                ],
                1220,
            )
            native_receipt = json.loads((output / "native-qualification.json").read_text())
            if (
                not native_receipt.get("application_qualified")
                or len(native_receipt.get("scenarios", [])) != 4
                or not all(
                    item.get("passed") is True and item.get("status") == "passed"
                    for item in native_receipt["scenarios"]
                )
            ):
                raise ValueError("the actual four-context trajectory did not qualify")
            report["native_exports"] = verify_native_exports(output)
            prototype = native_receipt.get("prototype_interaction")
            if (
                not isinstance(prototype, dict)
                or prototype.get("api_persistence_qualified") is not True
            ):
                raise ValueError(
                    "the actual prototype interaction did not persist through reopening"
                )
            report["prototype_interaction"] = verify_prototype_export(output)
            report["native_receipt_sha256"] = hashlib.sha256(
                (output / "native-qualification.json").read_bytes()
            ).hexdigest()
            report["application_qualified"] = True
        except (
            OSError,
            ValueError,
            RuntimeError,
            subprocess.SubprocessError,
            zipfile.BadZipFile,
        ) as error:
            report["failures"].append(redact(str(error), current_secrets()))
        finally:
            finalize_runtime(
                report,
                compose,
                list(runtime["images"]),
                owns_project=owns_project,
                save_text=save_text,
                relay=relay,
            )
    print(
        json.dumps(
            {
                "application_qualified": report["application_qualified"],
                "readiness": report.get("readiness"),
                "readiness_diagnostics": report.get("readiness_diagnostics", []),
                "loopback_transport": report.get("loopback_transport"),
                "failures": report["failures"],
                "cleanup_succeeded": report["cleanup_succeeded"],
            },
            sort_keys=True,
        )
    )
    print(
        f"Penpot native qualification: {'passed' if report['application_qualified'] else 'failed'}"
    )
    return 0 if report["application_qualified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
