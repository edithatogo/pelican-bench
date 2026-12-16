# Bounded local test feedback

Issue [#168](https://github.com/edithatogo/pelican-bench/issues/168) qualifies a
small developer feedback loop. It does not replace the full harness, any required
CI check, coverage threshold, mutation campaign or scientific acceptance gate.
T20 remains E2, with P2 partial and P3 planned.

## Use the profile

From the repository root, with the approved bootstrap in
[getting started](getting-started.md):

```bash
uv sync --locked --extra dev --group feedback --python 3.14
uv run --locked --extra dev --group feedback python scripts/local_test_feedback.py \
  --mode baseline --output artifacts/feedback-baseline.json
uv run --locked --extra dev --group feedback python scripts/local_test_feedback.py \
  --mode select --output artifacts/feedback-first.json
# Edit Python code, then request another local observation.
uv run --locked --extra dev --group feedback python scripts/local_test_feedback.py \
  --mode select --output artifacts/feedback-next.json
```

Use a fresh output path for each command. `baseline` runs ordinary serial pytest
without testmon. The first `select` learns the dependency map; later selections
run affected tests. `--mode rebuild` explicitly replaces the map and executes
all tests in this profile. A changed binding automatically performs the same
rebuild. An interrupted process may leave the `running` lock in
`.pytest_cache/pelican-feedback/`; confirm that the process has stopped before
removing that lock and rebuilding. No cache is shared with CI or uploaded.

The fixed scope is these existing files:

- `tests/test_svg_scoring.py`
- `tests/test_metamorphic.py`
- `tests/unit/test_svg_namespace_audit.py`
- `tests/unit/test_canvas_atomicity.py`

This scope includes public fixture rendering, scorer invariants, malicious-input
rejection, the separate namespace diagnostic and atomic canvas actions. It is
not the entire unit suite. General subprocess, Git-history, external-service,
clock-sensitive and Python-file-as-data tests need separate qualification before
expanding the profile. There is no arbitrary pytest-argument passthrough.

## What the receipt means

The receipt records the requested and actual modes, exact local source digest,
Git revision/tags, Python and installed-package identities, native Cairo version,
cache binding, actual pytest collection/selection/execution counts, setup/call/
teardown outcomes and elapsed time. Test IDs have bounded readable excerpts and
full SHA-256 identities, so large synthetic parameter values do not inflate the
receipt. `profile_seconds` includes validation and fingerprinting after Python
startup; `pytest_seconds` measures the inner pytest call. Comparative experiments
also measure the complete subprocess externally.

A warm run may skip entire files before collecting their items. Its current
collection count therefore differs from the ordinary baseline inventory. An
all-deselected successful pytest exit is reported as `no-changed-tests`, with
zero executed tests and `full_suite_pass: false`. A partial successful selection
is `selected-tests-passed`. Neither outcome establishes current full-suite health.
A failed or interrupted run, including an ordinary baseline, invalidates the
previous success receipt. The next selection must rebuild.

The cache binds file inventory, all non-Python repository resources, conftest and
profile bytes, Python/dependency identities, Git commit/tags and the environment
inputs used by this bounded profile. Those include Python/native-library paths,
Cairo controls, source epoch, Hypothesis profile, locale/timezone and numerical
thread settings. Executor session identifiers are excluded. Python body changes
are tracked by testmon. Commits and installed-version changes deliberately rebuild;
selection is primarily useful inside an uncommitted edit loop. A source change
during the run fails the observation. Corrupt, missing or changed database bytes
cannot reuse a success receipt. Rebuild after native library/font changes or other
external inputs outside this declared boundary; local selection is advisory.

## Compatibility and tool decisions

The only new local dependency group is `feedback`, containing **pytest-testmon 2.4.2**.
It does not extend the published package extras or optional deployment closures.
Its [released source](https://github.com/tarpas/pytest-testmon/tree/57db0b54de91dea60ad21945ab8e4d2b7815df82)
admits the current Python 3.14, pytest 9 and Coverage 7 runtime. Actual execution
must accompany this metadata claim. The dependency is included in the existing
security audit; it is not activated by default pytest configuration.

The helper disables automatic third-party plugin loading and explicitly loads
Hypothesis, timeout and, when requested, testmon. This keeps pytest serial and
avoids simultaneous coverage tracers, xdist, random-order or second-selector
interactions. Existing CI still runs its complete normal plugin configuration.
Do not pass `-k`, `-m`, `--lf`, node IDs, debugger/coverage options or the optional
paid `--tmnet` backend. Testmon can disable selection for these selectors;
`--testmon-singleprocess` disables subprocess tracking and does not mean serial
pytest. The helper checks actual selection/collection activation before tests.
See [upstream local usage](https://testmon.org/).

[Coverage 7.15.4](https://coverage.readthedocs.io/en/7.15.4/config.html#run-core)
already defaults to sysmon on supported Python 3.14 configurations. Testmon and
Gremlins require per-test contexts and use the C tracer; their measurements must
remain separate from the ordinary ctrace/sysmon comparison. No core is forced
into the canonical harness.

Scalene, pytest-benchmark and pytest-gremlins are evaluated in disposable tool
environments, not added to the default runtime or CI. CPU-only sampling does not
qualify memory/GPU behavior. A benchmark's five timing rounds do not establish a
performance budget. Mutation survivors must be inspected even if pytest exits
successfully. The existing native and witnessed source-mutation gates remain.

VCR.py is excluded: this scope uses public local fixtures and has no replay-safe
external HTTP requirement. The existing scripted loopback service remains the
contract-test transport. No requests, credentials or restricted responses were
recorded. Freezegun is excluded: real monotonic clocks are needed for these
measurements; existing explicit dates and `SOURCE_DATE_EPOCH` cover their
respective deterministic fixtures. No global clock freezing is introduced.
pytest-picked is excluded because a second selector adds no demonstrated value.
No import-structure change is proposed without the import/sampling evidence.

## Qualification and remaining boundaries

The [selection qualification](evidence/test-feedback-2026-12-16/selection-summary.json)
passed 21 executions and all 84 assertions against the final helper and locked
dependencies. Three ordered repetitions gave these complete subprocess times:

| Mode | Median | Range | Collected / executed |
| --- | --- | --- | --- |
| Ordinary serial baseline | 2.937 s | 2.246–4.630 s | 42 / 42 |
| Dependency-map rebuild | 3.907 s | 3.347–4.003 s | 42 / 42 |
| Unchanged warm selection | 1.859 s | 1.775–1.997 s | 42 / 0; all 42 deselected |

Each invocation used a fresh interpreter with progressively warm filesystem and
private bytecode caches. These are not cold-machine measurements. A benign Python
body change selected 19 tests without rebuilding. An incorrect promotion flag
produced the same two failures in the selected 19 and ordinary 42 tests. Restoring
source forced successful rebuilding after that failure. Actual fixture, lock and
file-inventory changes, their restorations, and a corrupt SQLite cache all rebuilt
successfully. The complete admitted source inventory was restored byte-for-byte.
No unchanged warm run was represented as a test pass.

The [tool comparison](evidence/test-feedback-2026-12-16/tool-comparison.json)
retains actual import-time, Scalene, render and coverage observations. The optional
mutation trial first killed 17 of 19 mutants; two new exact-byte-limit cases
then killed all 19 without changing the namespace diagnostic. Both
[initial](evidence/test-feedback-2026-12-16/gremlins-initial.json) and
[corrected](evidence/test-feedback-2026-12-16/gremlins-boundary-repair.json)
observations remain distinct. The initial Scalene test command produced no
profile despite exit zero; its separately retained separator repair produced a
nonempty profile and passed all 42 tests. No failed attempt was overwritten.

Three runs of each actual coverage core passed the same 42 tests and reported
identical executed/missing line sets (1,082 covered lines). Reported covered
branches differed: CTracer 212, SysMonitor 210. The two differences are arcs
12→13 and 13→14 across Protocol method declarations in `environments.py`.
Within each core, all three reports agreed. SysMonitor's internal self-arcs also
make raw arc-set equality unsuitable as a portable comparison. Cross-core
reported branch equivalence is therefore **not qualified**. Median measured
pytest sessions were 4.462 s and 4.050 s respectively, on this one host; no
canonical core change follows from these timings.

Both public-fixture rendering methods retained five measured rounds and one
warmup with identical render hashes. Median times were 33.280 ms using
`perf_counter` and 37.963 ms using pytest-benchmark. This is a bounded diagnostic,
not an established speed difference or regression budget. Ten actual application
fixture invocations (five ordinary, five sampled) produced identical outputs;
Scalene retained CPU-only application and test profiles. Startup/import logs are
separate from steady-state render timings. No import refactor follows from one
sampled workload.

The [lock comparison](evidence/test-feedback-2026-12-16/lock-comparison.json)
preserves existing package versions. Both auxiliary locks record the new local
group metadata and uv's redundant-edge marker normalization. Their actual locked
[exports](evidence/test-feedback-2026-12-16/export-comparison.json) retain identical
requirements, markers and hashes: 110 OpenEnv and 69 reference-runtime records.
This does not establish execution on Emscripten or every platform.

The [local validation record](evidence/test-feedback-2026-12-16/local-validation.json)
retains three full-harness attempts. The first correctly rejected the stale
renderer receipt after dependency metadata changed. The existing qualifier then
regenerated only the current engineering receipt: both public fixtures matched
and the Inkscape bridge had zero pixel error. All 13 focused contracts passed;
historical T14 evidence and all 61 frozen inputs remained intact.

The second full attempt reported 2,718 passing tests, 58 passing subtests, nine
explicit skips and 92.54% coverage, then exited 137 before later stages. A
controlled numerical-thread retry also exited 137 during tests. Their termination
causes are unestablished. A separate continuation completed repository/rights,
replay, packaging, renderer, static/prose/toolchain and nine mutation-smoke checks,
but the executor reset while proceeding to test taxonomy. These observations are
retained as partial validation, never a complete local harness pass.

After restoring the same Python 3.14.11/Cairo 1.18.4 runtime, the separate
[continuation](evidence/test-feedback-2026-12-16/local-continuation.json) passed
all 11 test taxonomy categories and the existing quality gate. Ruff, formatting,
Ty and Pyright passed; public-API type completeness was 92.5%, above the existing
90% threshold. These completed commands preserve the distinction from an
uninterrupted full-harness run.

Raw trials retain exact source and runtime identities; configured files alone
are not qualification. The issue's linked implementation PR records actual
protected-head and receiving-main acceptance. The complete unchanged hosted
harness, taxonomy, quality and required checks must pass before that reception
is claimed. This work does not amend the frozen r10 workflows, resolve their
separate security hold, authorize model runs or publish a release.
