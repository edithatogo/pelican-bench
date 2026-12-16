# Implementation plan

## Receiving reconciliation — 15 December 2026

Received main `79e258124f34c3d98b6677dc2c9a9f736e2e3d80` passed the configured
Ruff, formatting, ty, canonical basedpyright, nightly Clippy, free-threaded Python
and enforcing Vale jobs. Codecov reported success on that exact commit. The
then-current Renovate config and workflow were byte-identical to their successful
strict validation at `e2775420`; dashboard #178 reported dependency discovery.
The compact primary-provider receipt is
`benchmark/evidence/all-tracks-2026-12-15/existing-receiving-main.json`.
Parallel maintenance PR #247 was subsequently received at `973d9bbc`. Its revised
shared-preset configuration passed receiving-main strict validation run
`49535918498`, job `152512040440`; its exact current file hashes are bound in
`benchmark/evidence/all-tracks-2026-12-15/received-maintenance-main.json`.
PR #246 integrates that received source and requires fresh consolidated checks
before completion.

The earlier Entire preflight records a historical binary/configuration inspection.
It does not establish a current supported-agent session or authorized checkpoint
transport. Those provenance requirements, release attestations and independent
published-release verification remain open.

## P0 Contract

**Phase state:** `complete`

- [x] Task: Define scope, MoSCoW requirements and acceptance criteria.
- [x] Task: Record architecture, dependencies, risks and score-compatibility class.
- [x] Task: Create remote-ready parent and phase issue definitions.
- [x] Task: Phase verification and checkpoint. Evidence: `.github/workflows`, `.entire`, `scripts/harness.sh`.

## P1 Prototype

**Phase state:** `complete`

- [x] Task: Implement the smallest end-to-end vertical slice.
- [x] Task: Add deterministic fixtures and documented failure cases.
- [x] Task: Integrate schemas, provenance and a CLI or adapter boundary.
- [x] Task: Phase verification and checkpoint. Evidence: `.github/workflows`, `.entire`, `scripts/harness.sh`.

## P2 Validated

**Phase state:** `partial`
**Evidence level:** `E2` fixture-verified

- [x] Task: Run the local unit, coverage, rights, reproducibility and deterministic SBOM harness.
- [x] Task: Add evidence-aware release-readiness and assurance-case checks.
- [x] Task: Generate and verify the 115-issue Conductor/GitHub work graph deterministically.
- [x] Task: Generate a dependency-aware SPDX SBOM and content-addressed release manifest.
- [x] Task: Generate a repository-standards verification receipt with explicit pass, fail and skipped checks.
- [x] Task: Generate deterministic source/full-history archives, Git bundle, publication archive, QA receipt and top-level checksums.
- [x] Review fix: Reconcile contingency-model runtime and pilot-plan contracts, widen the bounded unit-taxonomy budget for concurrent workloads, preflight the optional free-threaded test environment, and make Entire status non-interactive. Evidence: full `scripts/harness.sh` (`HARNESS_OK`). Commits: `b63afd2`, `9b63ea6`.
- [x] Task: Run remote GitHub CI. Dated exact-head native harness evidence is recorded in PR #197 (13 December 2026); the current remediation head requires fresh checks.
- [ ] Task: Produce release attestations and Entire CLI provenance for an authorized release.
- [ ] Task: Verify the published release from an independent clean clone.

**Current limitation:** Historical remote CI and Codecov evidence exist. Current-revision checks, independent release verification and Entire CLI provenance remain separate acceptance requirements.

## P3 Hardened

**Phase state:** `planned`

- [ ] Task: Meet stable performance, fuzzing, security and supply-chain budgets.
- [ ] Task: Complete bridge, migration and deprecation policy.
- [ ] Task: Validate operational ownership, incident response and archival.
- [ ] Task: Phase verification and stable-release checkpoint.

## 7 December 2026 — single dependency-update authority (#84)

**Superseded 15 December 2026:** The historical instructions below to preserve
`renovate.json` exactly and review #194 separately are superseded by the
consolidated completion plan and PR #206. Both reviewed validator generations
accepted the revised configuration. PR #194 was closed as superseded at
2026-12-14T22:13:09Z; overlapping StepSecurity #192 was closed at
2026-12-14T15:39:07Z. Release and evidence requirements remain unchanged.

