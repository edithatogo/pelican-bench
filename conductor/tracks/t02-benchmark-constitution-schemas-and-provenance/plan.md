# Implementation plan

## P0 Contract

**Phase state:** `complete`

- [x] Task: Define scope, MoSCoW requirements and acceptance criteria.
- [x] Task: Record architecture, dependencies, risks and score-compatibility class.
- [x] Task: Create remote-ready parent and phase issue definitions.
- [x] Task: Phase verification and checkpoint. Evidence: `src/pelicanbench/models.py`, `benchmark/schemas`, `src/pelicanbench/manifest.py`.

## P1 Prototype

**Phase state:** `complete`

- [x] Task: Implement the smallest end-to-end vertical slice.
- [x] Task: Add deterministic fixtures and documented failure cases.
- [x] Task: Integrate schemas, provenance and a CLI or adapter boundary.
- [x] Task: Phase verification and checkpoint. Evidence: `src/pelicanbench/models.py`, `benchmark/schemas`, `src/pelicanbench/manifest.py`.

## P2 Validated

**Phase state:** `complete`

- [x] Task: Add independent, adversarial or property-oriented validation.
- [x] Task: Measure uncertainty, repeatability and known limitations.
- [x] Task: Reproduce through the project harness and update evidence.
- [x] Task: Emit a `repository-standards` v1 verification receipt and validate it against the pinned external schema.
- [x] Task: Define a portable complete-release QA receipt and generated JSON Schema.
- [x] Task: Phase verification and validated checkpoint. Evidence: `src/pelicanbench/models.py`, `benchmark/schemas`, `src/pelicanbench/manifest.py`.

## P3 Hardened

**Phase state:** `partial`

- [x] Task: Meet stable performance, fuzzing, security and supply-chain budgets.
- [x] Task: Complete bridge, migration and deprecation policy.
- [x] Task: Validate operational ownership, incident response and archival. Evidence: `benchmark/evidence/snapshots/contract-operations.json`, `docs/contract-operations-runbook.md`, `tests/contract/test_contract_operations.py`; full `scripts/harness.sh` (`HARNESS_OK`). Commit: `3782500`.
- [ ] Task: Phase verification and stable-release checkpoint. Blocked on appointment of a backup contract steward and an independently executed archive-recovery rehearsal against a tagged release.

## Approved repository review remediation — 15 December 2026

- [x] Implement and validate the applicable correctness, provenance and engineering repairs in [the consolidated review plan](../../../docs/review-remediation-2026-12-15.md). The complete local and hosted harnesses passed on the recorded implementation tree. Final reception requires the enforced PR checks; empirical, independent and frozen-evidence gates remain unchanged.

## Tagged recovery implementation — 15 December 2026

- [x] Implemented bounded source-archive recovery against the real `v0.6.0-alpha.1` tag. Local execution verified 19 files, 16 schemas, 33 valid retained records and 33 rejected malformed variants. Evidence: `scripts/rehearse_contract_recovery.py`, `tests/contract/test_tagged_contract_recovery.py`, `benchmark/evidence/completion-2026-12-15/t02-tagged-source-recovery.json`. The complete local harness and separate Conductor/Ponytail engineering reviews passed; receipt: `benchmark/evidence/track-completion-2026-12-15/receiving-correction-review.json`.
- [!] A backup contract steward, independently witnessed operational recovery and an actual published package with a matching prior receipt remain outstanding. The source-archive rehearsal does not close those requirements.

## Requested-track follow-up review — 15 December 2026

- [x] Review tagged-source recovery and operational criteria; preserve backup-steward and independently witnessed published-release recovery gates. Evidence: `docs/requested-tracks-review-2026-12-15.md` and `benchmark/evidence/requested-track-review-2026-12-15/review.json`; complete implementation harness `HARNESS_OK` (1,857 passed, two optional skips).
