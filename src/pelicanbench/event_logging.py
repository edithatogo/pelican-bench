"""Opt-in, payload-free CLI events and bounded private local retention.

These operational events are deliberately separate from benchmark manifests.
Importing this module does not register a logger or configure global handlers.
"""

from __future__ import annotations

import json
import logging
import os
import re
import stat
import sys
import time
from collections.abc import Generator
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any, TextIO, cast
from uuid import uuid4

import typer._click as click
from typer import echo
from typer._click.exceptions import Abort, ClickException, Exit
from typer.core import TyperGroup

DEFAULT_RETENTION_DAYS = 7
DEFAULT_MAX_FILES = 100
MAX_FILES = 1000
MAX_LOG_BYTES = 4096
_LOCK_NAME = ".pelicanbench-event-log.lock"
_FILE_NAME = re.compile(r"event-([0-9a-f]{32})\.jsonl\Z")
_COMMAND_NAME = re.compile(r"[a-z][a-z0-9-]{0,63}\Z")
_FIELDS = frozenset(
    {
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
)
_TERMINAL_SEVERITIES = {
    "cli.completed": "INFO",
    "cli.failed": "ERROR",
    "cli.aborted": "WARNING",
}
_ERROR_CODES = {"usage_error", "command_exit", "unhandled_error", "interrupted"}
type EventPayload = dict[str, str | int | None]


class EventLogFormat(StrEnum):
    """Console routing is explicit so existing result streams stay compatible."""

    OFF = "off"
    TEXT = "text"
    JSON = "json"


class EventLogError(ValueError):
    """A safe, implementation-authored logging or retention diagnostic."""


@dataclass(frozen=True)
class RetentionPolicy:
    days: int = DEFAULT_RETENTION_DAYS
    max_files: int = DEFAULT_MAX_FILES

    def __post_init__(self) -> None:
        if type(self.days) is not int or not 1 <= self.days <= 365:
            raise EventLogError("event log retention days must be between 1 and 365")
        if type(self.max_files) is not int or not 1 <= self.max_files <= MAX_FILES:
            raise EventLogError("event log file limit must be between 1 and 1000")


@dataclass(frozen=True)
class _StoredLog:
    name: str
    modified_ns: int
    event: str
    duration_ms: int


def _timestamp() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _json_event(payload: EventPayload) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


class _EventFormatter(logging.Formatter):
    def __init__(self, output_format: EventLogFormat) -> None:
        super().__init__()
        self.output_format = output_format

    def format(self, record: logging.LogRecord) -> str:
        # Ignore record.msg, args, exception data and every non-contract extra.
        payload = cast(EventPayload, record.__dict__["cli_event"])
        safe = {key: payload[key] for key in sorted(_FIELDS)}
        if self.output_format == EventLogFormat.JSON:
            return _json_event(safe)
        detail = ""
        if safe["exit_code"] is not None:
            detail = f" exit={safe['exit_code']} duration_ms={safe['duration_ms']}"
        return (
            f"{safe['timestamp']} {safe['severity']} {safe['component']} "
            f"{safe['event']} run={safe['run_id']} command={safe['command']}{detail}"
        )


class _EventStreamHandler(logging.Handler):
    """A failed sink fails explicitly without logging Python exception text."""

    def __init__(self, stream: TextIO, output_format: EventLogFormat) -> None:
        super().__init__()
        self.stream = stream
        self.setFormatter(_EventFormatter(output_format))

    def emit(self, record: logging.LogRecord) -> None:
        try:
            self.stream.write(self.format(record) + "\n")
            self.stream.flush()
        except (OSError, ValueError):
            raise EventLogError("event log console stream is unavailable") from None


def _open_directory(directory: Path, *, create: bool) -> int:
    if os.name != "posix":
        raise EventLogError("private event log directories require a POSIX filesystem")
    path = directory.absolute()
    descriptor: int | None = None
    try:
        # Reject symlink ancestors as well as a symlink at the final component.
        if path.resolve() != path:
            raise EventLogError("event log directory must not contain symlink or parent traversal")
        if create:
            path.mkdir(mode=0o700, exist_ok=True)
        descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        metadata = os.fstat(descriptor)
        if metadata.st_uid != os.getuid() or stat.S_IMODE(metadata.st_mode) & 0o077:
            raise EventLogError("event log directory must be owner-only and owned by this user")
        return descriptor
    except (OSError, RuntimeError, ValueError) as error:
        if descriptor is not None:
            os.close(descriptor)
        if isinstance(error, EventLogError):
            raise
        raise EventLogError("event log directory is unavailable") from None


@contextmanager
def _locked_directory(directory: Path, *, create: bool = False) -> Generator[int]:
    descriptor = _open_directory(directory, create=create)
    try:
        lock = os.open(
            _LOCK_NAME,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
            0o600,
            dir_fd=descriptor,
        )
    except FileExistsError:
        os.close(descriptor)
        raise EventLogError(
            "event log directory is busy or has an unreconciled writer lock"
        ) from None
    except OSError:
        os.close(descriptor)
        raise EventLogError("event log directory cannot acquire a writer lock") from None
    os.close(lock)
    try:
        yield descriptor
    except OSError:
        raise EventLogError("event log storage operation failed") from None
    finally:
        try:
            os.unlink(_LOCK_NAME, dir_fd=descriptor)
        except OSError:
            raise EventLogError("event log writer lock could not be released") from None
        finally:
            os.close(descriptor)


def _unique_fields(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise EventLogError("event log contains duplicate fields")
        result[key] = value
    return result


def _validate_event(value: object, run_id: str) -> EventPayload:
    if not isinstance(value, dict):
        raise EventLogError("event log contains an invalid record")
    record = cast(dict[str, object], value)
    if (
        frozenset(record) != _FIELDS
        or type(record["schema_version"]) is not int
        or record["schema_version"] != 1
        or record["component"] != "pelicanbench.cli"
        or record["run_id"] != run_id
        or not isinstance(record["command"], str)
        or _COMMAND_NAME.fullmatch(record["command"]) is None
        or not isinstance(record["timestamp"], str)
    ):
        raise EventLogError("event log contains an invalid record")
    try:
        timestamp = datetime.fromisoformat(record["timestamp"])
        if (
            timestamp.tzinfo != UTC
            or timestamp.isoformat(timespec="milliseconds").replace("+00:00", "Z")
            != record["timestamp"]
        ):
            raise ValueError
    except ValueError:
        raise EventLogError("event log contains an invalid timestamp") from None
    event = record["event"]
    if event == "cli.started":
        valid = (
            record["severity"] == "INFO"
            and record["command"] == "dispatch"
            and record["exit_code"] is None
            and record["duration_ms"] is None
            and record["error_code"] is None
        )
    else:
        code = record["exit_code"]
        duration = record["duration_ms"]
        valid = (
            isinstance(event, str)
            and event in _TERMINAL_SEVERITIES
            and record["severity"] == _TERMINAL_SEVERITIES[event]
            and type(code) is int
            and 0 <= code <= 255
            and type(duration) is int
            and 0 <= duration < 2**63
        )
        if event == "cli.completed":
            valid = valid and code == 0 and record["error_code"] is None
        elif event == "cli.aborted":
            valid = valid and code in {1, 130} and record["error_code"] == "interrupted"
        else:
            valid = (
                valid
                and code != 0
                and isinstance(record["error_code"], str)
                and record["error_code"] in _ERROR_CODES
            )
    if not valid:
        raise EventLogError("event log contains an invalid lifecycle state")
    return cast(EventPayload, record)


def _read_log(descriptor: int, name: str, run_id: str) -> _StoredLog:
    source = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=descriptor)
    with os.fdopen(source, "rb") as stream:
        metadata = os.fstat(stream.fileno())
        if (
            not stat.S_ISREG(metadata.st_mode)
            or metadata.st_nlink != 1
            or metadata.st_uid != os.getuid()
            or stat.S_IMODE(metadata.st_mode) & 0o077
            or metadata.st_size > MAX_LOG_BYTES
        ):
            raise EventLogError("event log file is not a private bounded regular file")
        content = stream.read(MAX_LOG_BYTES + 1)
    lines = content.splitlines()
    if len(content) > MAX_LOG_BYTES or len(lines) != 2:
        raise EventLogError("event log must contain exactly two bounded lifecycle records")
    try:
        first = _validate_event(json.loads(lines[0], object_pairs_hook=_unique_fields), run_id)
        last = _validate_event(json.loads(lines[1], object_pairs_hook=_unique_fields), run_id)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise EventLogError("event log is not valid UTF-8 JSONL") from None
    if first["event"] != "cli.started" or last["event"] not in _TERMINAL_SEVERITIES:
        raise EventLogError("event log lifecycle pair is incomplete or out of order")
    return _StoredLog(
        name=name,
        modified_ns=metadata.st_mtime_ns,
        event=last["event"],
        duration_ms=cast(int, last["duration_ms"]),
    )


def _inventory(descriptor: int) -> list[_StoredLog]:
    logs: list[_StoredLog] = []
    with os.scandir(descriptor) as entries:
        for entry in entries:
            if entry.name == _LOCK_NAME:
                continue
            match = _FILE_NAME.fullmatch(entry.name)
            if match is None:
                raise EventLogError("event log directory contains an unmanaged entry")
            if len(logs) >= MAX_FILES:
                raise EventLogError("event log directory exceeds the hard file limit")
            logs.append(_read_log(descriptor, entry.name, match.group(1)))
    return sorted(logs, key=lambda item: (item.modified_ns, item.name))


def _expired_logs(
    logs: list[_StoredLog], policy: RetentionPolicy, *, reserve: int = 0
) -> list[_StoredLog]:
    cutoff = time.time_ns() - policy.days * 86_400 * 1_000_000_000
    expired = [item for item in logs if item.modified_ns < cutoff]
    remaining = [item for item in logs if item.modified_ns >= cutoff]
    excess = max(0, len(remaining) - (policy.max_files - reserve))
    return [*expired, *remaining[:excess]]


def summarize_event_logs(directory: Path) -> dict[str, int]:
    """Consume validated events without returning identifiers or source fields."""
    with _locked_directory(directory) as descriptor:
        logs = _inventory(descriptor)
    return {
        "schema_version": 1,
        "log_count": len(logs),
        "completed_dispatches": sum(item.event == "cli.completed" for item in logs),
        "failed_dispatches": sum(item.event == "cli.failed" for item in logs),
        "aborted_dispatches": sum(item.event == "cli.aborted" for item in logs),
        "total_duration_ms": sum(item.duration_ms for item in logs),
    }


def retain_event_logs(
    directory: Path, policy: RetentionPolicy, *, apply: bool = False
) -> dict[str, int | bool]:
    """Preview, or explicitly apply, the count and age policy to valid logs only."""
    with _locked_directory(directory) as descriptor:
        logs = _inventory(descriptor)
        expired = _expired_logs(logs, policy)
        if apply:
            for item in expired:
                os.unlink(item.name, dir_fd=descriptor)
            os.fsync(descriptor)
    return {
        "schema_version": 1,
        "applied": apply,
        "retention_days": policy.days,
        "max_files": policy.max_files,
        "files_before": len(logs),
        "eligible_for_deletion": len(expired),
        "files_after": len(logs) - len(expired) if apply else len(logs),
    }


def _persist_events(directory: Path, events: list[EventPayload], policy: RetentionPolicy) -> None:
    data = ("\n".join(_json_event(item) for item in events) + "\n").encode("utf-8")
    if len(events) != 2 or len(data) > MAX_LOG_BYTES:
        raise EventLogError("event log exceeds the lifecycle record bound")
    name = f"event-{events[0]['run_id']}.jsonl"
    with _locked_directory(directory) as descriptor:
        logs = _inventory(descriptor)
        expired = _expired_logs(logs, policy, reserve=1)
        source = os.open(
            name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=descriptor
        )
        try:
            with os.fdopen(source, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
        except OSError:
            os.unlink(name, dir_fd=descriptor)
            raise
        for item in expired:
            os.unlink(item.name, dir_fd=descriptor)
        os.fsync(descriptor)


class _EventSession:
    def __init__(
        self, output_format: EventLogFormat, directory: Path | None, policy: RetentionPolicy
    ) -> None:
        self.directory = directory
        self.policy = policy
        self.events: list[EventPayload] = []
        self.run_id = uuid4().hex
        self.started_ns = time.monotonic_ns()
        # A private, unregistered logger cannot inherit, replace or leak handlers.
        self.logger = logging.Logger("pelicanbench.cli", level=logging.INFO)
        self.logger.propagate = False
        handler = (
            logging.NullHandler()
            if output_format == EventLogFormat.OFF
            else _EventStreamHandler(sys.stderr, output_format)
        )
        self.logger.addHandler(handler)
        if directory is not None:
            with _locked_directory(directory, create=True) as descriptor:
                _inventory(descriptor)

    def emit(
        self,
        event: str,
        command: str,
        *,
        exit_code: int | None = None,
        error_code: str | None = None,
    ) -> None:
        severity = _TERMINAL_SEVERITIES.get(event, "INFO")
        payload: EventPayload = {
            "schema_version": 1,
            "timestamp": _timestamp(),
            "severity": severity,
            "event": event,
            "component": "pelicanbench.cli",
            "run_id": self.run_id,
            "command": command,
            "exit_code": exit_code,
            "duration_ms": (
                None
                if exit_code is None
                else max(0, (time.monotonic_ns() - self.started_ns) // 10**6)
            ),
            "error_code": error_code,
        }
        self.events.append(payload)
        self.logger.log(
            logging.getLevelNamesMapping()[severity], event, extra={"cli_event": payload}
        )
        if exit_code is not None and self.directory is not None:
            _persist_events(self.directory, self.events, self.policy)

    def close(self) -> None:
        for handler in self.logger.handlers[:]:
            self.logger.removeHandler(handler)
            handler.close()


def _process_exit_code(raw: object) -> int:
    if raw is None:
        return 0
    if isinstance(raw, int):
        # POSIX process status, including CPython's C-long overflow fallback.
        return raw % 256 if -sys.maxsize - 1 <= raw <= sys.maxsize else 255
    return 1


def _failure_status(error: BaseException) -> tuple[int, str, str | None]:
    if isinstance(error, KeyboardInterrupt):
        return 130, "cli.aborted", "interrupted"
    if isinstance(error, (Abort, EOFError)):
        return 1, "cli.aborted", "interrupted"
    if isinstance(error, (Exit, SystemExit)):
        raw = error.exit_code if isinstance(error, Exit) else error.code
        code = _process_exit_code(raw)
        return (
            code,
            "cli.completed" if code == 0 else "cli.failed",
            None if code == 0 else "command_exit",
        )
    if isinstance(error, ClickException):
        return error.exit_code, "cli.failed", "usage_error"
    return 1, "cli.failed", "unhandled_error"


class EventLoggingGroup(TyperGroup):
    """Instrument dispatch after global option parsing without wrapping payloads."""

    def invoke(self, ctx: click.Context) -> Any:
        output_format = EventLogFormat(ctx.params.get("event_log_format", EventLogFormat.OFF))
        raw_directory = ctx.params.get("event_log_directory")
        directory = Path(raw_directory) if raw_directory is not None else None
        if output_format == EventLogFormat.OFF and directory is None:
            return super().invoke(ctx)
        session: _EventSession | None = None
        try:
            policy = RetentionPolicy(
                days=ctx.params.get("event_log_retention_days", DEFAULT_RETENTION_DAYS),
                max_files=ctx.params.get("event_log_max_files", DEFAULT_MAX_FILES),
            )
            session = _EventSession(output_format, directory, policy)
            session.emit("cli.started", "dispatch")
        except EventLogError as error:
            if session is not None:
                session.close()
            raise ClickException(str(error)) from None

        def safe_command() -> str:
            name = ctx.invoked_subcommand
            return (
                name
                if isinstance(name, str) and name in self.commands and _COMMAND_NAME.fullmatch(name)
                else "unresolved"
            )

        try:
            result = super().invoke(ctx)
        except BaseException as error:
            code, event, error_code = _failure_status(error)
            try:
                session.emit(event, safe_command(), exit_code=code, error_code=error_code)
            except EventLogError as logging_error:
                if code == 0:
                    raise ClickException(str(logging_error)) from None
                # Preserve an existing command failure and its exit semantics.
                with suppress(OSError, ValueError):
                    echo(
                        "Error: CLI event logging also failed; inspect the private log store.",
                        err=True,
                    )
            raise
        else:
            try:
                session.emit("cli.completed", safe_command(), exit_code=0)
            except EventLogError as error:
                raise ClickException(str(error)) from None
            return result
        finally:
            session.close()
