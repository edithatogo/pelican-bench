# Implementation plan

## P0 Contract

**Phase state:** `complete`

- [x] Task: Define scope, MoSCoW requirements and acceptance criteria.
- [x] Task: Record architecture, dependencies, risks and score-compatibility class.
- [x] Task: Create remote-ready parent and phase issue definitions.
- [x] Task: Phase verification and checkpoint. Evidence: `src/pelicanbench/taskgen.py`, `benchmark/tasks/grammar.json`, `benchmark/tasks/public-anchor.jsonl`.

## P1 Prototype

**Phase state:** `complete`

- [x] Task: Implement the smallest end-to-end vertical slice.
- [x] Task: Add deterministic fixtures and documented failure cases.
- [x] Task: Integrate schemas, provenance and a CLI or adapter boundary.
- [x] Task: Phase verification and checkpoint. Evidence: `src/pelicanbench/taskgen.py`, `benchmark/tasks/grammar.json`, `benchmark/tasks/public-anchor.jsonl`.

## P2 Validated

**Phase state:** `partial`
**Evidence level:** `E2` fixture-verified

- [x] Task: Separate scenario, prompt, condition, trial and evaluation identities.
- [x] Task: Implement affordance-aware compatibility and four interface strata.
- [x] Task: Preserve the 33-task alpha and received 113-prompt, 81-scenario candidate with its nine-task canary and frozen prospective allocation.
- [~] Task: Qualify complete candidate content against the received prospective task-set hash, verify existing identity/coverage/allocation/leakage controls, and record independent review and native gates.
- [ ] Task: Run the pilot and estimate empirical coverage, difficulty and prompt sensitivity.

**Current limitation:** The task system is E2 fixture-verified; prospective item calibration remains open.

**20 December 2026 reconciliation:** See the
[qualification and remaining-gate record](./qualification-2026-12-20.md) and
[machine-readable receipt](./verification-2026-12-20.json).
The frozen 113-prompt candidate and 2,178-cell prospective plan are preserved.
The current grammar's 0.3.0 version does not establish regeneration of the
candidate's declared 0.4.0 confirmatory rows. Complete source reconstruction,
qualified prospective execution and empirical difficulty remain open.

## P3 Hardened

**Phase state:** `planned`

- [ ] Task: Meet stable performance, fuzzing, security and supply-chain budgets.
- [ ] Task: Complete bridge, migration and deprecation policy.
- [ ] Task: Validate operational ownership, incident response and archival.
- [ ] Task: Phase verification and stable-release checkpoint.
