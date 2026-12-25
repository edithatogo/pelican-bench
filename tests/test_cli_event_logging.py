from __future__ import annotations

import hashlib
import io
import json
import logging
import os
import stat
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from textwrap import dedent
from typing import Annotated
from uuid import UUID

import pytest
import typer
from typer.testing import CliRunner

from pelicanbench import __version__, event_logging
from pelicanbench.application import app, cli_options
from pelicanbench.cli import app as benchmark_app
from pelicanbench.event_logging import (
    EventLogError,
    EventLogFormat,
    EventLoggingGroup,
    RetentionPolicy,
    retain_event_logs,
    summarize_event_logs,
)

runner = CliRunner()
SECRET = "synthetic-private-prompt-token-participant-97b4"


@pytest.fixture
def tiny_app() -> typer.Typer:
    result = typer.Typer(cls=EventLoggingGroup, no_args_is_help=True)
    result.callback()(cli_options)

    @result.command("work")
    def work(payload: Annotated[str, typer.Option()] = "result") -> None:
        typer.echo(json.dumps({"payload": payload}, sort_keys=True))

    @result.command("fault")
    def fault(mode: Annotated[str, typer.Option()], payload: str = SECRET) -> None:
        if mode == "usage":
            raise typer.BadParameter(payload)
        if mode == "exit-zero":
            raise typer.Exit(0)
        if mode == "exit-seven":
            raise typer.Exit(7)
        if mode == "system-zero":
            raise SystemExit(0)
        if mode == "system-none":
            raise SystemExit(None)
        if mode == "system-text":
            raise SystemExit(payload)
        if mode == "abort":
            raise typer.Abort()
        if mode == "keyboard":
            raise KeyboardInterrupt(payload)
        if mode == "eof":
            raise EOFError(payload)
        raise RuntimeError(payload)

    return result


@pytest.fixture
def log_directory(tmp_path: Path) -> Path:
    return tmp_path.resolve() / "events"


def _console_events(stderr: str) -> list[dict]:
    return [json.loads(line) for line in stderr.splitlines() if line.startswith('{"command":')]


def _log_files(directory: Path) -> list[Path]:
    return sorted(directory.glob("event-*.jsonl"))


def _write_run(tiny_app: typer.Typer, directory: Path, *, max_files: int = 100) -> Path:
    previous = set(_log_files(directory))
    result = runner.invoke(
        tiny_app,
        [
            "--event-log-directory",
            str(directory),
            "--event-log-max-files",
            str(max_files),
            "work",
        ],
    )
    assert result.exit_code == 0, result.exception
    assert result.stderr == ""
    return (set(_log_files(directory)) - previous).pop()


