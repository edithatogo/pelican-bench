# CLI event logging and local retention

The installed `pelicanbench` command provides opt-in operational events through
`pelicanbench.application:app`. The default remains silent about operational
events. Existing commands keep their arguments, result stdout and benchmark
artifacts. The wrapper copies the command registrations from the frozen
`pelicanbench.cli` application into a separate registry; the frozen module and
`python -m pelicanbench.cli` remain unchanged. The operational module can also be
run with `python -m pelicanbench.application`.

This implements the applicable logging contract in the central
[product metadata standard, section 6](https://github.com/edithatogo/repository-standards/blob/157e069251cab0eeb1aa1a894bcc8e5d40ecfe9e/docs/repository-product-metadata-standard.md).
It uses Python's logging facade at the application boundary, with an unregistered
logger and private handlers. Importing the modules or running the application
does not configure the root logger or route unrelated library records into these
events. The integration uses the actual Typer 0.27 exception/context types;
Typer's bundled Click implementation differs from the separately installed
Click package. Dependency upgrades must preserve the tested dispatch behavior.

## Use

Select local text or JSON events with a global option before the command:

```bash
uv run --locked pelicanbench --event-log-format text run-fixture --output artifacts/fixture
uv run --locked pelicanbench --event-log-format json run-fixture --output artifacts/fixture
uv run --locked pelicanbench --version
```

Events go to stderr; command results continue to go to their existing streams.
Some benchmark commands already write diagnostic text or manifests to stderr.
Those messages retain their existing behavior, so combined stderr is not a
JSONL-only stream and is not a payload-free export. Use the dedicated file sink
when a consumer requires isolated, strictly validated JSONL event records.

Choose a dedicated, private directory whose canonical path contains no symlinks.
The application can create its final directory component with mode 0700 when
the parent exists. For example, with an ordinary nonsymlink home directory:

```bash
install -d -m 700 "$HOME/.local/state/pelicanbench-events"
uv run --locked pelicanbench \
  --event-log-directory "$HOME/.local/state/pelicanbench-events" \
  --event-log-retention-days 7 \
  --event-log-max-files 100 \
  run-fixture --output artifacts/fixture
uv run --locked pelicanbench event-log-summary \
  --directory "$HOME/.local/state/pelicanbench-events"
```

The directory option enables file logging independently of console logging.
Files are named `event-<random-run-id>.jsonl` and created with mode 0600. The
directory sink requires a POSIX filesystem supporting directory-relative file
operations. Text and JSON console events do not require this filesystem sink.
On systems where a temporary-directory path is a symlink, choose its canonical
target explicitly; the application does not silently follow it.

## Event contract, version 1

Each dispatch produces a `cli.started` event followed by one terminal event.
Only these fields are serialized:

| Field | Meaning |
| --- | --- |
| `schema_version` | Integer 1. |
| `timestamp` | UTC wall time in canonical ISO 8601 form, with milliseconds and `Z`. |
| `severity` | `INFO`, `ERROR` or `WARNING`, derived from the event kind. |
| `event` | `cli.started`, `cli.completed`, `cli.failed` or `cli.aborted`. |
| `component` | Fixed `pelicanbench.cli`. |
| `run_id` | A fresh random UUID for this operational dispatch; never a study or participant identifier. |
| `command` | `dispatch` at start; an exact registered command name at termination, or fixed `unresolved`. |
| `exit_code` | Null at start; the underlying dispatch's normalized POSIX process status, 0–255, at termination. |
| `duration_ms` | Null at start; elapsed monotonic-clock milliseconds at termination. |
| `error_code` | Null on success; one fixed classification on failure. |

Usage errors use `usage_error`; explicit exits use `command_exit`; unexpected
exceptions use `unhandled_error`; interruption uses `interrupted`. `SystemExit`
without a value is success. Integer exits follow the actual POSIX process status,
including negative/large integers and CPython's overflow fallback; textual exits
have status 1. The pinned Typer runtime exits 130 for keyboard interruption and 1
for explicit abort or end-of-input. The application preserves these command exit
semantics rather than substituting its own exception messages.

Arguments, option values, input/output paths, source prompts, sealed tasks,
payloads, participant details, environment values, tokens, arbitrary log-record
extras, tracebacks and exception text are never included. Unknown command names
are not echoed into events. The allowlist excludes information by construction;
it is not a best-effort replacement of secret-shaped strings. Existing command
diagnostics outside this event channel retain their existing disclosure scope.

These are dispatch records. A completed dispatch does not prove a benchmark
passed or that an external action was accepted. Root `--help` and eager
`--version` exit before logging setup and create no directory. Subcommand help
occurs during dispatch and produces a successful pair without executing its
command body. Global option parse errors also precede logging setup. The
in-process Typer test runner can expose a raw large/negative exit integer, while
the event's `exit_code` describes the corresponding POSIX process status.
The completed event can reach the console before a requested file write fails.
In that case its dispatch outcome remains success, while the overall application
returns failure because logging did not complete. Consumers must also check the
application's process exit status.

Timing, timestamps and random correlation identifiers belong only to the
operational channel. They do not enter deterministic benchmark manifests,
scores or content-addressed identities. The duration is a local diagnostic,
not a qualified performance regression measurement.

## Retention and consumer

After a successful file write, the store retains at most 100 files by default
and removes files older than seven days. Configurable bounds are 1–1000 files
and 1–365 days. Age is measured from filesystem modification time; count
eviction removes the oldest modification times first, with filename as the
stable tie-breaker. Each file is limited to 4096 bytes and exactly two valid
records. The maximum supported retained payload is therefore 4,096,000 bytes,
excluding filesystem metadata. A write temporarily creates one additional file
before removing eligible older files, so a failed write does not first discard
the previous diagnostic history.

Retention runs on writes, not in the background. An idle store can exceed its age
policy until the next write or explicit retention run. Preview and apply the
same policy with:

```bash
uv run --locked pelicanbench event-log-retain \
  --directory "$HOME/.local/state/pelicanbench-events" \
  --retention-days 7 --max-files 100
uv run --locked pelicanbench event-log-retain \
  --directory "$HOME/.local/state/pelicanbench-events" \
  --retention-days 7 --max-files 100 --apply
```

The preview reports eligibility without deleting files. Applying it is
idempotent. `event-log-summary` is the actual local consumer: it validates every
retained pair and returns only total counts, completed/failed/aborted dispatch
counts, and total recorded duration. It does not return command input, run IDs,
paths or per-record fields. If that command also logs its own dispatch into the
same store, its summary describes the inventory before its own terminal write.

Readers, retention and writes acquire the same exclusive directory lock. A
concurrent operation fails clearly instead of racing deletion or reading a
partial write. The store rejects shared permissions, foreign ownership,
symlinks, hardlinks, nonregular files, unmanaged entries, duplicate JSON fields,
unknown fields, oversized records and invalid lifecycle pairs. All retained
files must validate before retention deletes anything. The lock applies to
cooperating processes; it is not a security boundary against another process
running as the same user.

The file sink persists its pair after the command terminates. A killed process
can leave no pair, a partial file, or an unreconciled writer lock. The next
operation fails closed on invalid data or a remaining lock; it does not steal
the lock or automatically delete evidence of an interrupted write. An operator
must confirm that no writer remains and reconcile the private store before
removing a stale lock. This is bounded local diagnostic storage, without an
authenticated audit trail, crash-recovery protocol, backup or off-host retention
guarantee.

Storage is checked before command dispatch. A later I/O or lock failure can
still occur after the command has produced its result or external effect. A
successful command then returns failure with a safe logging diagnostic; an
already failing command keeps its original failure status. Check the command's
outputs before repeating work. A failed deletion can leave the store above its
requested count until the problem is reconciled; only successful writes and
retention applications establish the local bound.

## Evidence boundary

`tests/test_cli_event_logging.py` exercises actual CLI dispatch, byte-identical
legacy result output, privacy exclusions, help/version behavior, process exit
status, malformed records, filesystem attacks, count/age retention, concurrent
writer refusal and failure recovery. These are local fixture checks.

The central [archetype contract](https://github.com/edithatogo/repository-standards/blob/157e069251cab0eeb1aa1a894bcc8e5d40ecfe9e/profiles/archetype-profiles.json)
also requires observed workflow freshness, queue/dependency latency, repair time
and verified artifact retention. This implementation does not establish those
operational observations, sustained maintenance reliability, hosted artifact
retention, a release qualification or T20 P2/P3 completion. No scheduler, remote
log service, metrics endpoint or trace exporter is commissioned by this change.
