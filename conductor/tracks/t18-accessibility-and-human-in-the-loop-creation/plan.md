# Implementation plan

## P0 Contract

**Phase state:** `complete`

- [x] Task: Define scope, MoSCoW requirements and acceptance criteria.
- [x] Task: Record architecture, dependencies, risks and score-compatibility class.
- [x] Task: Create remote-ready parent and phase issue definitions.
- [x] Task: Phase verification and checkpoint. Evidence: `docs/accessibility-protocol.md`, `src/pelicanbench/human_eval.py`.

## P1 Prototype

**Phase state:** `complete`

- [x] Task: Implement the smallest end-to-end vertical slice.
- [x] Task: Add deterministic fixtures and documented failure cases.
- [x] Task: Integrate schemas, provenance and a CLI or adapter boundary.
- [x] Task: Phase verification and checkpoint. Evidence: `docs/accessibility-protocol.md`, `src/pelicanbench/human_eval.py`.

## P2 Validated

**Phase state:** `complete`

- [x] Task: Add independent, adversarial or property-oriented validation.
- [x] Task: Measure uncertainty, repeatability and known limitations.
- [x] Task: Reproduce through the project harness and update evidence.
- [x] Task: Phase verification and validated checkpoint.

**Current limitation:** No participant accessibility claim will be made before co-design, approval, recruitment, and evaluation.

## P3 Hardened

**Phase state:** `partial`

- [ ] Task: Meet stable performance, fuzzing, security and supply-chain budgets.
- [ ] Task: Complete bridge, migration and deprecation policy.
- [ ] Task: Validate operational ownership, incident response and archival.
- [ ] Task: Phase verification and stable-release checkpoint.

## Technical reference hardening — 15 December 2026

- [~] Implement a separately versioned local practice interface with server-enforced
  immutable stages, keyboard/text support, responsive layout, explicit errors and
  clear/reset. Targeted controller tests and actual Chromium checks pass; final
  consolidated harness and Conductor review remain required before phase sign-off.
  Evidence: `src/pelicanbench/human_reference.py`,
  `hf/human-calibration/reference_v2.py`, `tests/unit/test_human_reference.py`,
  `benchmark/evidence/track-completion-2026-12-15/t18-reference-browser-check.json`.
- [~] Document reference lifecycle, rollback, practice-state limits and the boundary
  from governed participant operation. Evidence:
  `docs/human-interface-review-2026-12-15.md`.
- [!] Complete participant co-design, native assistive-technology evaluation,
  production-runtime/store qualification and real human-in-the-loop studies before
  whole-track archival. The local practice checks do not satisfy those requirements.
