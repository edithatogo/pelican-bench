# Implementation plan

## P0 Contract

**Phase state:** `complete`

- [x] Task: Define scope, MoSCoW requirements and acceptance criteria.
- [x] Task: Record architecture, dependencies, risks and score-compatibility class.
- [x] Task: Create remote-ready parent and phase issue definitions.
- [x] Task: Phase verification and checkpoint. Evidence: `src/pelicanbench/trajectory.py`, `src/pelicanbench/self_learning.py`, `conductor/learning-ledger.jsonl`.

## P1 Prototype

**Phase state:** `complete`

- [x] Task: Implement the smallest end-to-end vertical slice.
- [x] Task: Add deterministic fixtures and documented failure cases.
- [x] Task: Integrate schemas, provenance and a CLI or adapter boundary.
- [x] Task: Phase verification and checkpoint. Evidence: `src/pelicanbench/trajectory.py`, `src/pelicanbench/self_learning.py`, `conductor/learning-ledger.jsonl`.

## P2 Validated

**Phase state:** `partial`

- [x] Task: Add independent, adversarial or property-oriented validation.
- [x] Task: Measure uncertainty, repeatability and known limitations.
- [x] Task: Reproduce through the project harness and update evidence. The corrective source passed the complete local harness; `benchmark/evidence/track-completion-2026-12-15/receiving-correction-review.json` binds its tree and log. Empirical and published-release acceptance remain separate.
- [ ] Task: Phase verification and validated checkpoint.

**Current limitation:** Learning governance and trajectory metrics exist; empirical agent transfer studies remain outstanding.

## P3 Hardened

**Phase state:** `planned`

- [ ] Task: Meet stable performance, fuzzing, security and supply-chain budgets.
- [ ] Task: Complete bridge, migration and deprecation policy.
- [ ] Task: Validate operational ownership, incident response and archival.
- [ ] Task: Phase verification and stable-release checkpoint.
