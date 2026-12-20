# Implementation plan

## P0 Contract

**Phase state:** `complete`

- [x] Task: Define scope, MoSCoW requirements and acceptance criteria.
- [x] Task: Record architecture, dependencies, risks and score-compatibility class.
- [x] Task: Create remote-ready parent and phase issue definitions.
- [x] Task: Phase verification and checkpoint. Evidence: `src/pelicanbench/svg.py`, `src/pelicanbench/scoring.py`, `benchmark/fixtures/svg`.

## P1 Prototype

**Phase state:** `complete`

- [x] Task: Implement the smallest end-to-end vertical slice.
- [x] Task: Add deterministic fixtures and documented failure cases.
- [x] Task: Integrate schemas, provenance and a CLI or adapter boundary.
- [x] Task: Phase verification and checkpoint. Evidence: `src/pelicanbench/svg.py`, `src/pelicanbench/scoring.py`, `benchmark/fixtures/svg`.

## P2 Validated

**Phase state:** `partial`
**Evidence level:** `E2` fixture-verified

- [x] Task: Remove IDs, classes, comments and hidden elements from normative semantic evidence.
- [x] Task: Bind semantic assessments to a canonical pixel-derived render hash.
- [x] Task: Add regression tests for label injection, invisible elements and metadata renaming.
- [x] Task: Verify canonical CairoSVG and Inkscape renders on an opaque, aspect-preserving canvas.
- [x] Task: Run the five normative metamorphic scorer challenges in the harness.
- [ ] Task: Complete rendered prompt-injection, human-calibration and independent challenge studies.

**Current limitation:** The critical label-injection exploit and renderer bridge are fixed at E2. E3 construct validation and an independent scorer challenge remain open.

## P3 Hardened

**Phase state:** `planned`

- [ ] Task: Meet stable performance, fuzzing, security and supply-chain budgets.
- [ ] Task: Complete bridge, migration and deprecation policy.
- [ ] Task: Validate operational ownership, incident response and archival.
- [ ] Task: Phase verification and stable-release checkpoint.

## Approved repository review remediation — 15 December 2026

- [x] Implement and validate the applicable correctness, provenance and engineering repairs in [the consolidated review plan](../../../docs/review-remediation-2026-12-15.md). The complete local and hosted harnesses passed on the recorded implementation tree. Final reception requires the enforced PR checks; empirical, independent and frozen-evidence gates remain unchanged.

## Separate namespace proposal — 15 December 2026

- [x] Implement and independently review a bounded namespace-only diagnostic with 17 focused negative and positive tests. Apply it to all six retained complete c800 canary SVGs: two namespace matches and four mismatches, including the two source-accepted renderer failures.
- [~] Review a compatibility bridge and contamination record before any normative adoption. The bounded retrospective comparison and contamination record are implemented in `docs/svg-namespace-candidate.md` and `benchmark/evidence/all-tracks-2026-12-15/t06/namespace-compatibility-final.json`; independent engineering review and all 32 focused tests pass; the integrated full harness passed with 2,268 tests and 92.38% combined coverage (`benchmark/evidence/all-tracks-2026-12-15/validation/attempt2-full-harness-receipt.json`). Prospective compatibility acceptance and human promotion remain separate. Namespace identity cannot grant safety, semantic validity or judge eligibility; no frozen source or result is changed.

Evidence: `docs/svg-namespace-candidate.md` and `benchmark/evidence/track-completion-2026-12-15/t06-namespace-candidate-c8003b8.json`.

## Engineering qualification and handoff — 20 December 2026

Received baseline: `06713ef8a630492d5d27075365a7b7fec863acd3` (PR #266).
Remote reconciliation found no open T06 PR or competing track branch. P2 remains
`partial`, P3 `planned`, and the evidence level `E2`.

- [~] Qualify the remaining functional boundaries without changing production
  behavior. Ten new benign checks cover cumulative path limits, supported
  translation/scale/matrix geometry, analytical renderer-error arithmetic,
  materiality thresholds and aspect-preserving opaque bridge composition. They
  pass alongside 118 existing focused regressions. The required full local
  harness was attempted unchanged and was killed with exit 137 during pytest;
  its result remains incomplete and requires complete native/hosted qualification.
- [x] Replay the existing namespace plan and renderer reference. All 21
  namespace comparison records match the retained review. Both frozen fixture
  render hashes match; the installed Inkscape bridge has zero pixel difference.
  These results establish bounded fixture conformance only.
- [x] Prepare [the prospective and human evidence handoff](qualification-handoff.md)
  using the existing T07/T17 workflows. Record explicit source-geometry limits,
  contamination boundaries, unappointed roles, complete evidence denominators,
  promotion decisions and migration/rollback requirements.
- [~] Complete independent engineering review and receiving qualification.
  A separate agent found no material issue in the tests or handoff; final
  engineering acceptance still requires the full gates and exact-source review.
  This review does not close the independent scorer study or human calibration.

Commands, actual outcomes, source bindings and the interrupted harness are retained
in [the qualification receipt](evidence/2026-12-20/verification.json). Normative
source, weights, protocol locks, fixtures, historical outputs, metadata and shared
registry/workflow files are unchanged. The designated integrator owns merging,
receiving-main validation and archival.
