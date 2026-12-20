# Implementation plan

## P0 Contract

**Phase state:** `complete`

- [x] Task: Define scope, MoSCoW requirements and acceptance criteria.
- [x] Task: Record architecture, dependencies, risks and score-compatibility class.
- [x] Task: Create remote-ready parent and phase issue definitions.
- [x] Task: Phase verification and checkpoint. Evidence: `src/pelicanbench/semantic.py`, `src/pelicanbench/human_eval.py`, `docs/human-evaluation-protocol.md`.

## P1 Prototype

**Phase state:** `complete`

- [x] Task: Implement the smallest end-to-end vertical slice.
- [x] Task: Add deterministic fixtures and documented failure cases.
- [x] Task: Integrate schemas, provenance and a CLI or adapter boundary.
- [x] Task: Phase verification and checkpoint. Evidence: `src/pelicanbench/semantic.py`, `src/pelicanbench/human_eval.py`, `docs/human-evaluation-protocol.md`.

## P2 Validated

**Phase state:** `partial`
**Evidence level:** `E2` fixture-verified

- [x] Task: Define source-independent atomic visual questions and render-bound assessment records.
- [x] Task: Add fixture assessor, judge aggregation and calibration-error tests.
- [x] Task: Implement deterministic stratified calibration sampling and within-task blinded pair generation.
- [x] Task: Export a privacy-minimised, data-dictionary-backed rating package and reject direct-identifier columns.
- [x] Task: Add criterion-specific Bradley-Terry and inter-rater agreement analysis commands.
- [ ] Task: Execute the scoped governance conditions and consent process, recruit and evaluate the prespecified sample.
- [ ] Task: Estimate judge-family, rater and task effects with uncertainty.

**Current limitation:** Calibration design is E2 fixture-verified and scoped governance determinations are recorded. A separately versioned local consent, session and durable response service now has synthetic execution evidence; its combined integration gate is pending. Participant-facing production qualification, real consent execution, recruitment and empirical analysis remain outstanding.

## P3 Hardened

**Phase state:** `planned`

- [ ] Task: Meet stable performance, fuzzing, security and supply-chain budgets.
- [ ] Task: Complete bridge, migration and deprecation policy.
- [ ] Task: Validate operational ownership, incident response and archival.
- [ ] Task: Phase verification and stable-release checkpoint.

## Approved repository review remediation — 15 December 2026

- [x] Implement and validate the applicable correctness, provenance and engineering repairs in [the consolidated review plan](../../../docs/review-remediation-2026-12-15.md). The complete local and hosted harnesses passed on the recorded implementation tree. Final reception requires the enforced PR checks; empirical, independent and frozen-evidence gates remain unchanged.

## Remaining-work completion — 15 December 2026

The legacy raw-agreement helper is diagnostic E2 only. Explicit matched judge-ordering, family and leave-one-family-out diagnostics are implemented with bounded task-cluster bootstrap uncertainty. Recruitment and consent execution under the scoped governance determinations, real calibration and the final crossed judge/rater/task model remain open. Material protocol changes require governance re-determination.

Implementation and validation receipts are recorded in
[the consolidated completion plan](../../../docs/remaining-work-completion-2026-12-15.md).

## Governed preparation continuation — 15 December 2026

The staged preparation/import path now verifies input render bytes, derives actual
eligible assignments and repeats, separates blinded materials from restricted
maps, and validates returned ownership, stage order and receipt chains. All blind
responses for the same rater/task precede prompt disclosure. Strict response types
reject Boolean ratings, overflow and arbitrary additional contact fields.

The exact governed protocol and determination are preserved. See the
[current preparation guide](../../../docs/human-calibration-preparation.md) for the
historical status/count correction and actual operator handoff. No participant
data, production-store approval or empirical calibration is created by these tools.

## Separately versioned collection service — 15 December 2026

- [x] Task: Implement a versioned consent transaction, scoped expiring capabilities,
  owner-only SQLite storage, immutable response writes and authenticated withdrawal.
  The standalone synthetic replay, focused adversarial suites, independent agent
  review and consolidated repository harness pass.
- [x] Task: Verify cross-panel same-task blind-prefix locking, corresponding repeat
  and linked pair prerequisites, crash rollback, concurrent submission/withdrawal,
  durable restart and minimal withdrawal tombstones. Focused execution is recorded
  in the [service receipt](../../../benchmark/evidence/track-completion-2026-12-15/t07-consent-store-v2-receipt.json).
- [x] Task: Fix the independently reproduced response/event binding defect. The
  corrected store verifies each retained row against its unique authenticated event
  before operations; its [separate correction receipt](../../../benchmark/evidence/track-completion-2026-12-15/t07-consent-store-v2-integrity-fix.json)
  preserves the failing regression and initial evidence. Independent fix review and
  the combined harness passed.
