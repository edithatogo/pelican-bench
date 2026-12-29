# Implementation plan

## Receiving reconciliation — 15 December 2026

PR #245 was received as main `79e2581` after the protected checks passed.
Its final source passed actual Linux/macOS clean-clone harnesses and deterministic
artifact comparison, and received main passed the full Python 3.14 harness.
The preceding pending-source wording is superseded for that development source.
See `benchmark/evidence/all-tracks-2026-12-15/existing-receiving-main.json` and the
linked cross-platform receipt. PR #246 requires its own final-source checks.
No GitHub release existed at the fresh all-tracks preflight. Exact-tag publication,
attestations, independent study reproduction and sustained release history remain
separate acceptance requirements.

## P0 Contract

**Phase state:** `complete`

- [x] Task: Define scope, MoSCoW requirements and acceptance criteria.
- [x] Task: Record architecture, dependencies, risks and score-compatibility class.
- [x] Task: Create remote-ready parent and phase issue definitions.
- [x] Task: Phase verification and checkpoint. Evidence: `src/pelicanbench/drift.py`, `docs/maturity-model.md`, `docs/release-policy.md`.

## P1 Prototype

**Phase state:** `complete`

- [x] Task: Implement the smallest end-to-end vertical slice.
- [x] Task: Add deterministic fixtures and documented failure cases.
- [x] Task: Integrate schemas, provenance and a CLI or adapter boundary.
- [x] Task: Phase verification and checkpoint. Evidence: `src/pelicanbench/drift.py`, `docs/maturity-model.md`, `docs/release-policy.md`.

## P2 Validated

**Phase state:** `partial`

- [x] Task: Add independent, adversarial or property-oriented validation.
- [x] Task: Measure uncertainty, repeatability and known limitations.
- [x] Task: Add complete deterministic local release packaging and an aggregate QA receipt.
- [x] Task: Reproduce through the project harness and update evidence. The corrective source passed the complete local harness; `benchmark/evidence/track-completion-2026-12-15/receiving-correction-review.json` binds its tree and log. Empirical and published-release acceptance remain separate.
- [ ] Task: Phase verification and validated checkpoint.

**Current limitation:** Drift and release contracts exist; multiple production releases are needed for operational validation.

## P3 Hardened

**Phase state:** `planned`

- [ ] Task: Meet stable performance, fuzzing, security and supply-chain budgets.
- [ ] Task: Complete bridge, migration and deprecation policy.
- [ ] Task: Validate operational ownership, incident response and archival.
- [ ] Task: Phase verification and stable-release checkpoint.

## Approved repository review remediation — 15 December 2026

- [x] Implement and validate the applicable correctness, provenance and engineering repairs in [the consolidated review plan](../../../docs/review-remediation-2026-12-15.md). The complete local and hosted harnesses passed on the recorded implementation tree. Final reception requires the enforced PR checks; empirical, independent and frozen-evidence gates remain unchanged.

## Remaining-work completion — 15 December 2026

The consolidated completion pass addresses dependency, runtime and release-evidence defects in one integration. Scientific maturity, immutable runtime, external release and independent-reproduction requirements remain unchanged.

Implementation and validation receipts are recorded in
[the consolidated completion plan](../../../docs/remaining-work-completion-2026-12-15.md).

### Immutable publication repair — 15 December 2026

The tagged release workflow now preflights local names and existing remote asset
digests, reuses identical assets, uploads only missing assets without replacement,
and verifies the intended remote inventory after writing. The complete package is
also retained in a deterministic archive with nested paths and its SHA-256
manifest. Distribution checksums exclude their own output file.

Targeted validation: `tests/contract/test_immutable_release_publication.py` and
`tests/test_release_packaging.py`: **74 passed**. Ruff passed for both publisher
and packaging scripts and the new contract tests. The tests cover collisions,
conflicting existing bytes, idempotent retries, partial uploads, read-back
tampering, authentication failures, unsafe version paths, incomplete or changed
checksum inventories, and nested archive checksum verification. Independent review
identified the unsafe prefix and unchecked manifest; both were fixed, including
the existing omission of nested checksum manifests from the outer manifest.
Failures while enumerating asset directories also replace any stale successful
publication receipt with an explicitly unverified failure receipt.

This is E2 fixture evidence. No GitHub release or tag was created or modified by
the implementation pass. Full-harness reception, an actual immutable release,
remote attestation evidence, and independent reproduction remain explicit gates;
P2 and P3 are not promoted by this repair alone.