- [x] Replace the known failing scheduled self-hosted writer with the shared immutable read-only Renovate validator, and forbid competing Dependabot configuration in the repository contract. The existing hosted bot dashboard #178 (6 December) shows actual GitHub Actions, pep621 and git-submodule discovery; self-hosted run 47723817704/job 146317359719 failed at its missing action entry point. Preserve existing `renovate.json` exactly.
- [x] Nine isolated synthetic caller contract cases: reproduced the old gate failure; proposed helper passed all nine locally. Full Python 3.14 harness, formatting/type checks, actual reusable workflow invocation and receiving checks pending.
- [x] Integrate only after edithatogo/renovate-config#15 is received with exact workflow bytes, full checks pass, and current hosted provider scope and applicable manager coverage are confirmed. Review #194 separately; its dashboard-shape migration conflicts with current explicit configuration contract. Reconcile overlapping StepSecurity #192 without adding Dependabot. No historical Dependabot PR closure, publication, release, benchmark or evidence-level promotion.

**Historical checklist resolved:** Shared provider PR #15 merged at
`1625f6f5e8af9de00ca2ce9be929249a7dc6a3b1` on 7 December. The revised consumer
configuration passed actual strict validation run `49405915531`; its config and
workflow bytes matched the `79e2581` baseline; the later received shared-preset
configuration is separately verified above. Main `79e2581` passed the full harness,
quality and Codecov checks, and dashboard #178 confirms current manager discovery.
The old failed run and its once-pending statements above remain as dated history.
Primary readbacks are retained in `existing-receiving-main.json` and
`historical-pr-reconciliation.json` under `benchmark/evidence/all-tracks-2026-12-15`.

Codecov evidence remains independently recorded on #84: current receiving commit 470d6361ef0c50bf2331750a373cafac93dbb23c, Python job 143628821920 (90.14% coverage) and successful provider-issued patch status. Preserve the 90% threshold and existing scientific gates.

## Approved repository review remediation — 15 December 2026

- [x] Implement and validate the applicable correctness, provenance and engineering repairs in [the consolidated review plan](../../../docs/review-remediation-2026-12-15.md). The complete local and hosted harnesses passed on the recorded implementation tree. Final reception requires the enforced PR checks; empirical, independent and frozen-evidence gates remain unchanged.

## Remaining-work completion — 15 December 2026

Current Action majors, locked scene CI and a Renovate configuration accepted by both validator generations are consolidated. Release packaging now validates source-bound clean-clone evidence before writing archives. The SPDX dependency inventory follows the reviewed universal lock; actual installed packages remain in execution receipts. Authorized release attestations, Entire execution and independent published-release verification remain open.

Implementation and validation receipts are recorded in
[the consolidated completion plan](../../../docs/remaining-work-completion-2026-12-15.md).

## Current receiving and Entire preflight — 15 December 2026

- [x] Retain the actual initial PR #211 hosted CI, quality, browser and installed-wheel results at source `53efee37`, with its executed PR merge checkout recorded separately. The final follow-up head still requires its own protected checks.
- [x] Receive the narrowly reviewed shared privacy registry in repository-standards #463, verify its receiving-main tests and pin the immutable received action. The Pelican receiving scan remains an actual final-head check.
- [x] Download and verify the official Entire v0.14.0 runtime and refresh its generated Codex lifecycle hooks. Actual runtime status is enabled with no active session and `trust_review_needed`; local telemetry and automatic transcript uploads are disabled.
- [ ] Capture a real supported-agent session after hook trust review and verify authorized checkpoint transport. CLI availability and generated hooks do not establish session provenance or reconstruct earlier work.

Evidence: `benchmark/evidence/track-completion-2026-12-15/initial-hosted-engineering-receipt.json`,
`benchmark/evidence/track-completion-2026-12-15/privacy-provider-receiving-receipt.json`,
`benchmark/evidence/track-completion-2026-12-15/entire-runtime-preflight.json`.

## Consolidated finalization — 15 December 2026

- [x] Receive reviewed fixes, source-bound archive/application/mutation/publication receipts, the locked full harness and current hosted checks. Evidence: `benchmark/evidence/t00-t20-finalization-2026-12-15/`. Actual PR #251 receiving and its Linux/Mac artifact comparison are retained in `docs/evidence/t00-t20-closeout-2026-12-15/`. Empirical, human, publication and sustained-operation acceptance remains separate.

