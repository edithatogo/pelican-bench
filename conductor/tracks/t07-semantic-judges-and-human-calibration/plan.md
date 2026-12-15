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

**Current limitation:** Calibration design is E2 fixture-verified and scoped governance determinations are recorded; consent execution, recruitment, qualification of the human-rating runtime and store, and empirical analysis remain outstanding.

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