The actual initial PR #211 clean-clone workflow `49459846050` passed on Linux and
macOS, with 1,552 tests and three explicit skips on each platform. Downloaded
artifact digests, complete harness logs and all eleven replay artifacts were
reverified against the actual detached merge checkout `eb12141b`. Both platforms
produced the same replay manifest and result hashes despite their observed native
environment differences. This is committed development-source E2 reproduction,
not an independently controlled study or verification of a future published tag.
See `benchmark/evidence/track-completion-2026-12-15/initial-clean-clone/receipt.json`.

## Repository standards maintenance — 15 December 2026

The owner requested the shared self-maintenance setup, including deterministic
and agentic PR management. This work package installs the components described
in [the maintenance runbook](../../../docs/repository-maintenance.md).

- [x] Adopt the shared Renovate preset with a quality-tool patch/pin auto-merge allowlist and preserve existing required checks.
- [x] Update the pinned conflict observer and replace the rejected public `pull_request_target` event.
- [x] Install deterministic PR/CI intake and bounded agent handoffs from the reviewed central source.
- [x] Verify the adapter, source bindings and negative cases: 44 local contract tests, 11 central planner tests and 36 central intake tests passed on the pinned source. Independent agent review closed the native hold, dependency-scope, intake fairness and cursor error-path gaps. The fairness regression runs against the actual pinned collector.

Initial setup qualification completed with `HARNESS_OK` after the execution
runtime was restored following an initial exit 137. The receiving PR must pass
the full harness and other required checks on its final reviewed commit before
merge.
Its PR and merge commit workflow records retain the final qualification and
first receiving observer outcome; a green planner job alone is not operational
acceptance.

Unattended model execution remains unavailable in the shared shadow-only lane.
The queue records that no agent has executed it. Sustained maintenance history,
scientific validation and release acceptance retain their existing P2/P3 states.

## Consolidated finalization — 15 December 2026

- [x] Receive reviewed fixes, source-bound archive/application/mutation/publication receipts, the locked full harness and current hosted checks. Evidence: `benchmark/evidence/t00-t20-finalization-2026-12-15/`. Actual PR #251 receiving and its Linux/Mac artifact comparison are retained in `docs/evidence/t00-t20-closeout-2026-12-15/`. Empirical, human, publication and sustained-operation acceptance remains separate.

## Homepage and broader standards adoption — 15 December 2026

The owner requested homepage maturation, community standards, OpenSSF, ALint,
RepoHealth and FAIR, then asked which other estate standards apply. The scoped
[adoption matrix](../../../docs/repository-standards.md) records the central
source revision, observed settings, implementation and outstanding requirements.
The existing scientific evidence levels and release blockers remain unchanged.

- [x] Receive the revised homepage, safe locked quick start, complete community
  guidance/forms, full selected licence and accurate citation/CodeMeta metadata.
- [x] Receive the pinned community/ALint/RepoHealth checks, isolated Scorecard,
  dependency review, Security Insights and job-level permission changes after
  independent review and actual receiving checks.
- [x] Verify rights-aware RO-Crate metadata and the reproduction script's final
  manifest ID, retaining byte-level comparison and the frozen protocol check.
- [x] Separate build validation from privileged publication and reject release
  metadata or source/artifact handoff disagreement without altering old tags.
- [x] Record the provisional FAIR4RS/ARDC assessment and central registry opt-in;
  reconcile actual hosted checker results before any validation or acceptance.
- [x] Receive the owner's requested advanced assurance: generated safety/state
  properties with recorded seeds/example statistics, process-bounded multi-seed
  fuzzing, retained native mutation results and separately bounded CPU/memory
  profiling. Preserve the existing T17 survivor and decorated-class limitations.
- [x] Migrate to one tag-derived Python version authority with a compatibility
  decision, generated metadata and actual installed-package checks.
- [ ] Complete the F05 release contract with a resolved SBOM, fresh vulnerability
  audit, independent attestation verification and a reproducibility comparison
  for an actual authorized release.
