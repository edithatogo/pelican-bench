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
- [x] Task: Verify technical fixture reproduction in Linux and macOS clean clones; received with #206.
- [ ] Task: Validate the policies against real provider failures and independently reproduce the study.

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

## Actions qualification continuation — 15 December 2026

The offline readiness report binds the actual source, current protocol, explicit
runtime profile and measured local environment, and lists missing endpoint,
revision, terms, price, credential and scoped authorization inputs. The
[GitHub Actions workflow](../../../docs/qualification-actions.md) retains this
report on PRs and main. Only an explicit main-branch dispatch can execute one ready
nine-cell canary; retained run receipts are verified before completion is reported.
Preparation alone does not execute a provider, admit the full campaign or qualify
empirical validity. Current profile coverage and operational inputs remain explicit.

## T00–T20 completion and review — 15 December 2026

- [x] Implement the bounded engineering changes described in `docs/tracks-t00-t20-review-2026-12-15.md`. Evidence: `scripts/run_local_cpu_canary.py`, `.github/workflows/local-cpu-canary.yml`, `benchmark/models/local-cpu-canary.json`, `docs/local-cpu-canary.md`.
- [x] Complete receiving validation and retain actual remote receipts in the consolidated review. Main `79e2581` passed the full harness; the unchanged canary source retains its actual r8/r10 execution receipts and negative qualification outcomes. PR #246 does not rerun an unchanged model canary in search of a passing outcome.

The fixed local CPU canary executed all nine cells in GitHub Actions under r8. Four outputs passed valid-SVG/secure-render gates; three were rejected and two generation failures were retained. The candidate failed qualification and remains ineligible. Frozen contestant/judge endpoint qualification and the prospective campaign remain outstanding.

The original r8 receipt is retained separately from the pre-outcome r9 transport
correction and later engineering changes. Seven extracted SVGs and their response
hashes were retained; original response bodies were not separately retained, and
the two incomplete-SVG errors have no response hash. No missing evidence is reconstructed.

## Retained-response canary observation

The separate r10 Actions run `49475693736` completed nine new cells and no
resumes at source `a4bd000` (actual merge checkout `9b4af995`). All nine complete
redacted message bodies were retained, including both incomplete-SVG generations;
15,714 bytes in total, with no truncation or unavailable response. Offline replay
verified every cell, run manifest and bound response artifact without invoking a
model or changing the evidence. The result remains seven complete SVGs, four
secure valid renders, three source-security rejections and two incomplete
generations. Technical model qualification failed.

Evidence: `benchmark/evidence/track-completion-2026-12-15/local-cpu-canary-r10-a4bd000-receipt.json`.
The original r8 observation and its missing-message limitation remain unchanged.
This engineering repeat is not panel promotion or independent human reproduction.

### Subsequent r10 repetitions

Run 49476763112 at c800 retained all nine bodies, with six complete SVGs, four source rejections, two accepted-source renderer failures and three incomplete generations. Run 49479664443 at 9d68 retained all nine bodies, with seven complete SVGs, three source rejections, four secure renders and two incomplete generations. All nine response hashes/statuses in the third r10 run match the first r10 run. The differing second run and all failures remain retained; recorded aws/azure platform strings alone do not establish the cause. Each run failed the original qualification thresholds, and none promotes the model or changes the prospective panel. All nine cells and bound artifacts were reverified offline without model calls or writes.
