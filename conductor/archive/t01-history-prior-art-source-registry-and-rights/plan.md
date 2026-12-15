# Implementation plan

## P0 Contract

**Phase state:** `complete`

- [x] Task: Define scope, MoSCoW requirements and acceptance criteria.
- [x] Task: Record architecture, dependencies, risks and score-compatibility class.
- [x] Task: Create remote-ready parent and phase issue definitions.
- [x] Task: Phase verification and checkpoint. Evidence: `docs/history-and-prior-art.md`, `data/sources/source-registry.json`, `data/sources/rights-ledger.json`.

## P1 Prototype

**Phase state:** `complete`

- [x] Task: Implement the smallest end-to-end vertical slice.
- [x] Task: Add deterministic fixtures and documented failure cases.
- [x] Task: Integrate schemas, provenance and a CLI or adapter boundary.
- [x] Task: Phase verification and checkpoint. Evidence: `docs/history-and-prior-art.md`, `data/sources/source-registry.json`, `data/sources/rights-ledger.json`.

## P2 Validated

**Phase state:** `complete`

- [x] Task: Add independent, adversarial or property-oriented validation.
- [x] Task: Measure uncertainty, repeatability and known limitations.
- [x] Task: Reproduce through the project harness and update evidence.
- [x] Task: Phase verification and validated checkpoint. Evidence: `docs/history-and-prior-art.md`, `data/sources/source-registry.json`, `data/sources/rights-ledger.json`, `tests/integration/test_simon_corpus.py`, `src/pelicanbench/source_rights.py`, `tests/test_source_rights.py`, `scripts/check_rights.py`.


## P3 Hardened

**Phase state:** `complete`

- [x] Task: Meet stable performance, fuzzing, security and supply-chain budgets. Evidence: `docs/rights-audit-hardening.md`, `tests/edge/test_source_rights_limits.py`, `tests/property/test_source_rights_properties.py`; full `scripts/harness.sh` (`HARNESS_OK`). Commit: `b6fdc4a`.
- [x] Task: Complete bridge, migration and deprecation policy. Evidence: `docs/source-rights-lifecycle.md`, exact ledger schema enforcement in `src/pelicanbench/source_rights.py`, and migration fixtures in `tests/test_source_rights.py`; full `scripts/harness.sh` (`HARNESS_OK`). Commit: `6703bcd`.
- [x] Task: Validate operational ownership, incident response and archival. Evidence: `data/sources/operations-policy.json`, `docs/source-rights-incident-runbook.md`, `tests/contract/test_source_rights_operations.py`; full `scripts/harness.sh` (`HARNESS_OK`). Commit: `20507f4`.
- [x] Task: Review fixes. Reject symlinked parent directories as well as symlinked artifact files, with an edge regression test and full `scripts/harness.sh` (`HARNESS_OK`). Commit: `8043502`.
- [x] Task: Reconcile the scoped phase checkpoint to the accepted 23 August five-input rights packet. D048 identifies the historical decision-label collision and preserves the exact accepted hashes; new MIT candidates remain outside the acceptance. Current verification and review evidence: `docs/tracks-t00-t20-review-2026-12-15.md`, `benchmark/evidence/source-history-2026-12-15/current-rights-audit.json`. The receipt records steward-accepted agent reviews, not independent human/legal approval.

## Current implementation review — 15 December 2026

- [x] Reject unknown/duplicate ledger decisions and incompatible raw or nested content for link-only sources; a record-level project-original label cannot bypass an existing restrictive decision. Evidence: `src/pelicanbench/source_rights.py`, `tests/test_source_rights.py`; focused tests pass.
- [x] Preserve the accepted registry, ledger and three artifact hashes, and keep newly acquired licensed SVGs outside that accepted inventory. Evidence: the dated completion record and candidate manifest; the admission regression in `tests/integration/test_licensed_history.py` rejects unreviewed promotion.
- [x] Complete scoped Conductor code review and retain full-harness receiving evidence in `docs/tracks-t00-t20-review-2026-12-15.md`. Archival implements the accepted technical scope; no new independent source approval is asserted.

## Requested-track follow-up review — 15 December 2026

- [x] Reject raw payloads hidden in bibliographic fields while preserving accepted source hashes and valid metadata. Evidence: `docs/requested-tracks-review-2026-12-15.md` and `benchmark/evidence/requested-track-review-2026-12-15/review.json`; complete implementation harness `HARNESS_OK` (1,857 passed, two optional skips).
