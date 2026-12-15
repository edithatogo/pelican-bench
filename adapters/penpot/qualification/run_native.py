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
from collections.abc import Callable, Sequence
from contextlib import suppress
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


def verify_native_exports(output: Path) -> list[dict[str, Any]]:
    """Validate CRCs of the bounded v3 project archives without extracting any member."""
    results: list[dict[str, Any]] = []
    for number in range(1, 5):
        for phase in ("initial", "final"):
            archive = output / f"context-{number}-{phase}.penpot"
            if archive.is_symlink() or not archive.is_file():
                raise ValueError(f"missing native project: {archive.name}")
            with zipfile.ZipFile(archive) as native:
                members = native.infolist()
                if not members or len(members) > 10_000:
                    raise ValueError("native project member count outside bound")
                if sum(member.file_size for member in members) > 64 * 1024 * 1024:
                    raise ValueError("native project expansion outside bound")
                if native.testzip() is not None:
                    raise ValueError("native project failed its CRC check")
            results.append(
                {
                    "path": archive.name,
                    "bytes": archive.stat().st_size,
                    "sha256": hashlib.sha256(archive.read_bytes()).hexdigest(),
                    "members": len(members),
                    "crc_verified": True,
                    "extracted": False,
                }
            )
    return results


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
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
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
