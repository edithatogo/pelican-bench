# Implementation plan

## P0 Contract

**Phase state:** `complete`

- [x] Task: Define scope, MoSCoW requirements and acceptance criteria.
- [x] Task: Record architecture, dependencies, risks and score-compatibility class.
- [x] Task: Create remote-ready parent and phase issue definitions.
- [x] Task: Phase verification and checkpoint. Evidence: `src/pelicanbench/runner.py`, `src/pelicanbench/adapters.py`, `src/pelicanbench/manifest.py`.

## P1 Prototype

**Phase state:** `complete`

- [x] Task: Implement the smallest end-to-end vertical slice.
- [x] Task: Add deterministic fixtures and documented failure cases.
- [x] Task: Integrate schemas, provenance and a CLI or adapter boundary.
- [x] Task: Phase verification and checkpoint. Evidence: `src/pelicanbench/runner.py`, `src/pelicanbench/adapters.py`, `src/pelicanbench/manifest.py`.

## P2 Validated

**Phase state:** `partial`
**Evidence level:** `E2` fixture-verified

- [x] Task: Emit stable trial and evaluation records separate from benchmark task identity.
- [x] Task: Emit canonical renders, semantic assessments, W3C PROV, RO-Crate and reproduction script.
- [x] Task: Reproduce deterministic fixture runs through the local harness.
- [x] Task: Retain failed invocations as denominator trials and export `failures.jsonl`.
- [x] Task: Add bounded retry and checkpoint adapters, with child-process secret minimisation.
- [x] Task: Add a generic OpenAI-compatible adapter for Ollama, llama.cpp, MLX and compatible gateways.
- [x] Task: Version model-specific runtime prompts independently from model eligibility.
- [x] Task: Generate a deterministic 297-cell pilot plan while retaining qualification-required cells.
- [ ] Task: Validate the policies against real provider failures and a second-environment clean-clone rerun.

**Current limitation:** Retry, resume and failure-retention contracts are E2 fixture-verified; provider and independent reproduction evidence remain open.

## P3 Hardened

**Phase state:** `planned`

- [ ] Task: Meet stable performance, fuzzing, security and supply-chain budgets.
- [ ] Task: Complete bridge, migration and deprecation policy.
- [ ] Task: Validate operational ownership, incident response and archival.
- [ ] Task: Phase verification and stable-release checkpoint.

## Approved repository review remediation — 15 December 2026

- [x] Implement and validate the applicable correctness, provenance and engineering repairs in [the consolidated review plan](../../../docs/review-remediation-2026-12-15.md). The complete local and hosted harnesses passed on the recorded implementation tree. Final reception requires the enforced PR checks; empirical, independent and frozen-evidence gates remain unchanged.

## Remaining-work completion — 15 December 2026

Clean-clone verification installs the reviewed development lock into a fresh external environment and retains the source, environment, replay and harness-log bindings. The Linux/macOS workflow compares these technical fixtures; operational model qualification and independent study reproduction remain separate.

Implementation and validation receipts are recorded in
[the consolidated completion plan](../../../docs/remaining-work-completion-2026-12-15.md).
