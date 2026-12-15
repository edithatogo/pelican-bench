"""Non-live native-qualification boundaries; never substitute these for a real replay."""

import importlib.util
import json
import shutil
import subprocess
import threading
import urllib.error
import zipfile
from contextlib import nullcontext
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.contract
ROOT = Path(__file__).resolve().parents[2]
QUALIFICATION = ROOT / "adapters/penpot/qualification"


def load_runner():
    spec = importlib.util.spec_from_file_location(
        "penpot_native_runner", QUALIFICATION / "run_native.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_penpot_native_boundaries():
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node unavailable; non-live native qualification contract not executed")
    result = subprocess.run(
        [
            node,
            "--test",
            "--test-reporter=tap",
            str(Path(__file__).with_name("penpot_native_contract.mjs")),
        ],
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "# fail 0" in result.stdout


def test_penpot_stack_is_pinned_internal_and_without_host_files_or_unbounded_services():
    runtime = json.loads((QUALIFICATION / "runtime.json").read_text())
    compose = json.loads((QUALIFICATION / "compose.json").read_text())
    assert compose["networks"] == {"qualification": {"internal": True}}
    assert len(compose["services"]) == 6
    for name, service in compose["services"].items():
        assert service["image"] == runtime["images"][name]
        assert "@sha256:" in service["image"]
        assert service["platform"] == "linux/amd64"
        assert service["restart"] == "no"
        assert service["networks"] == ["qualification"]
        assert service["cap_drop"] == ["ALL"]
        assert service["security_opt"] == ["no-new-privileges:true"]
        assert service["mem_limit"] and 0 < service["cpus"] <= 2
        assert service["pids_limit"] == 256
        assert not service.get("privileged")
        for volume in service.get("volumes", []):
            assert volume.split(":")[0] in {"assets", "database"}
        assert service.get("ports", []) == (
            ["127.0.0.1:9001:8080"] if name == "penpot-frontend" else []
        )
    mcp = compose["services"]["penpot-mcp"]["environment"]
    frontend = compose["services"]["penpot-frontend"]["environment"]
    # Without the upstream air-gapped mode, Nginx resolves external proxy hosts
    # at startup even when the frontend font/template UI features are disabled.
    # The first actual hosted replay failed at precisely that boundary.
    assert "enable-air-gapped-conf" in frontend["PENPOT_FLAGS"].split()
    assert mcp["PENPOT_MCP_REMOTE_MODE"] == "true"
    assert mcp["PENPOT_MCP_DEVENV"] == "false"
    assert mcp["PENPOT_MCP_REPL_ENABLE"] == "false"
    assert runtime["model_calls"] == 0


def test_native_archive_verification_requires_all_eight_complete_before_after_projects(tmp_path):
    runner = load_runner()
    with pytest.raises(ValueError, match="missing native project"):
        runner.verify_native_exports(tmp_path)
    for number in range(1, 5):
        for phase in ("initial", "final"):
            with zipfile.ZipFile(tmp_path / f"context-{number}-{phase}.penpot", "w") as archive:
                archive.writestr("contract-only.json", '{"fixture":"not application evidence"}')
    records = runner.verify_native_exports(tmp_path)
    assert len(records) == 8
    assert all(item["crc_verified"] and not item["extracted"] for item in records)
    (tmp_path / "context-4-final.penpot").write_bytes(b"not a project")
    with pytest.raises(zipfile.BadZipFile):
        runner.verify_native_exports(tmp_path)


def test_runtime_log_redaction_covers_disposable_values_and_protocol_auth_fields():
    secret = "ephemeral-" + "c" * 32
    runner = load_runner()
    text = f"password={secret} /mcp/ws?userToken={secret}&session=fixture Authorization: Bearer {secret}"
    clean = runner.redact(text, [secret])
    assert secret not in clean
    assert "[REDACTED]" in clean


@pytest.mark.parametrize(
    "failure",
    [
        "none",
        "logs-timeout",
        "ps-oserror",
        "inspect-invalid-json",
        "inspect-incomplete",
        "log-write-error",
    ],
)
def test_diagnostics_cannot_skip_teardown_or_terminal_receipt(tmp_path, monkeypatch, failure):
    runner = load_runner()
    history = []
    services = ["penpot-backend", "penpot-mcp"]

    def fake_execute(command, *, timeout=60):
        history.append(("command", list(command)))
        if "logs" in command and command[-1] == services[0] and failure == "logs-timeout":
            raise subprocess.TimeoutExpired(command, timeout, output=b"unretained-private-output")
        if "ps" in command:
            if command[-1] == services[0] and failure == "ps-oserror":
                raise OSError("diagnostic command unavailable")
            return subprocess.CompletedProcess(
                command, 0, ("a" if command[-1] == services[0] else "b") * 64, ""
            )
        if command[:2] == ["docker", "inspect"]:
            if command[-1] == "a" * 64:
                if failure == "inspect-invalid-json":
                    return subprocess.CompletedProcess(command, 0, "invalid JSON", "")
                if failure == "inspect-incomplete":
                    return subprocess.CompletedProcess(command, 0, "[{}]", "")
            return subprocess.CompletedProcess(
                command, 0, json.dumps([{"HostConfig": {}, "Image": "fixture", "State": {}}]), ""
            )
        return subprocess.CompletedProcess(command, 0, "fixture diagnostic\n", "")

    def save(name, text):
        history.append(("write", name))
        if name == f"container-{services[0]}.log" and failure == "log-write-error":
            raise OSError("log destination unavailable")
        (tmp_path / name).write_text(text)

    monkeypatch.setattr(runner, "execute", fake_execute)
    report = {"application_qualified": True, "containers": []}
    runner.finalize_runtime(
        report, ["docker", "compose"], services, owns_project=True, save_text=save
    )
    retained = json.loads((tmp_path / "runtime-qualification.json").read_text())
    down = [
        index
        for index, (kind, value) in enumerate(history)
        if kind == "command" and "down" in value
    ]
    assert len(down) == 1
    assert down[0] < history.index(("write", "runtime-qualification.json"))
    assert retained["cleanup_succeeded"] is True
    assert retained["application_qualified"] is (failure == "none")
    assert retained["observation_failure_count"] == (0 if failure == "none" else 1)
    if failure != "none":
        assert retained["observation_failures"][0]["service"] == services[0]
    assert any(item["service"] == services[1] for item in retained["containers"])
    assert "unretained-private-output" not in json.dumps(retained)


@pytest.mark.parametrize("failure", ["timeout", "nonzero"])
def test_cleanup_failure_still_retains_a_terminal_failure_receipt(tmp_path, monkeypatch, failure):
    runner = load_runner()
    history = []

    def fake_execute(command, *, timeout=60):
        history.append(command)
        assert "down" in command
        if failure == "timeout":
            raise subprocess.TimeoutExpired(command, timeout)
        return subprocess.CompletedProcess(command, 1, "", "fixture cleanup failed")

    monkeypatch.setattr(runner, "execute", fake_execute)
    report = {"application_qualified": True, "containers": []}
    runner.finalize_runtime(
        report,
        ["docker", "compose"],
        [],
        owns_project=True,
        save_text=lambda name, text: (tmp_path / name).write_text(text),
    )
    retained = json.loads((tmp_path / "runtime-qualification.json").read_text())
    assert len(history) == 1
    assert retained["cleanup_succeeded"] is False
    assert retained["application_qualified"] is False
    assert retained["observation_failures"][0]["operation"] == "cleanup"
    if failure == "nonzero":
        assert retained["cleanup_returncode"] == 1
        assert "fixture cleanup failed" in (tmp_path / "cleanup.log").read_text()


def test_unowned_project_is_not_inspected_or_removed(tmp_path, monkeypatch):
    runner = load_runner()

    def no_commands(*args, **kwargs):
        pytest.fail("an existing unowned project must never be inspected or removed")

    monkeypatch.setattr(runner, "execute", no_commands)
    report = {"application_qualified": False, "containers": []}
    runner.finalize_runtime(
        report,
        ["docker", "compose"],
        ["penpot-backend"],
        owns_project=False,
        save_text=lambda name, text: (tmp_path / name).write_text(text),
    )
    retained = json.loads((tmp_path / "runtime-qualification.json").read_text())
    assert retained["cleanup_required"] is False
    assert retained["application_qualified"] is False


def test_readiness_rejects_redirect_without_contacting_the_second_origin():
    runner = load_runner()
    reached_destination = []

    class Destination(BaseHTTPRequestHandler):
        def do_GET(self):
            reached_destination.append(self.path)
            self.send_response(200)
            self.end_headers()

        def log_message(self, format: str, *args: object) -> None:
            pass

    with HTTPServer(("127.0.0.1", 0), Destination) as destination:

        class Redirect(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(302)
                self.send_header("Location", f"http://127.0.0.1:{destination.server_port}/escaped")
                self.end_headers()

            def log_message(self, format: str, *args: object) -> None:
                pass

        with HTTPServer(("127.0.0.1", 0), Redirect) as origin:
            servers = [origin, destination]
            threads = [
                threading.Thread(
                    target=server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True
                )
                for server in servers
            ]
            for thread in threads:
                thread.start()
            try:
                with pytest.raises(urllib.error.HTTPError) as error:
                    runner.readiness_opener().open(
                        f"http://127.0.0.1:{origin.server_port}/readyz", timeout=2
                    )
                assert error.value.code == 302
                error.value.close()
                assert reached_destination == []
            finally:
                for server in servers:
                    server.shutdown()
                for thread in threads:
                    thread.join(timeout=2)


def test_readiness_records_transport_and_http_failures_before_fixed_origin_success(monkeypatch):
    runner = load_runner()
    now = [0.0]
    calls = []
    outcomes = [
        urllib.error.URLError(ConnectionRefusedError(111, "unretained-private-detail")),
        503,
        200,
    ]

    class Probe:
        def open(self, url, *, timeout):
            calls.append((url, timeout))
            outcome = outcomes.pop(0)
            if isinstance(outcome, BaseException):
                raise outcome
            if outcome == 503:
                raise urllib.error.HTTPError(url, outcome, "Unavailable", {}, None)
            return nullcontext(SimpleNamespace(status=outcome))

    monkeypatch.setattr(runner, "readiness_opener", Probe)
    monkeypatch.setenv("HTTP_PROXY", "http://private-proxy.invalid/unretained-private-detail")
    report = {}
    runner.wait_for_readiness(
        report, clock=lambda: now[0], pause=lambda seconds: now.__setitem__(0, now[0] + seconds)
    )
    observed = report["readiness"]
    assert calls == [("http://127.0.0.1:9001/readyz", 3)] * 3
    assert observed["ready"] is True
    assert observed["attempts"] == 3
    assert observed["proxy_policy"] == "disabled"
    assert observed["redirect_policy"] == "reject"
    assert "HTTP_PROXY" in observed["proxy_environment_present"]
    assert observed["observations"][0]["reason_type"] == "ConnectionRefusedError"
    assert observed["observations"][0]["errno"] == 111
    assert [item.get("http_status") for item in observed["observations"]] == [None, 503, 200]
    assert "unretained-private-detail" not in json.dumps(report)


@pytest.mark.parametrize("status", [202, 302, 503])
def test_readiness_diagnostics_are_bounded_and_never_accept_other_statuses(monkeypatch, status):
    runner = load_runner()
    now = [0.0]

    class Probe:
        def open(self, url, *, timeout):
            if status >= 300:
                raise urllib.error.HTTPError(url, status, "Unavailable", {}, None)
            return nullcontext(SimpleNamespace(status=status))

    monkeypatch.setattr(runner, "readiness_opener", Probe)
    report = {}
    with pytest.raises(TimeoutError, match="did not become ready"):
        runner.wait_for_readiness(
            report,
            maximum_seconds=30,
            clock=lambda: now[0],
            pause=lambda seconds: now.__setitem__(0, now[0] + seconds),
        )
    observed = report["readiness"]
    assert observed["ready"] is False
    assert observed["attempts"] > 12
    assert len(observed["observations"]) == 12
    assert {item["http_status"] for item in observed["observations"]} == {status}


@pytest.mark.parametrize("failed_probe", [False, True])
def test_timeout_probes_use_only_fixed_internal_destinations_and_retain_failures(
    monkeypatch, failed_probe
):
    runner = load_runner()
    commands = []
    saved = {}

    def execute(command, *, timeout):
        commands.append((command, timeout))
        if "port" in command:
            return subprocess.CompletedProcess(command, 0, "127.0.0.1:9001\n", "")
        if failed_probe and len(commands) == 2:
            raise subprocess.TimeoutExpired(command, timeout, output="unretained-private-detail")
        return subprocess.CompletedProcess(command, 0, "HTTP/1.1 200 OK\r\n", "")

    monkeypatch.setattr(runner, "execute", execute)
    report = {}
    runner.collect_readiness_diagnostics(
        report, ["docker", "compose"], save_text=lambda name, text: saved.__setitem__(name, text)
    )
    assert len(commands) == 3
    assert commands[0] == (["docker", "compose", "port", "penpot-frontend", "8080"], 10)
    for (command, timeout), destination in zip(
        commands[1:], ("127.0.0.1/8080", "penpot-backend/6060"), strict=True
    ):
        assert command[:-1] == [
            "docker",
            "compose",
            "exec",
            "-T",
            "penpot-frontend",
            "/bin/bash",
            "--noprofile",
            "--norc",
            "-c",
        ]
        assert command[-1].startswith(f"exec 3<>/dev/tcp/{destination} || exit 1; ")
        assert command[-1].count("/dev/tcp/") == 1
        assert "'GET /readyz HTTP/1.1'" in command[-1]
        assert "'Connection: close'" in command[-1]
        assert "read -r -t 3 -n 1024 status" in command[-1]
        assert timeout == 10
    assert len(report["readiness_diagnostics"]) == 3
    assert report["readiness_diagnostics"][-1]["http_status"] == 200
    if failed_probe:
        assert report["readiness_diagnostics"][1]["error_type"] == "TimeoutExpired"
    assert "unretained-private-detail" not in json.dumps(report)
    assert "unretained-private-detail" not in json.dumps(saved)