- [x] Task: Authenticate the complete mutable state after independent review also
  reproduced undetected row deletion and session-expiry edits. A keyed transaction
  checkpoint and full-state external anchor now cover the response inventory and
  all authorization/withdrawal tables; see the [state correction receipt](../../../benchmark/evidence/track-completion-2026-12-15/t07-consent-store-v2-state-fix.json).
  Independent fix review and the combined harness passed.
- [ ] Task: Integrate and independently qualify participant identity/invitation
  delivery, accessible consent/withdrawal UI, network security, private hosted
  storage, secret custody, recovery and backup/export erasure procedures.
- [ ] Task: Execute the scoped governance and recruitment conditions with real
  participants before collecting calibration observations.

The [V2 contract](../../../docs/human-collection-service-v2.md) specifies the local
service boundary and production limitations. This E2 exercise uses synthetic data
only. Capability possession does not prove human identity or consent comprehension;
free-text allowlists do not establish deidentification. The practice application,
governed V1 files, frozen T14 material and all current protocol-lock inputs remain
unchanged. T07-P2-W04 remains partial; no empirical or production gate is cleared.

The combined source passed 1,816 tests with two explicit optional skips and
92.27% combined coverage. The exact tested tree and full log are bound in
`benchmark/evidence/track-completion-2026-12-15/additional-components-review.json`.

## Received interface evidence — 15 December 2026

The later PR #245 actually exercised synthetic consent, withdrawal, isolation,
expiry, keyboard/small-screen interaction and failed-media recovery over HTTP and
Chromium. Nine source bindings still match received main `79e2581`; see
`benchmark/evidence/all-tracks-2026-12-15/existing-receiving-main.json` and the linked
HTTP/browser receipt. The earlier missing-interface and pending-reception wording
is superseded for that E2 engineering scope. Production identity, invitation delivery,
private operations, native assistive-technology qualification, real participants
and empirical analysis remain incomplete. T07-P2-W04 stays partial and T07-P3-W01
stays planned.

## Judge-side analysis continuation — 20 December 2026

Fresh remote main `06713ef8a630492d5d27075365a7b7fec863acd3` retains P2 partial,
P3 planned and E2 evidence. No open T07 PR or admitted T07 empirical rating batch
was found during the initial track/issue reconciliation. The two T14 steward
rehearsal ratings are outside this calibration protocol and remain excluded.
Production hosting and participant acceptance remain with T26/T27 (#236 and #242).

- [x] Connect the existing validated exchange, atomic-question metrics, blinded
  pairwise analysis and crossed-statistics candidate through the versioned
  [offline analysis package](analysis-package.md), preserving missing labels
  and unidentifiable designs.
- [x] Add matched judge revision/wave drift diagnostics with unchanged render,
  question and protocol bindings and whole-task uncertainty.
- [x] Run the bounded independent review, fix the reported issues and retest:
  73 focused tests passed locally and 73 passed in the separate agent rerun.
  The independent frozen-protocol verifier checked all 61 files successfully.
- [~] Complete the unchanged full repository and hosted gates. The initial local
  harness was killed with exit 137. The retry passed 2,798 tests and 11 subtests
  with 92.68% coverage and six explicit skips, then failed one unchanged T15
  child-process cleanup test in the unit category rerun. Ten of eleven categories
  passed, including 580 integration tests. No complete harness pass is claimed.
  See the [verification receipt](evidence/verification-20261220.json), both
  retained harness logs and [category results](evidence/category-results-20261220.json).
- [!] T15's SVG/reference-rendering test owner (#104, assigned to edithatogo) and
  the designated integrator must
  correct the process-status read/exit race without concealing live children,
  then complete the unchanged full and exact-head hosted gates.
- [!] Execute empirical calibration only after the steward admits an existing
  eligible batch with independently retained input/authority bindings. This
  engineering continuation supplies no collection or recruitment approval.

The adjacent T09 #282, T26 #281 and T27 #279 draft PRs have no changed-file
overlap with this work and do not clear these acceptance gates. T09 retains
failed interval-coverage diagnostics and a nonidentifiable role-specific
allocation. T26 requires an authorised service operator, private store and actual
hosted/recovery evidence. T27 requires activity-specific governance and actual
participant/native assistive-technology acceptance. Their immutable source
identities and next actions are recorded in the receipt.

The frozen protocol, normative score, historical evidence, shared status views
and other tracks' records remain unchanged. Independent statistical qualification
belongs to T09 and the steward-appointed statistician. Merge, receiving-main
verification, branch pruning and archival remain with the designated integrator.

Main later received documentation PR #268 at `6700393b234adc7569ee4e89fbe1d5c6ac94e639`.
Its 21 index/prompt Markdown changes have no overlap and do not alter this tested
source or the failing test. Receiving-main verification remains with the integrator.
