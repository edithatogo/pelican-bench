# Implementation plan

## P0 Contract

**Phase state:** `complete`

- [x] Task: Define scope, MoSCoW requirements and acceptance criteria.
- [x] Task: Record architecture, dependencies, risks and score-compatibility class.
- [x] Task: Create remote-ready parent and phase issue definitions.
- [x] Task: Phase verification and checkpoint. Evidence: `src/pelicanbench/svg.py`, `benchmark/fixtures/malicious`, `docs/threat-model.md`.

## P1 Prototype

**Phase state:** `complete`

- [x] Task: Implement the smallest end-to-end vertical slice.
- [x] Task: Add deterministic fixtures and documented failure cases.
- [x] Task: Integrate schemas, provenance and a CLI or adapter boundary.
- [x] Task: Phase verification and checkpoint. Evidence: `src/pelicanbench/svg.py`, `benchmark/fixtures/malicious`, `docs/threat-model.md`.

## P2 Validated

**Phase state:** `partial`
**Evidence level:** `E2` fixture-verified

- [x] Task: Register the source-label injection exploit and retain a malicious fixture.
- [x] Task: Add metamorphic regression tests and render/source disagreement checks.
- [x] Task: Execute five normative scorer challenges against metadata and invisible-element attacks.
- [x] Task: Add a bounded deterministic parser/renderer mutation-fuzz campaign to local and security CI.
- [x] Task: Add continuous coverage-guided parser and transform fuzzing with sustained resource budgets. Evidence: `src/pelicanbench/fuzzing.py` (`run_coverage_guided_svg_fuzz_campaign`, stdlib `trace`-guided), regression coverage in `tests/test_fuzzing.py`; full `scripts/harness.sh` (`HARNESS_OK`). Commit: `2d22469`.
- [ ] Task: Run rendered prompt-injection studies and an independent scorer challenge.

**Current limitation:** Known exploit protection and the bounded coverage-guided campaign are E2. Sustained fuzzing budgets, rendered prompt-injection studies and independent adversarial validation remain open.

## P3 Hardened

**Phase state:** `planned`

- [ ] Task: Meet stable performance, fuzzing, security and supply-chain budgets.
- [ ] Task: Complete bridge, migration and deprecation policy.
- [ ] Task: Validate operational ownership, incident response and archival.
- [ ] Task: Phase verification and stable-release checkpoint.

## Approved repository review remediation — 15 December 2026

- [x] Implement and validate the applicable correctness, provenance and engineering repairs in [the consolidated review plan](../../../docs/review-remediation-2026-12-15.md). The complete local and hosted harnesses passed on the recorded implementation tree. Final reception requires the enforced PR checks; empirical, independent and frozen-evidence gates remain unchanged.

## Remaining-work completion — 15 December 2026

The obsolete automatic offline-security caller is replaced by a concrete qualification handoff at docs/offline-security-qualification.md. T17 and P3 remain open for actual image controls, isolated runner, scanner coverage and consumer execution. No hosted-provider guard is bypassed.

Implementation and validation receipts are recorded in
[the consolidated completion plan](../../../docs/remaining-work-completion-2026-12-15.md).
