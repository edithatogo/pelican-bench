#!/usr/bin/env python3
"""Run and remove the pinned, disposable, no-model Penpot qualification stack."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import secrets
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from collections.abc import Callable, Sequence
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
    curl = [
        *compose,
        "exec",
        "-T",
        "penpot-frontend",
        "curl",
        "--disable",
        "--silent",
        "--show-error",
        "--connect-timeout",
        "2",
        "--max-time",
        "3",
        "--max-filesize",
        "1024",
        "--noproxy",
        "*",
        "--proxy",
        "",
        "--proto",
        "=http",
        "--max-redirs",
        "0",
        "--write-out",
        "\nHTTP_STATUS:%{http_code}\n",
    ]
    probes = (
        ("published-port", [*compose, "port", "penpot-frontend", "8080"]),
        ("frontend-loopback-health", [*curl, "http://127.0.0.1:8080/readyz"]),
        ("backend-internal-health", [*curl, "http://penpot-backend:6060/readyz"]),
    )
    for name, command in probes:
        record: dict[str, Any] = {"name": name}
        records.append(record)
        try:
            result = execute(command, timeout=10)
            record["returncode"] = result.returncode
            match = re.search(r"HTTP_STATUS:([0-9]{3})\s*$", result.stdout)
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
            if not json.loads(network.stdout)[0]["Internal"]:
                raise ValueError("qualification network must actually be internal")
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
            )
    print(
        json.dumps(
            {
                "application_qualified": report["application_qualified"],
                "readiness": report.get("readiness"),
                "readiness_diagnostics": report.get("readiness_diagnostics", []),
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
