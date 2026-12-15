# Implementation plan

## P0 Contract

**Phase state:** `complete`

- [x] Task: Define scope, MoSCoW requirements and acceptance criteria.
- [x] Task: Record architecture, dependencies, risks and score-compatibility class.
- [x] Task: Create remote-ready parent and phase issue definitions.
- [x] Task: Phase verification and checkpoint. Evidence: `src/pelicanbench/corpus.py`, `data/fixtures/corpus.jsonl`, `docs/source-to-requirement-map.md`.

## P1 Prototype

**Phase state:** `complete`

- [x] Task: Implement the smallest end-to-end vertical slice.
- [x] Task: Add deterministic fixtures and documented failure cases.
- [x] Task: Integrate schemas, provenance and a CLI or adapter boundary.
- [x] Task: Phase verification and checkpoint. Evidence: `src/pelicanbench/corpus.py`, `data/fixtures/corpus.jsonl`, `docs/source-to-requirement-map.md`.

## P2 Validated

**Phase state:** `complete`

- [x] Task: Add independent, adversarial or property-oriented validation.
- [x] Task: Measure uncertainty, repeatability and known limitations.
- [x] Task: Reproduce through the project harness and update evidence.
- [x] Task: Phase verification and validated checkpoint. Evidence: `src/pelicanbench/simon_corpus.py`, `src/pelicanbench/empirical_nlp.py`, `tests/integration/test_simon_corpus.py`.


## P3 Hardened

**Phase state:** `partial`

- [x] Task: Meet stable performance, fuzzing, security and supply-chain budgets. Evidence: `docs/simon-corpus-hardening.md`, `tests/edge/test_simon_corpus_limits.py`; full `scripts/harness.sh` (`HARNESS_OK`). Commit: `0c89dcf`.
- [x] Task: Complete bridge, migration and deprecation policy. Evidence: `docs/simon-corpus-lifecycle.md`, exact schema enforcement in `src/pelicanbench/simon_corpus.py`, and migration-boundary tests in `tests/integration/test_simon_corpus.py`; full `scripts/harness.sh` (`HARNESS_OK`). Commit: `f18764e`.
- [x] Task: Validate operational ownership, incident response and archival. Evidence: `benchmark/evidence/snapshots/simon-corpus-operations.json`, `docs/simon-corpus-incident-runbook.md`, `tests/contract/test_simon_corpus_operations.py`; full `scripts/harness.sh` (`HARNESS_OK`). Commit: `4cdd814`.
- [x] Task: Review fixes. Guard corpus persistence against manually constructed metadata-only corpora retaining raw text; regression covered by `tests/integration/test_simon_corpus.py` and full `scripts/harness.sh` (`HARNESS_OK`). Commits: `7619908`, `7c28caf`.
- [~] Task: Phase verification and stable-release checkpoint. Dated bibliographic enumeration is now complete: six archive pages, 164 unique post URLs and only 30 feed entries, leaving 134 feed omissions. Evidence: `data/sources/simon-archive-2026-12-15.json`, `src/pelicanbench/simon_archive.py`, `scripts/audit_simon_archive.py`, `tests/integration/test_simon_archive.py`. Independent source/rights review, a backup corpus custodian and the required human-reviewed commentary/NLP study remain outstanding; URL coverage does not close those gates.

## Current implementation review — 15 December 2026

The bounded archive acquisition records page/feed hashes, retrieval times, missing
and duplicate URLs and a byte-identical first-page recheck. It persists metadata
only. The documented importer command is corrected to `import-simon-atom`.
See `docs/source-history-completion-2026-12-15.md` for exact evidence and unchanged
100-document double-annotation requirements. Focused tests pass; whole-track review
and archive remain conditional on the original empirical and operational gates.

## Requested-track follow-up review — 15 December 2026

- [x] Count original feed records before duplicate-URL admission; preserve conflicting-content errors and the dated 164/30 report. Evidence: `docs/requested-tracks-review-2026-12-15.md` and `benchmark/evidence/requested-track-review-2026-12-15/review.json`; complete implementation harness `HARNESS_OK` (1,857 passed, two optional skips).