## Hosted analyzer and provider receiving — 15 December 2026

At source `ef77d632c81f6f14802b7234f79552ef8c8dd7da`, the configured
locked analyzers and security checks passed. Codecov accepted the explicitly
targeted upload and issued a successful patch check; its official YAML validator
accepted the unchanged 90-percent policy. Renovate 44.166.0 accepted the current
configuration in strict hosted validation. This completes only `T12-P2-W02` and
`T12-P2-W03` at E2. Exact run, job, source and artifact identities are retained in
`benchmark/evidence/t00-t20-finalization-2026-12-15/receiving-ef77d632/`.

The hosted Linux harness passed 2,469 tests and 58 subtests with 12 explicit skips
and 92.24-percent combined coverage. The separate Mac primary suite passed
2,464 tests and 58 subtests with 17 skips, then its repeated integration taxonomy
exceeded the 60-second watchdog. That failure is retained. A finite reviewed
repair and successful actual Mac/Linux comparison remain required. Release
attestations, a real authorized supported-agent Entire session and independent
published-release verification remain open; these two package closures do not
close P2, P3 or the programme.

## Repaired-source receiving completed — 15 December 2026

PR #251 at `4fae378cd413bda052c43f0c5f3639ce73fab2ef` passed all eight
protected checks. Actual run `49591985771` passed Ubuntu and macOS clean clones
and the separately hosted comparison. Both platforms passed all eleven taxonomy
categories; macOS integration took 66.226 seconds within the reviewed 180-second
watchdog. All eleven replay artifact pairs match byte for byte. The five
additional Mac skips are existing Linux-specific process/resource controls.

The original failed Mac execution remains unchanged. The successful receipts,
original logs and independently verified artifact bindings are retained in
`docs/evidence/t00-t20-closeout-2026-12-15/receiving-pr251/`. The normal merge
at `b62653069ac255ce2844ff41b142bf8f45564190` has the identical reviewed tree.
This resolves the development-source receiving gap above. Entire session and
transport, authorized release attestations and independent published-release
verification remain outstanding; evidence remains E2.

## Bootstrap integrity follow-through — 16 December 2026

- [x] Replace unfrozen version-only uv downloads with a reviewed wheel-only SHA-256
  allowlist and prove that changed bytes are rejected before installation.
- [x] Make the local bootstrap consume the existing project lock and pin the
  remaining adapter image inputs; qualify the actual hosted container build and
  smoke execution before claiming that runtime is usable.
- [x] Retain final-source harness, independent review and protected receiving
  evidence. Keep the existing full mutation qualification trigger when its
  workflow changes.

This engineering work implements D063 without changing dependency versions or
the frozen protocol. It does not satisfy release attestation, independent
published-release verification, Entire session or sustained-operation gates.

### Bootstrap advisory correction — 16 December 2026

D062 supersedes the version-preservation sentence above for the unfrozen uv
bootstrap. The explicit dependency introduced by D063 exposed existing CA-trust
and entry-point installation advisories in uv 0.11.8.

- [x] Upgrade all unfrozen bootstrap and resolver-image pins to independently
  verified uv 0.13.15; preserve all received project locks and prove identical exported
  requirement, marker and hash sets. Retain focused and full-source validation.
- [x] Receive the patched candidate's own dependency review, container builds,
  Linux/macOS checks and protected integration. Do not reuse old uv execution as
  evidence of the replacement or suppress the original advisory failure.
- [!] The two r10 workflow installers remain active with uv 0.11.8. Automatic
  approval review rejected stopping those named workflows without explicit
  authority. Obtain the concrete workflow-hold decision, then record actual
  state/run inventory and govern a distinct safe receiving protocol.

The [remediation record](../../../docs/bootstrap-security-remediation-2026-12-16.md)
states the exact affected workflow IDs, unchanged freeze and restoration scope.
This unresolved operational control is not a passing exception.

### Received-source reconciliation — 16 December 2026

PR #257 at `b30a18dc31a05bee28e71a00d177d3c384683f66` received new version
metadata, CLI logging and T09 computation work while this change was under
review. The combined PR #256 source has its own
[protected reception record](../../../docs/repository-reception-2026-12-16.md),
binding the reviewed head, executed merge tree and actual receiving evidence.
The received project locks, all 61 frozen study inputs, phase states and
scientific gates remain unchanged. Earlier receipts retain their original scope.
