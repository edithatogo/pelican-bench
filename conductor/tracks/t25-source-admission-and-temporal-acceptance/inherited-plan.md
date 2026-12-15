# Implementation plan

## P0 Contract

**Phase state:** `complete`

- [x] Task: Define scope, MoSCoW requirements and acceptance criteria.
- [x] Task: Record architecture, dependencies, risks and score-compatibility class.
- [x] Task: Create remote-ready parent and phase issue definitions.
- [x] Task: Phase verification and checkpoint. Evidence: `src/pelicanbench/image_analysis.py`, `src/pelicanbench/longitudinal.py`, `data/fixtures/historical-observations.jsonl`.

## P1 Prototype

**Phase state:** `complete`

- [x] Task: Implement the smallest end-to-end vertical slice.
- [x] Task: Add deterministic fixtures and documented failure cases.
- [x] Task: Integrate schemas, provenance and a CLI or adapter boundary.
- [x] Task: Phase verification and checkpoint. Evidence: `src/pelicanbench/image_analysis.py`, `src/pelicanbench/longitudinal.py`, `data/fixtures/historical-observations.jsonl`.

## P2 Validated

**Phase state:** `complete`

- [x] Task: Add independent, adversarial or property-oriented validation.
- [x] Task: Measure uncertainty, repeatability and known limitations.
- [x] Task: Reproduce through the project harness and update evidence.
- [x] Task: Phase verification and validated checkpoint.

**Current limitation:** Synthetic fixtures remain the accepted validation baseline.
A dated acquisition report inspected six MIT SVG candidates at three immutable
upstream publication commits, with five static-profile accepts and one animated
rejection. Review found that candidate labels did not satisfy the recorded source
clearance requirement. The current tree retains metadata and links only, pending
artifact-scoped admission; prior report and Git history remain identifiable.
Authenticated model provenance and calibrated semantic/temporal analysis also
remain outstanding; the report is E2 descriptive evidence.

## P3 Hardened

**Phase state:** `partial`

- [x] Task: Meet the bounded component performance, fuzzing, security and supply-chain budgets at E2. Bounded observation streams, unique identities, finite summaries and UTC ordering are tested in `tests/edge/test_longitudinal_integrity.py`. `tests/contract/test_longitudinal_scaling.py` preserves the prior finite-input formula. Separate engineering reviews and the complete local harness passed; see `receiving-correction-review.json`.
- [x] Task: Complete bridge, migration and deprecation policy. `docs/longitudinal-image-analysis.md` records timestamp semantics, index-slope limitations, immutable reports and paired reanalysis for future substantive changes. No frozen scorer or dataset was rewritten.
- [~] Task: Validate operational ownership, incident response and archival. The same document reuses the source-rights incident process; the rights auditor validates any future raw candidate against a recorded redistributable decision and exact inventory. `scripts/analyse_licensed_history.py` refuses the current metadata-only inventory. Independent candidate admission and an empirical operations run remain outstanding.
- [ ] Task: Phase verification and stable-release checkpoint.

## Current implementation review — 15 December 2026

Exact candidate source links, licence scope, file hashes, publication-date caveats,
static failure retention and test results are recorded in
`docs/source-history-completion-2026-12-15.md`. The actual analysis receipt remains
`release_eligible:false` and cannot be used as an independently approved historical
timeline or a model-performance estimate.

## Requested-track follow-up review — 15 December 2026

- [x] Review provenance, admission and longitudinal diagnostics; preserve raw-byte exclusion and all empirical acceptance requirements. Evidence: `docs/requested-tracks-review-2026-12-15.md` and `benchmark/evidence/requested-track-review-2026-12-15/review.json`; complete implementation harness `HARNESS_OK` (1,857 passed, two optional skips).