def test_json_events_exclude_inputs_and_preserve_stdout(
    tiny_app: typer.Typer, log_directory: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", SECRET)
    baseline = runner.invoke(tiny_app, ["work", "--payload", SECRET])
    logged = runner.invoke(
        tiny_app,
        [
            "--event-log-format",
            "json",
            "--event-log-directory",
            str(log_directory),
            "work",
            "--payload",
            SECRET,
        ],
    )
    assert baseline.exit_code == logged.exit_code == 0
    assert baseline.stdout == logged.stdout
    assert baseline.stderr == ""
    events = _console_events(logged.stderr)
    assert len(events) == 2
    assert [event["event"] for event in events] == ["cli.started", "cli.completed"]
    assert events[0]["command"] == "dispatch"
    assert events[1]["command"] == "work"
    assert events[1]["exit_code"] == 0
    assert events[1]["duration_ms"] >= 0
    assert events[0]["run_id"] == events[1]["run_id"]
    assert UUID(events[0]["run_id"]).version == 4
    for event in events:
        assert set(event) == {
            "schema_version",
            "timestamp",
            "severity",
            "event",
            "component",
            "run_id",
            "command",
            "exit_code",
            "duration_ms",
            "error_code",
        }
        assert event["component"] == "pelicanbench.cli"
        assert datetime.fromisoformat(event["timestamp"]).tzinfo == UTC
    assert SECRET not in logged.stderr
    log = _log_files(log_directory)[0]
    assert log.read_text() == logged.stderr
    assert stat.S_IMODE(log.stat().st_mode) == 0o600
    assert stat.S_IMODE(log_directory.stat().st_mode) == 0o700
    assert summarize_event_logs(log_directory)["completed_dispatches"] == 1


@pytest.mark.parametrize(
    ("mode", "code", "event", "error_code"),
    [
        ("usage", 2, "cli.failed", "usage_error"),
        ("unexpected", 1, "cli.failed", "unhandled_error"),
        ("exit-zero", 0, "cli.completed", None),
        ("exit-seven", 7, "cli.failed", "command_exit"),
        ("system-zero", 0, "cli.completed", None),
        ("system-none", 0, "cli.completed", None),
        ("system-text", 1, "cli.failed", "command_exit"),
        ("abort", 1, "cli.aborted", "interrupted"),
        ("keyboard", 130, "cli.aborted", "interrupted"),
        ("eof", 1, "cli.aborted", "interrupted"),
    ],
)
def test_errors_keep_exit_codes_without_exception_text(
    tiny_app: typer.Typer,
    log_directory: Path,
    mode: str,
    code: int,
    event: str,
    error_code: str | None,
) -> None:
    baseline = runner.invoke(tiny_app, ["fault", "--mode", mode])
    result = runner.invoke(
        tiny_app,
        ["--event-log-directory", str(log_directory), "fault", "--mode", mode],
    )
    assert result.exit_code == baseline.exit_code == code
    assert result.stdout == baseline.stdout
    assert result.stderr == baseline.stderr
    content = _log_files(log_directory)[0].read_text()
    assert SECRET not in content
    terminal = json.loads(content.splitlines()[1])
    assert terminal["event"] == event
    assert terminal["error_code"] == error_code
    assert terminal["exit_code"] == code
    assert terminal["command"] == "fault"
    assert summarize_event_logs(log_directory)["log_count"] == 1


def test_unknown_command_and_missing_parameter_are_safe(tiny_app: typer.Typer) -> None:
    for args, command in [([SECRET], "unresolved"), (["fault"], "fault")]:
        result = runner.invoke(tiny_app, ["--event-log-format", "json", *args])
        events = _console_events(result.stderr)
        assert result.exit_code == 2
        assert events[-1]["command"] == command
        assert events[-1]["error_code"] == "usage_error"
        assert SECRET not in json.dumps(events)


@pytest.mark.parametrize("code", [None, True, 0, 7, -1, 256, 257, 2**100, -(2**100)])
def test_numeric_exit_records_match_actual_posix_process_status(code: object) -> None:
    result = subprocess.run(
        [sys.executable, "-c", f"raise SystemExit({code!r})"],
        capture_output=True,
        check=False,
        timeout=10,
    )
    assert event_logging._failure_status(SystemExit(code))[0] == result.returncode


def test_help_and_version_have_explicit_dispatch_semantics(log_directory: Path) -> None:
    for flag in ["--help", "--version"]:
        result = runner.invoke(
            app, ["--event-log-directory", str(log_directory), "--event-log-format", "json", flag]
        )
        assert result.exit_code == 0
        assert result.stderr == ""
        assert not log_directory.exists()
        if flag == "--version":
            assert result.stdout == f"pelicanbench {__version__}\n"
    result = runner.invoke(app, ["--event-log-format", "json", "run-fixture", "--help"])
    assert result.exit_code == 0
    assert _console_events(result.stderr)[-1]["event"] == "cli.completed"
    assert not log_directory.exists()


@pytest.mark.parametrize(
    "options",
    [
        ["--event-log-format", "invalid"],
        ["--event-log-max-files", "0"],
        ["--event-log-retention-days", "366"],
    ],
)
def test_invalid_controls_fail_before_command_or_directory_work(
    tiny_app: typer.Typer, log_directory: Path, options: list[str]
) -> None:
    result = runner.invoke(
        tiny_app, ["--event-log-directory", str(log_directory), *options, "work"]
    )
    assert result.exit_code == 2
    assert result.stdout == ""
    assert not log_directory.exists()


def test_text_format_and_handler_isolation(tiny_app: typer.Typer) -> None:
    registered = logging.getLogger("pelicanbench.cli")
    captured = io.StringIO()
    handler = logging.StreamHandler(captured)
    previous = (registered.handlers[:], registered.level, registered.propagate)
    registered.addHandler(handler)
    root_state = (logging.getLogger().handlers[:], logging.getLogger().level)
    try:
        run_ids = set()
        for output_format in ["text", "json", "json"]:
            result = runner.invoke(tiny_app, ["--event-log-format", output_format, "work"])
            assert result.exit_code == 0
            assert len(result.stderr.splitlines()) == 2
            if output_format == "text":
                assert "INFO pelicanbench.cli cli.started run=" in result.stderr
                assert "command=work exit=0 duration_ms=" in result.stderr
            else:
                run_ids.add(_console_events(result.stderr)[0]["run_id"])
        assert len(run_ids) == 2
        assert captured.getvalue() == ""
        assert registered.handlers == [*previous[0], handler]
        assert (registered.level, registered.propagate) == previous[1:]
        assert (logging.getLogger().handlers, logging.getLogger().level) == root_state
    finally:
        registered.removeHandler(handler)
        handler.close()


def test_formatter_ignores_logrecord_message_exceptions_and_extra(tiny_app: typer.Typer) -> None:
    result = runner.invoke(tiny_app, ["--event-log-format", "json", "work"])
    event = _console_events(result.stderr)[0]
    record = logging.LogRecord("private", logging.ERROR, SECRET, 1, SECRET, (), None)
    record.cli_event = {**event, "source_payload": SECRET}
    record.token = SECRET
    record.exc_text = SECRET
    serialized = event_logging._EventFormatter(EventLogFormat.JSON).format(record)
    assert json.loads(serialized) == event
    assert SECRET not in serialized


def test_stream_failure_does_not_print_untrusted_io_error(tiny_app: typer.Typer) -> None:
    class BrokenStream(io.StringIO):
        def write(self, value: str) -> int:
            raise OSError(SECRET)

    result = runner.invoke(tiny_app, ["--event-log-format", "json", "work"])
    record = logging.LogRecord("private", logging.INFO, "", 1, "cli.started", (), None)
    record.cli_event = _console_events(result.stderr)[0]
    handler = event_logging._EventStreamHandler(BrokenStream(), EventLogFormat.JSON)
    with pytest.raises(EventLogError, match="console stream is unavailable") as raised:
        handler.emit(record)
    assert SECRET not in str(raised.value)
    handler.close()


def test_count_age_retention_and_idempotent_dry_run(
    tiny_app: typer.Typer, log_directory: Path
) -> None:
    first = _write_run(tiny_app, log_directory, max_files=2)
    second = _write_run(tiny_app, log_directory, max_files=2)
    third = _write_run(tiny_app, log_directory, max_files=2)
    assert not first.exists()
    assert set(_log_files(log_directory)) == {second, third}
    old = time.time_ns() - 8 * 86_400 * 10**9
    os.utime(second, ns=(old, old))
    policy = RetentionPolicy(days=7, max_files=2)
    preview = retain_event_logs(log_directory, policy)
    assert preview["eligible_for_deletion"] == 1
    assert preview["files_after"] == 2
    assert second.exists()
    applied = retain_event_logs(log_directory, policy, apply=True)
    assert applied["files_after"] == 1
    assert not second.exists()
    assert third.exists()
    assert retain_event_logs(log_directory, policy, apply=True)["eligible_for_deletion"] == 0
    old = time.time_ns() - 8 * 86_400 * 10**9
    os.utime(third, ns=(old, old))
    latest = _write_run(tiny_app, log_directory, max_files=2)
    assert _log_files(log_directory) == [latest]


def test_failed_retention_resumes_without_rewriting_surviving_logs(
    tiny_app: typer.Typer, log_directory: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    first, second, latest = [_write_run(tiny_app, log_directory) for _ in range(3)]
    now = time.time_ns()
    for index, path in enumerate((first, second, latest)):
        modified = now - (2 - index) * 1_000_000_000
        os.utime(path, ns=(modified, modified))
    original = {path: path.read_bytes() for path in (second, latest)}
    policy = RetentionPolicy(days=7, max_files=1)
    unlink = event_logging.os.unlink

    def fail_second_deletion(name: str, *, dir_fd: int | None = None) -> None:
        if name == second.name:
            raise OSError(SECRET)
        unlink(name, dir_fd=dir_fd)

    with monkeypatch.context() as patcher:
        patcher.setattr(event_logging.os, "unlink", fail_second_deletion)
        with pytest.raises(EventLogError, match="storage operation failed") as raised:
            retain_event_logs(log_directory, policy, apply=True)

    assert SECRET not in str(raised.value)
    assert not first.exists()
    assert set(_log_files(log_directory)) == {second, latest}
    assert {path: path.read_bytes() for path in original} == original
    assert not (log_directory / ".pelicanbench-event-log.lock").exists()
    assert summarize_event_logs(log_directory)["log_count"] == 2

    resumed = retain_event_logs(log_directory, policy, apply=True)
    assert resumed["eligible_for_deletion"] == 1
    assert resumed["files_after"] == 1
    assert _log_files(log_directory) == [latest]
    assert latest.read_bytes() == original[latest]
    assert retain_event_logs(log_directory, policy, apply=True)["eligible_for_deletion"] == 0
    assert latest.read_bytes() == original[latest]


def test_summary_and_retention_commands_consume_real_log_pairs(
    tiny_app: typer.Typer, log_directory: Path
) -> None:
    _write_run(tiny_app, log_directory)
    runner.invoke(
        tiny_app, ["--event-log-directory", str(log_directory), "fault", "--mode", "usage"]
    )
    runner.invoke(
        tiny_app, ["--event-log-directory", str(log_directory), "fault", "--mode", "abort"]
    )
    result = runner.invoke(app, ["event-log-summary", "--directory", str(log_directory)])
    assert result.exit_code == 0
    summary = json.loads(result.stdout)
    assert summary["log_count"] == 3
    assert (
        summary["completed_dispatches"]
        == summary["failed_dispatches"]
        == summary["aborted_dispatches"]
        == 1
    )
    assert SECRET not in result.output
    for suffix, expected_count in [([], 3), (["--apply"], 1)]:
        result = runner.invoke(
            app,
            ["event-log-retain", "--directory", str(log_directory), "--max-files", "1", *suffix],
        )
        assert result.exit_code == 0
        assert json.loads(result.stdout)["files_after"] == expected_count
        assert len(_log_files(log_directory)) == expected_count


@pytest.mark.parametrize("kind", ["symlink", "ancestor-symlink", "public", "file", "unmanaged"])
def test_unsafe_directories_fail_before_work(
    tiny_app: typer.Typer, log_directory: Path, kind: str
) -> None:
    target = log_directory.with_name("target")
    if kind in {"symlink", "ancestor-symlink"}:
        target.mkdir(mode=0o700)
        log_directory.symlink_to(target, target_is_directory=True)
        requested = log_directory / "child" if kind == "ancestor-symlink" else log_directory
    elif kind == "file":
        log_directory.write_text(SECRET)
        requested = log_directory
    else:
        log_directory.mkdir(mode=0o700)
        if kind == "public":
            log_directory.chmod(0o755)
        else:
            (log_directory / "source-record.json").write_text(SECRET)
        requested = log_directory
    result = runner.invoke(tiny_app, ["--event-log-directory", str(requested), "work"])
    assert result.exit_code == 1
    assert result.stdout == ""
    assert SECRET not in result.stderr
    if target.exists():
        assert list(target.iterdir()) == []


@pytest.mark.parametrize("kind", ["symlink", "hardlink", "public", "directory", "fifo"])
def test_unsafe_managed_files_are_not_read_or_deleted(
    tiny_app: typer.Typer, log_directory: Path, kind: str
) -> None:
    log = _write_run(tiny_app, log_directory)
    outside = log_directory.with_name("outside.jsonl")
    if kind == "hardlink":
        outside.hardlink_to(log)
    elif kind == "public":
        log.chmod(0o644)
    else:
        log.unlink()
        if kind == "symlink":
            outside.write_text(SECRET)
            log.symlink_to(outside)
        elif kind == "directory":
            log.mkdir(mode=0o700)
        else:
            os.mkfifo(log, mode=0o600)
    with pytest.raises(EventLogError):
        retain_event_logs(log_directory, RetentionPolicy(), apply=True)
    assert log.exists()
    if kind == "symlink":
        assert outside.read_text() == SECRET


@pytest.mark.parametrize(
    "corruption",
    [
        "extra-field",
        "array",
        "boolean-version",
        "timestamp",
        "component",
        "run-id",
        "command",
        "event",
        "severity",
        "boolean-exit",
        "duration",
        "error-list",
        "duplicate",
        "one-line",
        "non-json",
        "non-utf8",
        "deep-json",
        "oversized",
        "reversed",
    ],
)
def test_malformed_event_files_fail_closed_without_echoing_records(
    tiny_app: typer.Typer, log_directory: Path, corruption: str
) -> None:
    log = _write_run(tiny_app, log_directory)
    records = [json.loads(line) for line in log.read_text().splitlines()]
    if corruption == "extra-field":
        records[0]["source"] = SECRET
    elif corruption == "array":
        records[0] = [SECRET]
    elif corruption == "boolean-version":
        records[0]["schema_version"] = True
    elif corruption == "timestamp":
        records[0]["timestamp"] = SECRET
    elif corruption == "component":
        records[0]["component"] = SECRET
    elif corruption == "run-id":
        records[0]["run_id"] = SECRET
    elif corruption == "command":
        records[1]["command"] = SECRET + "\n"
    elif corruption == "event":
        records[1]["event"] = SECRET
    elif corruption == "severity":
        records[1]["severity"] = "WARNING"
    elif corruption == "boolean-exit":
        records[1]["exit_code"] = True
    elif corruption == "duration":
        records[1]["duration_ms"] = -1
    elif corruption == "error-list":
        records[1].update(event="cli.failed", severity="ERROR", exit_code=1, error_code=[SECRET])
    elif corruption == "reversed":
        records.reverse()
    content = ("\n".join(json.dumps(record) for record in records) + "\n").encode()
    if corruption == "duplicate":
        content = content.replace(
            b'"schema_version": 1', b'"schema_version": 1, "schema_version": 1'
        )
    elif corruption == "one-line":
        content = content.splitlines()[0] + b"\n"
    elif corruption == "non-json":
        content = (SECRET + "\n" + SECRET + "\n").encode()
    elif corruption == "non-utf8":
        content = b"\xff\n\xff\n"
    elif corruption == "deep-json":
        content = b"[" * 1500 + b"]" * 1500 + b"\n" + content.splitlines()[1] + b"\n"
    elif corruption == "oversized":
        content = SECRET.encode() * 1000
    log.write_bytes(content)
    for command in ["event-log-summary", "event-log-retain"]:
        result = runner.invoke(app, [command, "--directory", str(log_directory)])
        assert result.exit_code == 1, (corruption, result.exception)
        assert isinstance(result.exception, SystemExit)
        assert result.stdout == ""
        assert SECRET not in result.stderr
    assert log.read_bytes() == content
    assert not (log_directory / ".pelicanbench-event-log.lock").exists()


def test_concurrent_consumer_refuses_active_writer_without_deleting(
    tiny_app: typer.Typer, log_directory: Path, root: Path
) -> None:
    log = _write_run(tiny_app, log_directory)
    original = log.read_bytes()
    with event_logging._locked_directory(log_directory):
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "pelicanbench.application",
                "event-log-retain",
                "--directory",
                str(log_directory),
                "--apply",
            ],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        assert result.returncode == 1
        assert "busy or has an unreconciled writer lock" in result.stderr
        assert result.stdout == ""
        assert log.read_bytes() == original
        assert (log_directory / ".pelicanbench-event-log.lock").exists()
    assert summarize_event_logs(log_directory)["log_count"] == 1


def test_uuid_collision_never_overwrites_existing_run(
    tiny_app: typer.Typer, log_directory: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fixed = UUID("12345678-1234-4234-8234-123456789abc")
    monkeypatch.setattr(event_logging, "uuid4", lambda: fixed)
    log = _write_run(tiny_app, log_directory, max_files=1)
    original = log.read_bytes()
    result = runner.invoke(tiny_app, ["--event-log-directory", str(log_directory), "work"])
    assert result.exit_code == 1
    assert json.loads(result.stdout)["payload"] == "result"
    assert log.read_bytes() == original
    assert _log_files(log_directory) == [log]


def test_failed_persistence_keeps_prior_logs_and_reports_safe_failure(
    tiny_app: typer.Typer, log_directory: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    previous = _write_run(tiny_app, log_directory)
    original = previous.read_bytes()

    def fail_sync(descriptor: int) -> None:
        raise OSError(SECRET)

    monkeypatch.setattr(event_logging.os, "fsync", fail_sync)
    result = runner.invoke(
        tiny_app,
        ["--event-log-directory", str(log_directory), "--event-log-max-files", "1", "work"],
    )
    assert result.exit_code == 1
    assert result.stdout != ""
    assert SECRET not in result.stderr
    assert "event log storage operation failed" in result.stderr
    assert previous.read_bytes() == original
    assert _log_files(log_directory) == [previous]
    assert not (log_directory / ".pelicanbench-event-log.lock").exists()


def test_logging_and_diagnostic_failure_preserve_command_failure(
    tiny_app: typer.Typer, log_directory: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail_sync(descriptor: int) -> None:
        raise OSError(SECRET)

    def fail_diagnostic(*args: object, **kwargs: object) -> None:
        raise OSError(SECRET)

    monkeypatch.setattr(event_logging.os, "fsync", fail_sync)
    monkeypatch.setattr(event_logging, "echo", fail_diagnostic)
    result = runner.invoke(
        tiny_app,
        ["--event-log-directory", str(log_directory), "fault", "--mode", "exit-seven"],
    )
    assert result.exit_code == 7
    assert isinstance(result.exception, SystemExit)
    assert SECRET not in result.output
    assert _log_files(log_directory) == []


@pytest.mark.parametrize("mode", ["typer-zero", "system-zero", "system-none"])
def test_explicit_success_exit_fails_process_when_requested_log_cannot_persist(
    mode: str, log_directory: Path, root: Path
) -> None:
    probe = dedent(
        """
        import sys
        import typer
        from pelicanbench import event_logging
        from pelicanbench.application import cli_options

        mode, directory = sys.argv[1:]
        probe_app = typer.Typer(cls=event_logging.EventLoggingGroup)
        probe_app.callback()(cli_options)

        @probe_app.command()
        def work():
            typer.echo("work-completed")
            if mode == "typer-zero":
                raise typer.Exit(0)
            if mode == "system-zero":
                raise SystemExit(0)
            raise SystemExit(None)

        def fail_sync(descriptor):
            raise OSError("private-storage-detail")

        event_logging.os.fsync = fail_sync
        probe_app(args=["--event-log-format", "json", "--event-log-directory", directory, "work"])
        """
    )
    result = subprocess.run(
        [sys.executable, "-c", probe, mode, str(log_directory)],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 1
    assert result.stdout == "work-completed\n"
    assert "event log storage operation failed" in result.stderr
    assert "private-storage-detail" not in result.stderr
    terminal = _console_events(result.stderr)[-1]
    assert terminal["event"] == "cli.completed"
    assert terminal["exit_code"] == 0
    assert list(log_directory.iterdir()) == []


@pytest.mark.parametrize(
    "policy", [{"days": 0}, {"days": 366}, {"max_files": 0}, {"max_files": 1001}]
)
def test_retention_policy_rejects_out_of_bounds_values(policy: dict[str, int]) -> None:
    with pytest.raises(EventLogError):
        RetentionPolicy(**policy)


def test_wrapper_preserves_frozen_registry_and_command_output(root: Path) -> None:
    frozen = json.loads((root / "benchmark/protocol/v1-study-lock.json").read_text())
    record = next(item for item in frozen["files"] if item["path"] == "src/pelicanbench/cli.py")
    assert (
        "sha256:" + hashlib.sha256((root / record["path"]).read_bytes()).hexdigest()
        == record["sha256"]
    )
    assert app.registered_commands is not benchmark_app.registered_commands
    assert (
        app.registered_commands[: len(benchmark_app.registered_commands)]
        == benchmark_app.registered_commands
    )
    assert {item.name for item in benchmark_app.registered_commands}.isdisjoint(
        {"event-log-summary", "event-log-retain"}
    )
    args = ["plan-model-qualification", "--root", str(root)]
    original = runner.invoke(benchmark_app, args)
    result = runner.invoke(app, ["--event-log-format", "json", *args])
    assert original.exit_code == result.exit_code == 0
    assert original.stdout == result.stdout
    assert len(_console_events(result.stderr)) == 2
