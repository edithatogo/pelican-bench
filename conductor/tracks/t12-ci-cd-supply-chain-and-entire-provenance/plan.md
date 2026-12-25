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

## Bounded T12 qualification — 20 December 2026

**State remains P2 partial, P3 planned and E2.** This record reconciles received
source `06713ef8a630492d5d27075365a7b7fec863acd3` (tree
`46019e352912c7f9183b730434bb7bf3c4950aa1`) and the existing T12 issues
[#87](https://github.com/edithatogo/pelican-bench/issues/87),
[#85](https://github.com/edithatogo/pelican-bench/issues/85) and
[#86](https://github.com/edithatogo/pelican-bench/issues/86).
The three nested engineering packages remain complete; the parent and both
remaining phases remain open.

The [receiving and capability observation](evidence-20261220/receiving.json)
records exact source blobs, run/job identities, provider log excerpts, artifact
metadata and limitations. Only T12 records are changed. The
[ownership table](../../../docs/repository-standards.md#further-standards-that-apply)
retains shared release authority and maintenance adoption with T20. F05/F06
producer work is not reimplemented or marked complete.

### Completed receiving inspection

- [x] Reconcile current remote main, open PRs, T12 issues, source records and the
  received repository-standards revision. No open PR existed at intake.
- [x] Read the actual current-main CI, analyzer and provider evidence. The
  [Python job](https://github.com/edithatogo/pelican-bench/actions/runs/50614561613/job/156178313701)
  reports 2,748 passed, nine skipped, 11 passing subtests, `HARNESS_OK` and
  92.46-percent combined line/branch coverage against the unchanged 90-percent
  gate. The static audit retains 82 warnings and zero errors.
- [x] Confirm actual locked analyzer, free-threaded, native, privacy and CodeQL
  outcomes. The
  [quality job](https://github.com/edithatogo/pelican-bench/actions/runs/50614561400/job/156178313131)
  records 974 free-threaded passes and five skips; Codecov issued success on the
  exact main commit. The mutation run retains its skipped full-mutmut job.
- [x] Read the active ruleset: the eight native required-check names remain
  unchanged and no bypass actor is configured. Seven names have successful
  current-main push observations; `audit` is absent from that push inventory.
  This PR still requires all eight applicable PR checks, including `audit`.
- [x] Preserve the scope of historical clean-clone evidence and the original Mac
  timeout. The current-main run inventory contains no clean-clone workflow run.
  CI artifact metadata was inspected; its ZIP bytes were not independently
  downloaded and verified in this inspection.

The received maintenance selection is
`b95483b615841565708f3ae8c0439a4df4e037e0`. Current-main observer and conflict
runs succeeded, and the two cancelled predecessors remain recorded separately.
T20's integrator owns the adoption receipt. This observation changes no shared
maintenance file or acceptance state.

### Local verification

- [x] Create a fresh complete clone and isolated worktree at the inspected main,
  initialize Conductor at `6e8f9a860bcdd6a2c423473c12e745200688c633`, and
  install the unchanged development lock with `uv sync --locked --extra dev
  --python 3.14`. The environment used Python 3.14.11 and uv 0.13.15.
- [!] The existing `scripts/verify_clean_clone.sh` attempt was interrupted when
  the executor disconnected. The
  [retained partial log](evidence-20261220/clean-clone-interrupted.log) ends at
  the syntax stage. No completion marker or clean-clone receipt exists. This
  attempt supplies no passing reproduction evidence.
- [!] The second attempt ran the existing worktree harness and returned exit 137
  after the executor disconnected. The
  [retained worktree log](evidence-20261220/worktree-harness-interrupted.log)
  records the killed pytest process. No completion marker or full-suite result
  was observed. Its cause is not established; it supplies no successful harness evidence.
- [x] Before the second disconnect, the native issue-manifest check verified
  28 tracks, 112 phases and five release blockers; the Conductor registry/status
  check and tracked-diff whitespace check also passed. Final evidence wording
  still requires the candidate PR's unchanged native checks.
- [x] Independent Conductor review of candidate
  `7f3135a296a132f69e87544f07e09e6b26ca7392` found no material issue. It verified
  the unchanged historical plan prefix, all recorded source identities, hosted
  observations and acceptance boundaries. The review is agent evidence, not
  human acceptance or an independent empirical reproduction. The final
  record/log delta and native checks remain part of this PR's concluding verification.

### Exact remaining acceptance gates

| Gate | Current observation | Responsible owner and next evidence |
| --- | --- | --- |
| Supported-agent Entire session | `entire` is absent from this executor. The Codex executable exists, but hook trust and a captured session were not verified. The 15 December CLI/status receipt is historical. | The supported-agent runtime owner must use an already approved environment with the CLI, review and trust lifecycle hooks, then retain a real subsequent session and its source/checkpoint binding. |
| Private checkpoint transport | Committed settings enable `push_sessions`; the earlier workspace's push-disabled local override does not establish this fresh checkout's configuration. No transcript was uploaded. | The repository/runtime owner must verify local privacy settings and an existing approved private destination before capture/transport, then retain actual transport and readback evidence. |
| Authorized release and supply-chain evidence | The authenticated release inventory is empty. The existing build/publish split, SBOM, checksums, handoff and attestation steps are implementation evidence. | T20's release owner must separately authorize an eligible release and satisfy the existing F05/F06 receiving requirements. This session does not create a tag or publish. |
| Native attestation verification | Installed GitHub CLI 2.46.0 returns exit 1 and `unknown command "attestation"` for `gh attestation verify --help`. | The independent receiving verifier needs an already approved environment containing a capable native verifier, actual published bytes and exact source/workflow/subject bindings. |
| Independent published-release reproduction | There is no published release to obtain or reproduce. A worktree harness or unsigned package cannot satisfy this gate. | The independent verifier must obtain the real release, verify its hosted provenance and artifact inventory, then perform and retain the fresh reproduction. |
| Frozen r10 installer containment | Workflow IDs 454574318 and 454480148 are still active and retain the frozen uv 0.11.8 installer. | The repository owner and T10 protocol owner must resolve the existing explicit hold decision and governed protocol renewal in the [bootstrap remediation record](../../../docs/bootstrap-security-remediation-2026-12-16.md). No setting or frozen byte was changed here. |
| P3 operational hardening | Stable performance/security/supply-chain budgets, migration/bridge acceptance, incident response, ownership, archival and a stable-release checkpoint remain planned. | T12's steward and T20's integrator must supply actual acceptance and sustained-operation evidence. Current CI success does not discharge those criteria. |

The inspected
[F05 contract at the received producer](https://github.com/edithatogo/repository-standards/blob/b95483b615841565708f3ae8c0439a4df4e037e0/docs/release-supply-chain-standard.md)
already requires a resolved release SBOM, a vulnerability database no older than
120 hours, exact artifact digests, independently verified hosted provenance,
two build comparisons or documented nondeterminism, and rollback instructions.
Reuse that contract. Its offline assembly remains held and cannot authorize
publication or establish a SLSA level.

### Bounded shared-owner follow-up

Static caller inspection found a helper-contract consistency improvement for
T20: `scripts/check_release_inputs.py::handoff_receipt` validates the declared
commit's format but does not itself compare it with the checkout validated by
`release_versions`. Both production workflow callers already check the
checkout, tag and `GITHUB_SHA` relationship. No current-workflow failure is
claimed, and no reproduction was executed. T20 can make the existing helper
enforce that identity directly and bind its existing fixture to its real commit
with one focused regression check. This PR does not edit that shared helper.

Score compatibility is unchanged. The normative benchmark, frozen inputs,
dependency locks, 90-percent coverage policy, native checks and prior failure
evidence retain their original bytes. Integration, branch pruning and archival
remain with the designated integrator.