- [ ] Complete dependency-writer reconciliation: retain the demonstrated
  historical root-Python Renovate vulnerability intake, qualify current
  leaf/npm coverage and coherent uv wheel-hash/installer/image refresh,
  then verify one commissioned security-update writer per scope while
  preserving alerts and protection. Record actual settings, proposal and
  receiving behavior, and duplicate-PR disposition; configuration validation
  alone is insufficient. See the [current intake evidence](../../../docs/repository-reception-2026-12-16.md#dependency-writer-evidence).
- [ ] Verify a persistent archival deposit and software-registry listing before
  publishing identifiers or claiming preservation.
- [ ] Qualify structured CLI event logging and sustained maintenance/retention
  observations against the applicable central contracts.
- [ ] Qualify representative versioned performance budgets and noise tolerances;
  retain T17's consequential mutation-survivor and sustained fuzzing requirements.

These engineering additions do not complete P2/P3, claim a Best Practices badge,
establish a SLSA level, or authorize empirical benchmark promotion. Local results,
hosted configuration and observed receiving execution retain separate evidence.

The central FAIR opt-in and exact historical nonsecret review were received in
[repository-standards PR #500](https://github.com/edithatogo/repository-standards/pull/500)
at `44d047c547f64f36072c2dfef24f0e28db2ce93d`. The consumer pins that received
policy and retains its [reception record](../../../docs/evidence/privacy-policy-reception-2026-12-15.json).
FAIR status remains `requested` centrally and provisional locally. The
[advanced-assurance execution](../../../docs/evidence/assurance-depth-2026-12-15/positive-execution.json)
and independent review are local observations; final consumer reception and the
remaining performance, mutation and preservation requirements stay explicit.

### Current engineering receiving

PR #251 passed the protected checks and both actual clean-clone jobs; the
separate comparison and independent readback verified the retained replay
bytes. The [row-by-row review](../../../docs/evidence/t00-t20-closeout-2026-12-15/t20-standards-independent-review.json)
and [checklist reconciliation](../../../docs/evidence/t00-t20-closeout-2026-12-15/checklist-reconciliation.json)
closed six bounded receiving rows at that revision. All twelve original appendix
obligations remain present; the 16 December implementation below advances one
additional bounded obligation.

The historical bootstrap differences in mutation/privacy/Renovate inputs retain
their separate current qualification. The repaired profiler has its own actual
positive and negative executions; earlier timing observations remain bound to
their historical source. The FAIR badge-consistency scan remains failed, and
the central requested/local provisional statuses remain unchanged. These are
completed engineering receipt reconciliations, not new performance, FAIR,
scientific, published-release or sustained-operation acceptance.

## Continued engineering — 16 December 2026

The [implementation and review record](../../../docs/t09-t20-implementation-2026-12-16.md)
records the tag-derived version migration, actual distribution/install qualification,
release citation generation, auxiliary lock compatibility and opt-in CLI lifecycle
logging. The original CLI and both qualification workflows retain their exact r10
frozen bytes. The separately generated renderer conformance record binds the new
build metadata without replacing historical T14 evidence.

The version-authority appendix obligation is implemented and locally qualified;
its final source must also pass the normal protected receiving checks. Structured
logging has a tested local producer, consumer and count/age retention policy, while
the original combined logging/sustained-observation obligation remains open. No
published release, persistent deposit, security-writer reconciliation, sustained
maintenance history or representative performance budget is inferred. P2 remains
partial, P3 planned and evidence E2.

The 15 December archive proposal is historical and unapproved. This additional
implementation changes its source bindings; it cannot be applied unchanged.

## Agent skill dependency reconciliation — 16 December 2026

The owner requested dependency-managed updates for Conductor, Ponytail and
first-party skills, then authorized implementation through the existing tracks.
This consumer work package covers the already installed Conductor submodule
and its six PelicanBench adapters. Shared policy and other skill distributions
are owned by repository standards; they are not represented as installed here.

- [x] Extend the existing refresh/check helpers with a read-only update proposal,
  indexed-gitlink and clean-checkout binding, complete upstream and local adapter
  hash inventories, and a source-bound independent review receipt.
- [x] Verify refusal of gitlink-only updates, metadata-only repins, unreconciled
  local edits, source drift, missing provenance, unsafe review paths and stale
  review claims with `tests/test_conductor_install.py`.
- [x] Inspect the actual `f06add33` to `6e8f9a86` source delta: eleven setup
  catalogue URL corrections; no primary skill prompt changes. Preserve every
  local skill body and prepare the corresponding provenance update.
- [x] Obtain independent review of the exact source delta, retained adaptations
  and implementation; record its actual disposition in
  `.conductor/vendor/REVIEW.json` and bind the receipt in the lock.
- [x] Qualify the reviewed implementation through the complete hosted harness
  and all eight protected checks at `0d07545312cfb299b96bf2f5bc507058e03447b3`.
- [x] Publish the reviewed change as
  [PR #255](https://github.com/edithatogo/pelican-bench/pull/255), whose current
  required checks and receiving-main jobs are the authoritative reception record.

The [hosted harness](https://github.com/edithatogo/pelican-bench/actions/runs/49676833121)
reported 2,519 passing tests, 12 explicit skips, 58 passing subtests and 92.24%
branch-aware coverage. The
[Ubuntu clean-clone run](https://github.com/edithatogo/pelican-bench/actions/runs/49676832929)
also passed, including the synchronized Conductor provenance check. These
results qualify the unchanged implementation after the final local harness
attempt was terminated by the environment with exit 137; the terminated attempt
is not counted as a pass. The
[live PR checks](https://github.com/edithatogo/pelican-bench/pull/255/checks)
must qualify the final documentation head, and receiving-main results must be
verified after a protected merge before claiming reception. This entry does not
preclaim that merge or a future commit SHA.

Evidence and the update procedure are in
[Conductor provenance](../../../.conductor/vendor/UPSTREAM.md) and
[the maintenance runbook](../../../docs/repository-maintenance.md#conductor-skill-updates).
The existing P2/P3, scientific promotion, release and sustained-operation gates
retain their current states. No unattended model worker or second dependency
writer is introduced.

## Continued standards hardening — 16 December 2026

The owner requested continued implementation through GitHub. D063 scopes the
work to bootstrap integrity and deeper assurance on the current received source.
The original twelve standards obligations above remain present.

- [x] Enforce reviewed uv wheel hashes in unfrozen CI and local setup, qualify the
  remaining digest-pinned adapter container, and preserve the received project locks.
- [x] Add bounded replayable synthetic fuzz failures and reduction with explicit
  exhausted-budget outcomes, then run the corpus in the existing assurance lane.
- [x] Recheck consequential provider-redaction survivors using the existing
  witnessed source-mutation runner and retain all equivalent outcomes.
- [x] Receive independent review, the complete native harness, protected checks
  and actual receiving execution for the final implementation source.

Received PR #257 completes the version-authority migration and implements
opt-in CLI logging. The full F05 published-release contract, dependency-writer
commissioning, persistent deposits, sustained logging/retention observations and
representative performance budgets remain open. T12/T17/T20 remain E2; their
P2/P3 and scientific acceptance states do not change.

### Advisory-driven bootstrap follow-up — 16 December 2026

- [x] Apply D062's uv 0.13.15 correction to the unfrozen installer and image
  paths, retain the actual dependency-review failure, and qualify the new tool
  against unchanged dependency closures and all 61 frozen protocol files.
- [x] Verify final patched-source and receiving execution before closing this
  bounded engineering correction.
- [!] Retain the two active frozen uv 0.11.8 installers as an unresolved security
  issue. Their proposed workflow-state hold was not approved or applied;
  explicit authority for those named operations and a governed replacement
  procedure remain separate requirements.

See [the remediation and restoration proposal](../../../docs/bootstrap-security-remediation-2026-12-16.md).
This adds no advisory waiver, second dependency writer, scientific promotion or
claim of sustained operation.

### Received-source reconciliation — 16 December 2026

PR #257 at `b30a18dc31a05bee28e71a00d177d3c384683f66` received new version
metadata, CLI logging and T09 computation work while this change was under
review. The combined PR #256 source has its own
[protected reception record](../../../docs/repository-reception-2026-12-16.md),
binding the reviewed head, executed merge tree and actual receiving evidence.
The received project locks, all 61 frozen study inputs, phase states and
scientific gates remain unchanged. Earlier receipts retain their original scope.

## Bootstrap update preparation — 16 December 2026

D065 scopes a bounded continuation of the existing dependency-writer obligation.
The [bootstrap procedure](../../../docs/bootstrap-updates.md) prepares coupled
installer/image updates without installing them or accepting its own proposal.

- [x] Discover the current bootstrap requirements with a restricted Renovate
  manager; group related PyPI/container candidates and preserve review gates.
- [x] Prepare a source-bound offline update proposal and reject partial updates,
  malformed metadata, digest/platform disagreement and unsafe input/output paths.
- [x] Complete independent source review and focused tests, including actual
  Renovate manager extraction and a no-change replay of current official metadata.

[PR #260](https://github.com/edithatogo/pelican-bench/pull/260) carries this bounded
implementation. Its full harness, final-head protection and receiving-main checks
are separate acceptance requirements; this source checkpoint does not preclaim
those run results. The local diagnostic harness retained one 120-second numerical
simulation timeout alongside 2,759 passes and 58 passing subtests. Neither the
numerical implementation nor its assertions were changed to resolve that result.

Current leaf/npm intake, actual hosted writer commissioning and duplicate-writer
reconciliation remain open in the original acceptance row. The project locks,
all r10 study inputs, frozen workflow holds, P2/P3 and scientific gates retain
their existing scope. A current-version dry run is not evidence of a future
version update, supported-platform installation or sustained operation.

## Bounded local test feedback — 16 December 2026

Issue #168 is the current engineering work package. It qualifies an opt-in,
serial profile for the existing public SVG, namespace and canvas tests. Full
CI, coverage, mutation, frozen inputs and scientific promotion remain unchanged.

- [x] Add explicit local selection with conservative cache invalidation and
  actual collection/execution counts; distinguish no-change feedback from a pass.
- [x] Measure ordinary, learning, warm and changed-source runs; retain failing
  controls and fixture/inventory invalidation evidence from an isolated copy.
- [x] Assess import time, sampling, mutation, benchmark and coverage-core tools
  against the current runtime; record measured trials and bounded exclusions.
- [x] Obtain independent review and run the full local harness; retain the
  repaired binding failure, two terminated attempts and separate scoped checks.
  The local executor did not complete the entire harness.

Protected PR and receiving-main acceptance is recorded on
[issue #168](https://github.com/edithatogo/pelican-bench/issues/168) only after the
complete unchanged hosted harness and required checks pass. Local selection,
partial validation and retained counts do not substitute for that acceptance.

This is developer-feedback evidence. It does not qualify a representative
performance budget or complete T20 P2/P3.

## Community accessibility and dependency annotation — 16 December 2026

D067 selects the minimum received central accessibility control and a local
[accessibility statement](../../../ACCESSIBILITY.md). The FAIR action keeps its
executable pin and corrects only the version annotation to the actual upstream tag.

- [x] Add surface-specific guidance and navigation, then advance the independent
  community action pin while preserving maintenance authority and frozen inputs.
- [x] Qualify the new policy with its existing negative tests, the actual local
  consumer, independent source review and the unchanged complete harness.
- [x] Receive final-head protected checks and actual receiving-main community
  and FAIR observations; retain any unobserved updater refresh explicitly.

[PR #263](https://github.com/edithatogo/pelican-bench/pull/263) received at
`94c948fbd886afc16483ec0dd7f6cb1e7281ea30`. The complete local harness passed;
the selected central suite passed 80 tests and the actual receiving community
artifact passed all eight checks. The [receiving FAIR advisory](https://github.com/edithatogo/pelican-bench/actions/runs/49790126743)
ran successfully and observed repository, licence and citation recommendations.
It retained registry/checklist non-detections and a warning that recent README
changes might not yet be reflected. No hosted dependency-updater refresh or
new FAIR preservation qualification is claimed.

The [standards record](../../../docs/repository-standards.md#community-accessibility-follow-on--16-december-2026)
preserves historical assessment scope. Product accessibility, participant
acceptance, FAIR preservation, T20 P2/P3 and scientific promotion remain open.

## Shared maintenance observer — 20 December 2026

D069 moves the maintained observer and behavioral tests into the existing central
F03 adoption path. PelicanBench retains its configuration, thin caller and native
integration guards. [Producer PR #626](https://github.com/edithatogo/repository-standards/pull/626)
owns the shared implementation and generated-file contract.

- [x] Prepare the generated consumer configuration and reusable caller; preserve
  repository identity, all eight native check names, agent bounds and Renovate
  scope. Couple the conflict caller to the same source revision.
- [x] Obtain independent consumer review and pass all eight configuration guards.
  Confirm central behavioral coverage, including the six real-collector fairness
  cases, before removing the local implementation and duplicate tests.
- [x] Receive the producer and bind the final coupled consumer pin to
  `b95483b615841565708f3ae8c0439a4df4e037e0` from producer PR #626.
- [~] Qualify that final pin with the unchanged native harness and protected PR
  checks. Retain interrupted local runs explicitly.
- [ ] Verify actual receiving-main native checks and observer execution, then
  confirm the central drift check reports no managed-file changes.

Candidate `0f169f293d283956edcd10521a22a64db6084309` in
[PR #265](https://github.com/edithatogo/pelican-bench/pull/265) passed all eight
required native checks and the shared configuration validation. Its unchanged
[hosted Python harness](https://github.com/edithatogo/pelican-bench/actions/runs/50595890417/job/156119728109)
reported 2,735 passes, six skips, 11 passing subtests and 92.46% combined coverage.
Independent artifact review verified all six CI receipt bindings, including the
original coverage XML, and 22 Linux clean-clone integrity checks against the
reviewed merge tree. A further 49 cross-platform integrity checks verified both
clean-clone receipts and byte-identical replay artifacts; the macOS harness
reported 2,730 passes, 11 skips and 11 passing subtests with the same 92.46%
combined coverage. PR #265 was received at
`747c78a2deac3c3b5b9e7c59ee760e2ac22308a6` with the verified candidate tree
`0d477f7f3a348b855f73d65ac480d5e5e474ff98`. The interrupted local runs remain
retained; their missing tracebacks are not assigned a retrospective cause.
The producer was subsequently received by ordinary protected squash at the pin
above; its tree is `e6fc3e931fffb0b4d81aea5b914e9a7d376cf8fb`. Independent
integration review verified the combined central tree, and the consumer files
were regenerated from that clean received source. Final-pin candidate and
receiving-main observations remain separate requirements above; subsequent
results belong in the linked PR receiving records.

The [maintenance runbook](../../../docs/repository-maintenance.md) describes the
repeatable deployment commands and their limits. Native checks remain merge
authority. This migration does not commission an unattended agent or F03 writer,
change repository settings, resolve held research evidence or advance T20 P2/P3.

## Bounded acceptance follow-up — 20 December 2026

The [source-bound follow-up record](acceptance-2026-12-20.md) reconciles current
main, actual receiving runs, remaining owners and acceptance limits. The existing
#266/#626/#638 integrator retains the adopter and producer receiving work.

- [x] Refresh current main, track issues, receiving PRs, native runs and release
  inventory before selecting work; preserve all prior outcomes and phase states.
- [~] Validate the existing drift API's bin and threshold policy without changing
  valid-input arithmetic or frozen study inputs. Baseline: 15 failing new cases;
  corrected focused selection: 28 passes. Independent review found no material
  issues and passed the 23 new drift/retention cases. Complete candidate
  acceptance still requires the unchanged full harness and native checks.
- [~] Qualify partial local-retention failure and original-policy recovery through
  the existing public function. The full logging module passed 72 tests; complete
  candidate acceptance remains separate. Two local harness attempts retain
  executor interruptions without a complete test/coverage result.
- [ ] Receive the final candidate's native checks and independent integration.

The follow-up records exact remaining release, performance, retention and
reproduction gates and reuses their existing tools. It does not promote P2/P3 or
substitute development fixtures for published, scientific or sustained evidence.

## 2026-12-26 public maintenance follow-up

- [~] Reproduced the static checking and engineering plan mismatches on
  71457d35 and checked the T10 and T17 repairs separately. The installed
  maintenance queue stays in handoff mode.
- [!] The offline run of `bash scripts/harness.sh` passed 3,027 tests,
  skipped 6 and failed 6. The r10 adapter and runner bindings and T14
  toolchain lock require steward reconciliation. The bootstrap check
  also rejects the frozen adapter. No additional bootstrap drift is proven.
  No freeze, release or maturity status changes are authorized by this run.

## 2026-12-26 T09 receiving follow-up

- [~] Reconciled #292 and #293 at 502dae3. The maintenance receipt from run
  51966490918 identified failed native checks and had no open PRs or queued
  tasks. The T09 repair addresses CI and quality without changing protocol
  files or promoting the observer to a writer.
- [!] Native replay and the full mutation campaign require their own evidence.
  Keep the benchmark gates open until the hosted results are verified.

- [~] The r11 diagnostic repair passed 3,047 tests with six skips and
  92.79% branch-aware coverage. The locked free-threaded run passed 1,193
  tests with four skips. These apply to the diagnostic repair before the
  separate native workspace test correction.
