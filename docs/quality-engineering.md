# Quality engineering and constrained-environment verification

PelicanBench uses two complementary quality layers. Repository-native checks run with the
Python standard library and the benchmark's runtime dependencies. Authoritative third-party
checks run in CI when their executables are available. A missing executable is recorded as
`deferred-to-ci`; it is never converted into a passing result.

## Mandatory test taxonomy

Every release candidate executes eleven independently failing lanes:

1. unit tests;
2. integration tests;
3. end-to-end tests;
4. property and invariant tests;
5. mutation sentinels;
6. edge and boundary tests;
7. deterministic simulation tests;
8. consumer-driven contract tests;
9. metamorphic tests;
10. agent tests; and
11. bounded autonomous-agent tests.

`scripts/run_test_matrix.py` gives every lane a bounded execution budget and writes a
machine-readable receipt. The full suite separately enforces at least 90% branch-aware
coverage. The coverage total weights executable lines and branch arcs, matching
`coverage.py`; it does not average line and branch percentages.

The ordinary CI, nightly and release harnesses run these independent lanes. The separate
eleven-job taxonomy workflow is available on demand for diagnosis; it does not repeat every
category on each pull request. Each category retains its own exit status, timeout and receipt.

### 15 December 2026: integration watchdog follow-up

The [macOS clean-clone job for source `ef77d632`](https://github.com/edithatogo/pelican-bench/actions/runs/49578264062/job/152662221526)
passed its primary suite with 2,464 tests, 58 subtests and 17 explicit skips in
226.26 seconds. Its repeated integration taxonomy category then exhausted the
60-second watchdog, returning exit 124 after 60.015 seconds. Ten of eleven
categories passed. The job remains failed; it produced no successful macOS
clean-clone receipt, and the Linux/macOS comparison was skipped. This observation
does not establish a transient fault or a failing test assertion.

The integration category now has a finite 180-second administrative watchdog,
matching the existing end-to-end allowance. Its selector, test assertions,
fail-closed timeout handling and retained diagnostics remain intact. Every other
deadline, performance criterion and acceptance requirement remains unchanged.
Closing this failure requires a fresh successful macOS clean-clone execution on
the repaired source and an actual comparison of the retained Linux/macOS replay
artifacts. The earlier failed run remains part of the evidence.

## Repository-native floor

The dependency-free checks include:

- Python parsing and byte-code compilation;
- wildcard, unused-import, bare-exception and mutable-default detection;
- public API annotation checks;
- dynamic-code and unsafe subprocess checks;
- explicit network-timeout checks;
- JSON, JSONL, TOML and workflow validation;
- immutable GitHub Action pin validation;
- terminology, unsupported maturity-claim and placeholder checks;
- nine mandatory source-level mutation sentinels;
- contract, candidate, empirical-NLP and assurance validation; and
- deterministic task, pilot, publication, SBOM and run-manifest replay.

These checks are deliberately narrower than Ruff, ty, basedpyright, Vale, Hypothesis and
mutmut. Their receipt states that limitation.

## CI-only authoritative tools

The CI configuration fails closed on:

```text
ruff check
ruff format --check
ty check src/pelicanbench
basedpyright (strict checks for adapters.py and verification.py)
basedpyright public API type completeness >= 90%
Vale prose linting
Hypothesis property tests
mutmut scheduled mutation campaign
Codecov project and patch thresholds
```

Ruff currently excludes `calibration_ops.py`, `campaign.py`, `coercion.py`,
`design_assurance.py`, `judge_firewall.py`, `protocol.py` and `scoring.py`, as declared
in `pyproject.toml`. These are exceptions to the lint/format scope, not evidence of a
repository-wide Ruff pass. The whole-source ty check and the targeted strict basedpyright
checks have different scopes. Retire exceptions when the affected module is qualified.

Project dependencies come from `uv sync --locked`. The installed-wheel job builds and
tests the noneditable distribution from outside the repository, including the public SVG
fixture and renderer. Its result complements the source-checkout harness.

Codecov requires 90% project and patch coverage. Renovate is configured with immutable
GitHub Action digests, vulnerability alerts, minimum release age, dependency grouping and
reviewed major updates.

The read-only merge-conflict observer wakes after the main CI workflow completes, after
relevant PR or base-branch changes, and on its daily catch-up schedule. It does not subscribe
to every workflow's requested and completed events. Its status is separate from code and
benchmark validation.

## Evidence interpretation

A local `HARNESS_OK` demonstrates E2 fixture evidence for the checks that actually ran.
It does not establish that absent third-party tools passed, that remote CI is operational,
or that the benchmark is empirically calibrated. E3 requires prospective model and human
calibration evidence. E4 requires reproduction in an independently controlled environment.

The known Renovate workflow is a read-only configuration validation caller, not
a second scheduled dependency updater. Hosted provider activity and current
manager coverage must be evidenced separately; no competing Dependabot config.
The shared validator is pinned, and any change to its caller shape requires
review with the local repository-contract tests. See T12/#84.

## Generated testing, fuzzing and profiling

The [assurance-depth workflow](../.github/workflows/assurance-depth.yml) runs on
relevant changes, weekly and on demand. It selects the existing Hypothesis `ci`
profile with up to 1,000 examples per property and records seed `20261215`,
actual example statistics, JUnit results and source hashes. Finite input spaces
can exhaust before that configured limit. The ordinary harness retains the
smaller development profile.

The property suite includes generated SVG event-handler and external-reference
rejection, UTF-8 byte and element limits, canonical identity under attribute
permutation, canvas undo, atomic rejection and escaped labels. The earlier
content-hash and source-rights properties now inherit the selected profile and
report their statistics directly; each source-rights example owns fresh
temporary state. Generated tests complement deterministic simulation, contract
and metamorphic tests; none establishes scientific calibration.

The native harness already runs 130 seeded SVG mutation cases and 60 cases
guided by Python line coverage. The security job adds 520 seeded cases. The
extended workflow runs 260 seeded and 120 guided cases for each of three recorded
seeds: 17, 20260801 and 20261215. GNU `timeout` gives every campaign 180 seconds
plus a five-second termination grace period; a timeout fails the job and partial
artifacts remain available. The native per-case budget is measured after a case
returns, so it does not itself terminate a hung case.

Guidance chooses among 13 fixed mutators applied to one public SVG and records
executed parser/renderer lines. The separate [synthetic corpus](fuzz-corpus.md)
adds checksummed input replay, exact failure retention and bounded deterministic
reduction. Its failure replay rejects changed target-source bytes; exhausted
reduction budgets and nonreproducible failures remain explicit outcomes. Both
lanes keep external process deadlines. Neither provides native edge
instrumentation, an evolving corpus or OSS-Fuzz integration. Retained failures
still require a reviewed permanent regression test after triage.

The [fixture profiler](profiling.md) separately records uninstrumented CPU/wall
timings, cProfile output, Python allocation peaks and whole-worker Linux RSS.
It verifies all fixture outputs across repeated passes and enforces real process
resource guards. Its timing results are diagnostic. A versioned performance
regression budget requires a representative workload, matched machine/runtime
conditions and an explicit noise tolerance before it can become a stable gate.

## Mutation evidence and remaining sensitivity

The nine mutation smoke sentinels test selected consequential behavior changes.
Their pass is separate from the full native mutmut campaign. The received
[ef77 campaign](../benchmark/evidence/t00-t20-finalization-2026-12-15/native-ef77d632/retention.json)
records **5,122 native outcomes: 3,677 killed and 1,445 retained survivors**.
Its fourteen module metadata records and 191 staged test files remain bound to
that execution. The killed fraction is approximately 71.79%; completion does
not imply an accepted sensitivity threshold or re-execution on a later source.

The earlier [9d68 campaign](../benchmark/evidence/track-completion-2026-12-15/t17-native-mutation-9d68ddf-receipt.json)
retains its own 5,103 outcomes, 3,577 kills and 1,526 survivors. It is historical
evidence, not the current campaign denominator. The supplementary
[intact-decorator campaign](source-mutation-campaign.md) separately covers 36
declared method bodies with 54 hypotheses: 51 kills and three bounded
domain-equivalent outcomes. It does not imply native mutmut generated mutants
for the decorated class.

Keep the complete native survivor inventory, triage consequential survivors and
record justified equivalent outcomes separately. Targeted source rechecks with
new assertions need their own witnessed execution and must not be subtracted
from the historical native survivor count. Do not remove difficult targets or
classify untested code as killed to improve the score.

The [provider-redaction follow-through](provider-redaction-mutation.md) uses
all eleven actual survivors of that function. Twelve stronger assertions detect
two partial-token faults and one incorrect diagnostic marker; eight runtime-only
annotation equivalents remain survivors. An independent replay verified all
eleven native function ASTs, passed the 42 focused tests and reproduced the
three-kill/eight-survivor result. This tests injected faults in unchanged code;
it does not report a current-production credential leak or a new full score.

The [bounded native replay](native-mutation-replay.md) adds per-invocation
generated-body and test-call witnesses to three retained discrepant native keys.
It keeps original process exits and distinguishes a witnessed failing call from
collection, fixture or cleanup failure. Its genuine native controls include a
changed arithmetic body, a runtime no-op and an injected post-session cleanup
error. A passing control does not explain historical differences or replace a
full campaign. The separate [diagnostic workflow](../.github/workflows/native-mutation-replay.yml)
retains repeated selected outcomes; changes to its infrastructure also qualify
through the existing complete native campaign.

## Mutation workspace

The scheduled and manual mutation job uses the locked mutation extra. A PR update
that changes the mutation launcher, configuration, workflow or its regression
tests also runs the complete campaign; unrelated PR updates retain the ordinary
mutation smoke check. The full job has the existing 120-minute bound and runs:

```sh
python scripts/run_mutation_campaign.py
```

The launcher stages regular files from Git's tracked inventory, including initialized
submodules, into a new `artifacts/mutmut-workspace` directory. It supplies the same complete
inventory to mutmut's generated workspace. This includes policy, script, documentation and
benchmark inputs required by the existing tests. Untracked files, local credentials, caches
and installed Node packages are not copied. Missing or unresolved tracked files fail before
execution. An existing output directory is retained and requires a different `--output` path.

All configured mutation targets and selected tests remain in force. Test files read the
clean staged snapshot when checking protocol hashes or repository policy. Behavioral imports
use mutmut's generated `mutants/src` tree. A regression executed with the mutation extra
asserts the imported module's actual path, checks unchanged canonical source bytes and
requires a real behavior-changing mutant to be killed.

The launcher preloads the existing NumPy dependency because mutmut 3.7.0 otherwise unloads
and reimports its native extension between coverage and statistics collection. It also derives
a temporary coverage configuration with absolute filenames for mutmut's covered-line lookup.
That copy changes only `relative_files`; the ordinary coverage configuration, branch setting,
source filters and 90% reporting threshold are preserved.

The native statistics and results remain under `artifacts/mutmut-workspace/mutants`.
`--max-children` and optional native mutant names support bounded diagnosis. A passing baseline,
statistics collection or small killed-mutant witness does not establish a completed full
campaign or a mutation score. The scheduled/manual job retains its complete target selection
and 120-minute budget, and surviving mutants and infrastructure failures require review.

The infrastructure qualification trigger compares the complete pull-request diff
from its current base to head. Full qualification remains required on the latest
queued head of an infrastructure-changing PR, including a documentation-only push.
The workflow uses `cancel-in-progress: false` so an active bounded campaign can
finish and retain its evidence while the latest source waits. GitHub's default
single pending slot keeps the newest queued update; see its
[concurrency documentation](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency).
An earlier source result is not qualification of a later queued tree. Targets,
test selection and the 120-minute bound are unchanged. A green smoke-only run is
never recorded as full mutation qualification.

The selected e2e command-smoke helper explicitly gives its nested subprocess the
canonical source path. Its integration and agent tests are also selected directly
in the main native mutation process. The generated-code witness establishes that
main-process boundary; it does not claim every nested subprocess imports mutants.

## Local developer feedback

The opt-in [bounded local test-feedback profile](test-feedback.md) records actual
selection and timing evidence for four public SVG/canvas files. It cannot replace
the full harness, coverage, taxonomy, mutation or protected receiving checks.
