# T20 bounded acceptance follow-up — 20 December 2026

T20 remains **E2, P2 partial and P3 planned**. This record distinguishes the
bounded software correction from release, scientific and operational acceptance.
The existing [plan](plan.md), [metadata](metadata.json) and
[learning ledger](../../learning-ledger.jsonl) retain their authority and history.

## Source and ownership

The fresh checkout and isolated worktree started at received main
`06713ef8a630492d5d27075365a7b7fec863acd3`, tree
`46019e352912c7f9183b730434bb7bf3c4950aa1`. The pinned Conductor submodule is
`6e8f9a860bcdd6a2c423473c12e745200688c633`. Native setup used Python 3.14.11,
uv 0.13.15 and the unchanged lock with `uv sync --locked --extra dev --python 3.14`.
The local executor temporarily disconnected after setup; it recovered before
implementation and the focused tests. Entire CLI was unavailable locally.

The 11:39 UTC refresh found no open Pelican PR and the same main revision.
[Pelican #266](https://github.com/edithatogo/pelican-bench/pull/266) and
[repository-standards #626](https://github.com/edithatogo/repository-standards/pull/626)
are received. The selected producer remains
`b95483b615841565708f3ae8c0439a4df4e037e0`.
[Repository-standards #638](https://github.com/edithatogo/repository-standards/pull/638)
remains a separately owned receiving correction. Its observed quality failure
was an unused `sys` import in `scripts/f02_apply_settings.py`; the existing
integrator owns that correction, producer reception and the final adopter receipt.

This work owns the drift-policy guard, its focused test module, one existing
logging test and this track's records. The shared observer, adopter, conflict
caller, producer pins, Renovate, release workflows and shared ledgers are reused.
A subsequent 11:42 UTC refresh found the new documentation-only
[PR #268](https://github.com/edithatogo/pelican-bench/pull/268); its 21 paths do not
overlap this candidate.

## Bounded changes and compatibility

`compare_distributions` previously accepted nonfinite thresholds that could
return `none` despite a large distribution shift. A Boolean bin count silently
selected one bin; zero or negative counts failed inside histogram construction.
The existing API now validates positive native integer bin counts and finite,
nonnegative, ordered numeric thresholds before consuming either input iterable.
Equal thresholds retain the existing bridge-action precedence. Default values,
histogram arithmetic, smoothing and valid-input reports remain unchanged.

The new drift tests include the warning path, exact threshold boundaries,
two-bin reference arithmetic, permutation/replication invariance and reversal
symmetry. The module has no production command or scheduled caller. This is API
qualification; it does not establish an operational drift-monitoring history.
The drift source is outside the active and archived frozen study locks.

The additional logging test uses actual CLI-created event pairs and the existing
public retention function. It verifies a partial deletion failure, safe error,
released lock, unchanged surviving records, recovery under the original policy
after storage is available, and idempotent retry. The existing retention
implementation already supports this behavior. Its hard file cap, operator
reconciliation requirement and lack of crash/backup guarantees remain explicit in
[the logging contract](../../../docs/cli-event-logging.md).

## Verification

The original drift implementation failed 15 of the 22 new policy cases; seven
valid-input cases passed. After the correction, the new and existing drift test
modules passed **28 tests**. The complete CLI logging module passed **72 tests**,
including the new recovery case. Ruff and whitespace checks passed on the edits.
These are actual local Python 3.14.11 results, not receiving-main evidence.

Independent Conductor review found no material findings on candidate
`2ab73ec369484da29b81f40149c000acb3515984`, tree
`3bd71bb56504117213cc53486fb33acc0daa679f`. The separate reviewer independently
passed all **23 new regression cases**, Ruff and whitespace checks, verified
all five candidate blobs and the record's relative links, and confirmed exclusion
from the active and archived r4–r9 study locks. No corrective change was needed.
The reviewed source/test blob identities are:

| Path | Git blob |
| --- | --- |
| `src/pelicanbench/drift.py` | `3439e8296a3e2f0074efc4e8ef255751f59cc1af` |
| `tests/unit/test_drift_policy.py` | `4a40553e953df75c23d52ba0ab24f7cabda3cf71` |
| `tests/test_cli_event_logging.py` | `8a0a8583e61aa33ea737f9b1b0c00134d86b6552` |

The locked native generated-view checks also passed: `generate_issue_manifest.py
--check` verified 28 tracks, 112 phases and five release blockers;
`generate_conductor_docs.py --check` confirmed current registry/status views.
No generated shared file required modification.

The combined candidate still requires the unchanged complete harness. Two local
attempts were interrupted by executor disconnection. The first retained only
the syntax heading. The second ran from the exact published candidate and
retained syntax and test-suite headings, with no complete test report; session
recovery reported `executor key changed during session recovery`. No successful
exit, total test count or coverage is claimed for either attempt, and no test
failure is inferred from the transport interruption. Entire remained unavailable.

[PR #275](https://github.com/edithatogo/pelican-bench/pull/275) preserves the exact
candidate and review record. At 11:50 UTC, all 24 observed checks for the initial
head remained queued, including [native CI 50620818928](https://github.com/edithatogo/pelican-bench/actions/runs/50620818928).
The final record-only follow-up changes no executable/test bytes. Its own native
checks and integration remain required. The PR remains draft; the designated
integrator owns reception. No workflow or gate is added or weakened.

The focused commands are:

```sh
uv run --locked --extra dev python -m pytest -q \
  tests/unit/test_drift_policy.py \
  tests/test_drift_registry_media_ecosystem.py tests/test_cli_event_logging.py
uv run --locked --extra dev bash scripts/harness.sh
```

## Refreshed receiving observations

These observations concern the received base, not this candidate. They supersede
the older queued statuses in the linked PR body only for the named runs.

| Actual evidence | Observation |
| --- | --- |
| [Current-main CI 50614561613](https://github.com/edithatogo/pelican-bench/actions/runs/50614561613) | Success on `06713ef8…`; all six jobs succeeded. The Python job reports 2,748 passes, nine skips, 11 passing subtests and 92.46% combined coverage against the unchanged 90% gate. |
| [Wakeup observer 50618071907](https://github.com/edithatogo/pelican-bench/actions/runs/50618071907) | Successful `workflow_run` observation on the received base and selected producer; zero unexecuted handoffs. |
| [Wakeup conflict caller 50618071909](https://github.com/edithatogo/pelican-bench/actions/runs/50618071909) | Successful `workflow_run`; complete enumeration and coverage, two API reads and no queue commit. |
| [Selected-producer policy 50607256709](https://github.com/edithatogo/repository-standards/actions/runs/50607256709) | Successful exact-source dispatch: 302 modules, 3,797 tests including 90 skips, no failures/errors/crashes/timeouts. |

The CI artifact `17362834352` has provider digest
`3892de3cd39f7e1654d2ad41defcfb3742953ab302d8bad033178fc3b1b147e4`.
Observer artifact `17363061961` has provider digest
`5eb67de6234c573920657f22234edab77d5df4998e83f1692ac89c3984e3cc15`.
Conflict artifact `17362682798` has provider digest
`4717fee06096723e303e0572f6a62ffcf581e3de619957ffa0ca25554b70b36b`.
The read-only audit checked metadata and upload-log agreement, not downloaded
archive bytes. The receiver owns internal content binding and the existing
`maintenance_adoption.py receipt`/drift-check acceptance. No duplicate receiving
operation was started. The isolated cancelled wakeups and historical transition
failures retain their original outcomes.
The current-source scheduled-run collection returned zero observations at this
checkpoint. Successful push and wakeup runs therefore do not establish scheduled
or sustained operation for this revision.

## Remaining gates and executable next actions

| Gate | Required evidence and owner |
| --- | --- |
| Current-source adoption | Existing #266/#626/#638 receiving owner: verify the original artifact bytes and contents, run the existing adopter receipt/drift check against freshly observed main and finish #638 qualification. |
| Published-tag reproduction, [#131](https://github.com/edithatogo/pelican-bench/issues/131) | Release owner and independent reproducer: actual authorized tag, published asset/attestation inventory and detached clean-clone receipt for that exact release. Development-source Linux/macOS results remain E2. |
| Operational alpha, [#133](https://github.com/edithatogo/pelican-bench/issues/133) | Release owner: actual authorized GitHub/Hugging Face publication and verified attestations. The [live release collection](https://api.github.com/repos/edithatogo/pelican-bench/releases?per_page=100) was empty; five historical tags are not published releases. Publication is outside this session's authority. |
| F05 supply chain | T12/release owner: resolved SBOM, fresh vulnerability audit, independent attestation verification and exact-build reproduction through existing tooling. |
| Representative performance | T20 and workload owners: select representative versioned workloads, matched runtime/machine conditions, paired measurements and an explicit noise/tolerance decision before setting budgets. The existing public-fixture profiler remains advisory. |
| Sustained maintenance and retention | T20/maintenance owner: retain a declared observation interval and complete event denominator; quantify scheduled freshness, queue/dependency latency, repair outcomes and actual artifact retrieval/expiry. Individual successful runs cannot supply sustained history. |
| Dependency-writer reconciliation | Existing Renovate/security-update owner: qualify leaf/npm vulnerability intake, coherent bootstrap updates, one commissioned writer per scope and actual receiving/duplicate-PR disposition. |
| Scientific and independent study reproduction | Relevant study owners and independent investigator: accepted empirical inputs, governed promotion and immutable independent reproduction. All five cross-track release blockers remain unchanged. |
| Archival and software registry | Preservation owner: authorized deposit/listing, permitted bytes, persistent identifiers and verified retrieval. No deposit or identifier is created here. |

### Performance and operational preparation

Reuse `scripts/profile_fixture.py` with a fresh output directory. Retain its source
inventory, runtime/machine record, uninstrumented samples, output comparisons,
worker status and all failed attempts. Compare only matching workloads and
environments; record coverage limits before interpreting a measurement. Neither
the process resource limits nor this single public fixture supplies a general
performance budget. No numeric threshold is inferred from a convenient run.

For sustained-operation acceptance, use the existing observer/conflict receipts
and provider run/artifact metadata. Declare the UTC observation interval and
expected scheduled opportunities, reconcile all pages, distinguish push/manual/
wakeup/scheduled events, and retain missing, cancelled and failed observations.
Verify retrieval and internal bindings before calling an artifact retained.
Report denominators and elapsed times from actual records. The existing
maintenance owner must obtain the observation history; this preparation adds
neither a collector nor an unattended writer.
