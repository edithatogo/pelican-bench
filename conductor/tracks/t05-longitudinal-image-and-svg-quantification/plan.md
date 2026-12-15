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
A separately quarantined MIT candidate now contains six real SVGs at three upstream
publication commits, with five static-profile accepts and one retained animated
rejection. Candidate admission, authenticated model provenance and calibrated
semantic/temporal analysis remain outstanding; this is E2 descriptive evidence.

## P3 Hardened

**Phase state:** `partial`

- [~] Task: Meet stable performance, fuzzing, security and supply-chain budgets. Bounded observation streams, unique identities, finite summaries and UTC ordering are tested in `tests/edge/test_longitudinal_integrity.py`. `tests/contract/test_longitudinal_scaling.py` preserves the prior finite-input formula. Final review and full harness remain required.
- [~] Task: Complete bridge, migration and deprecation policy. `docs/longitudinal-image-analysis.md` records timestamp semantics, index-slope limitations, immutable reports and paired reanalysis for future substantive changes. No frozen scorer or dataset was rewritten.
- [~] Task: Validate operational ownership, incident response and archival. The same document reuses the source-rights incident process; `scripts/analyse_licensed_history.py` verifies candidate bytes, licence notice and manifest before analysis. Independent candidate admission and an empirical operations run remain outstanding.
- [ ] Task: Phase verification and stable-release checkpoint.

## Current implementation review — 15 December 2026

Exact candidate source links, licence scope, file hashes, publication-date caveats,
static failure retention and test results are recorded in
`docs/source-history-completion-2026-12-15.md`. The actual analysis receipt remains
`release_eligible:false` and cannot be used as an independently approved historical
timeline or a model-performance estimate.
