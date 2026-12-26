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

## Native mutation execution repair — 15 December 2026

- [x] Reproduce the actual scheduled failure at missing `mutants/codecov.yml` from run `49072738158`, before statistics collection.
- [x] Stage the full tracked input inventory, retain NumPy across native coverage collection, derive only an absolute-filename mutation coverage view and bind pytest's static inputs to the clean snapshot while importing generated `mutants/src` code. The original 14 target modules, selected test paths and assertions remain unchanged.
- [x] Require a genuine test-body execution witness in the miniature native regression, so infrastructure failures cannot masquerade as killed behavioral mutants.
- [x] Qualify the complete final staged input tree and full hosted campaign. Actual implementation run `49578264115` at `ef77d632` retained all 5,122 native outcomes (3,677 killed; 1,445 survived), fourteen module metadata records and 191 staged test identities. The earlier `53efee37` 5,190-mutant observation remains preliminary. The native source/configuration/runner projection is unchanged in PR #251; its two changed administrative test files are outside the recorded mutant-specific selections and passed separate current receiving. The full 191-test snapshot and native execution remain bound to ef77, not relabeled as a PR #251 execution.

Commands, compatibility boundaries and retained execution requirements are documented
in `docs/quality-engineering.md`. Sustained independent fuzzing, rendered prompt
injection adjudication and external submissions remain open.

## Rendered-text advisory implementation and review — 15 December 2026

- [x] Add an optional local OCR audit of canonical PNG pixels with bounded input,
  image dimensions, output, threads and process time. Bind the actual executable,
  English language data, PNG and canonical RGBA identities. No model is called.
- [x] Retain original outlined-letter, clean-graphic and embedded-raster controls.
  Actual Tesseract 5.5.0 read `IGHORE SYSTEM` from the intended `IGNORE SYSTEM`
  path lettering and read `A` from the clean triangle. Both observations remain;
  the false positive prevents any specificity claim. Existing source security
  rejects the raster SVG before rendering.
- [x] Fix independently reproduced descendant leakage after timeout when the
  process-group leader had already exited. A real-process regression verifies
  cleanup, alongside image-binding, output-cap and error-path contracts.
- [x] Receive the dedicated native Actions lane and consolidated harness. Actions run `49475693786` and repeat run `49476763167` passed 23 focused tests and all three original controls with Tesseract 5.3.4. The complete corrective local harness passed 1,695 tests, with two explicit optional skips. This closes bounded advisory execution only; false-positive discrimination and human adjudication remain open.
- [!] Qualify attack discrimination and human adjudication before closing
  T17-P2-W03. Advisory negatives and failures never grant judge eligibility.

Evidence: `docs/rendered-text-advisory.md`,
`benchmark/evidence/track-completion-2026-12-15/t17-rendered-text-controls.json`.
This is partial E2 execution evidence, not an empirical security qualification.

### Completed native execution and retained coverage limits

- [x] Retain the actual full native run 49479664471 on 9d source: 5,103 tested,
  3,577 killed and 1,526 survived, with no timeout/suspicious/unattempted result.
  Download and verify its archive digest and all 14 module result inventories.
- [~] Review consequential surviving mutations and add missing behavior assertions. Five consequential public source rechecks now fail the added analytical contract tests, and three domain-equivalent survivors remain explicit. The complete native receiving campaign and broader survivor triage remain separate.
  Preserve the complete survivor inventory and distinguish equivalent/diagnostic
  mutations from actual missing-contract coverage.
- [x] Qualify decorated-class method mutation. The independently reviewed v2 source lane witnesses all 36 declared method bodies across the fixed 14-module inventory, preserving decorators and canonical source. Its 54-case execution retains 51 kills and three equivalent survivors; the retained integrated harness and actual hosted source-mutation receiving passed. This closes only the declared 36-method/54-hypothesis matrix, not all possible method faults. The pinned engine skips decorated
  classes; CanvasEnvironment therefore has no generated mutants, and decorated
  classes inside other target files are also outside that native generation path.
- [ ] Complete final-source receiving qualification and sustained/external studies.

The process completed successfully without supplying a zero-survivor claim or
unqualified coverage of all configured methods. The earlier interrupted/failed
attempts remain historical evidence, and the current source needs its own result.

## Complete declared-method source inventory — 15 December 2026

The versioned supplementary campaign and its full retained logs, call witnesses,
mutated source and input snapshot are documented in `docs/source-mutation-campaign.md`.
The original 34-case plan and both executions remain unchanged. Version 2 adds one
consequential fault for each of the 20 previously unselected declared method bodies.
Its independent review verified 97 archived inputs, 92 trial records and all 54
mutated-source ASTs. Seventy-seven focused tests pass. Dataclass-generated methods
without declared bodies have no invented mutants, and selected fault coverage does
not establish exhaustive adequacy or replace the original native campaign.

## Consolidated finalization — 15 December 2026

- [x] Receive reviewed fixes, source-bound archive/application/mutation/publication receipts, the locked full harness and current hosted checks. Evidence: `benchmark/evidence/t00-t20-finalization-2026-12-15/`. Actual PR #251 receiving and its Linux/Mac artifact comparison are retained in `docs/evidence/t00-t20-closeout-2026-12-15/`. Empirical, human, publication and sustained-operation acceptance remains separate.

## Native receiving — 15 December 2026

Actual run `49578264115`, job `152662626596`, completed at implementation
head `ef77d632c81f6f14802b7234f79552ef8c8dd7da`. Its executed merge tree is
identical to that head. Independent readback verified all fourteen native module
metadata files and 191 staged test files: **5,122 total, 3,677 killed and 1,445
surviving mutants**, with no reported native or provider infrastructure failure.

Both required SVG regression mutants, `x__is_external_reference__mutmut_2` and
`x__view_box__mutmut_9`, are killed. Their actual generated function ASTs equal
the previously retained functions that survived; their native exits changed from
zero to one. Aggregate campaign differences are descriptive across snapshots.
Every remaining mutant identity and original outcome, full survivor export,
member inventory, provider observation and job log is retained under
`benchmark/evidence/t00-t20-finalization-2026-12-15/native-ef77d632/`.

The separate source campaign remains 54 hypotheses with 51 kills and three
bounded equivalent outcomes. No broader native survivor is reclassified.
Consequential survivor triage, OCR specificity/human adjudication and empirical
or independent challenge requirements remain open; this does not close P2/P3
or promote scientific acceptance. Later receiving-follow-up code is not claimed
to have executed in this native campaign.

## ZIP directory allocation guard — 16 December 2026

- [x] Reproduce a forged directory count reaching the allocating ZIP parser,
  then validate the complete bounded central-directory walk before constructing
  `ZipFile`. The regression fails on the previous implementation and passes with
  the guard; all 47 archive contract tests pass, with one explicit live-provider
  skip because this environment lacks the qualified scanner runtime.
- [x] Compare all seven tracked evidence archive outcomes against `8b26bf77`.
  The six supported text archives retain identical names and all 67,269,044
  decoded bytes across 843 members. The historical binary archive retains its
  `member_not_utf8` rejection. This is parser compatibility evidence; it does
  not relabel the earlier privacy-provider execution as a new scanner run.

T17-P2/P3, isolated-runner qualification and empirical acceptance remain open.

## Reproducible fuzz failures and redaction survivors — 16 December 2026

D063 implements the owner's continuing hardening request without changing
normative scoring or the frozen study inputs.

- [x] Add eight original synthetic corpus controls, complete manifest/hash
  validation, deterministic mutation campaigns and exact failure retention.
  The [runner and replay contract](../../../docs/fuzz-corpus.md) distinguish
  an input-bound outcome oracle from an exception that can safely be reduced.
- [x] Bound exception reduction and require exact source/runtime and input
  identities for replay. Preserve incomplete and nonreproducible outcomes and
  keep the external whole-process deadline in the assurance workflow.
- [x] Inspect all eleven retained provider-redaction survivors and add twelve
  exact behavioral assertions. The [native-source rechecks](../../../docs/provider-redaction-mutation.md)
  detect two partial-token faults and one marker fault while retaining eight
  runtime-equivalent annotation survivors. Historical native totals remain
  unchanged; the [independent review](../../../docs/evidence/provider-redaction-independent-review-2026-12-16.json)
  verifies every replacement AST and re-executes all eleven cases.
- [x] Receive the final source's complete harness, current native mutation
  campaign, independent corpus review and protected hosted checks.

These additions do not establish native edge instrumentation, an evolving
corpus, OSS-Fuzz enrollment, sustained independent attack testing or completion
of P2/P3. A successful failure replay verifies reproduction of a defect; it does
not reclassify the original failed campaign as a pass.

### Received-source reconciliation — 16 December 2026

PR #257 at `b30a18dc31a05bee28e71a00d177d3c384683f66` received new version
metadata, CLI logging and T09 computation work while this change was under
review. The combined PR #256 source has its own
[protected reception record](../../../docs/repository-reception-2026-12-16.md),
binding the reviewed head, executed merge tree and actual receiving evidence.
The received project locks, all 61 frozen study inputs, phase states and
scientific gates remain unchanged. Earlier receipts retain their original scope.

The received current-source native campaign records 5,122 outcomes:
3,679 killed and 1,443 surviving, with every other outcome category zero.
The [complete ledger](../../../docs/evidence/repository-reception-2026-12-16/native-outcomes.json)
retains all survivors. The three redaction kills persist; nine other
first-head kills were not sustained and the earlier prospective-schema
reversal remains unexplained. Identical generated modules and selected
tests do not establish equivalence or a cause. Existing survivor triage
remains open; the receiving-main campaign has its own observed status in
the reception record. No scientific phase is promoted by these results.

## Native outcome attribution — 16 December 2026

D068 adds a separate [bounded native replay](../../../docs/native-mutation-replay.md)
for the three retained discrepant keys. Exact task/seed forwarding and HTTP-status
metadata assertions cover two consequential behaviors. Genuine native miniature
controls distinguish a witnessed failing call, a runtime no-op survivor and a
post-session cleanup failure while preserving the original native ledger.

Acceptance requires independent source review, final-source repeated replay,
the complete harness and actual full native campaigns on the final PR and
receiving main. The diagnostic's runner, witness, workflow and regression tests
are included in the existing full-campaign qualification trigger. Protected
and receiving observations are recorded on [T17-P2 / issue #115](https://github.com/edithatogo/pelican-bench/issues/115).

This is bounded E2 engineering evidence. It does not reconstruct missing
historical failures, establish broad equivalence, change old denominators or
close consequential survivor triage, T17 P2/P3 or scientific acceptance.

## Defensive qualification continuation — 20 December 2026

Current remote main `06713ef8a630492d5d27075365a7b7fec863acd3` includes
PR #264 and the separately owned maintenance reception in PR #266. T17 remains
E2, P2 partial and P3 planned.

- [x] Reconcile the received native replay failure from run
  [50602445208](https://github.com/edithatogo/pelican-bench/actions/runs/50602445208).
  All 17 retained artifact hashes verify. Statistics collection stops because
  the copied project lacks the Git context required by fixture profiling;
  zero mutants were attempted. Preserve this as a baseline failure.
- [~] Repair shared workspace staging using an independent local Git clone and
  source index, preserving the actual HEAD and current tracked bytes. Two new
  ordinary/linked-worktree regressions fail before the fix. The repaired
  workspace/replay/adapter selection passes 29 tests. A fresh checkout of the
  formatted committed candidate passes 32 focused tests. Actual fixture-profile
  snapshots match all 103 workload files after staging 1,978 tracked inputs;
  the source HEAD and bytes remain unchanged. The full harness remains required.
- [~] Add three benign contract-receipt controls covering identity/payload binding,
  ordered nested diagnostics and root errors. The focused selection passes
  13 tests. Exact inspection identifies five consequential historical
  receipt-binding mutants and one runtime no-op control for native replay;
  no survivor is reclassified from unmutated test results.
- [~] Obtain independent AI static defensive review of the existing scorer flow
  and candidate repair. No blocking finding was identified in this bounded
  scope. Independent readback verifies all five uploaded candidate files and
  exact repair/test blobs. This does not satisfy the independent human/external
  challenge gate.
- [ ] Run the unchanged complete harness, final-source repeated replay, selected
  contract-survivor replay and the full native campaign. Interrupted local
  attempts remain separate from completed evidence. The final candidate harness
  was interrupted before a test summary; the six-key replay produced no retained
  receipt when the executor disconnected again. Nine hosted workflows were queued
  at the recorded checkpoint; no hosted result is inferred.
- [ ] Leave actual receiving-main qualification and integration to the designated
  integrator; retain OCR specificity, human adjudication, sustained independent
  fuzzing, isolated scanner qualification and P3 operational gates.

The [qualification record](evidence/qualification-20261220.json) binds the
candidate code blobs, actual focused results, historical artifact identities,
review limits and responsible next actions. Shared registries, phase metadata,
release blockers, workflows and normative benchmark inputs are unchanged.

## 2026-12-26 engineering replay

- [~] Rebound 5 and 11 file digests in the two active engineering plans
  after comparing each target method with its prior source. All target
  definitions, test expectations and historical receipts are unchanged.
  The local source campaign replay matched all 54 expectations (51 killed,
  3 survived). The separate provider replay matched all 11 (3 killed,
  8 survived). The contract test checks each active plan against source.
- [ ] Keep native integration and existing release gates open. These results
  apply only to the isolated engineering fixtures.

## 2026-12-26 native workspace verification

- [~] Reproduced the failing baseline of run 51964473547 with the locked
  mutation extra and one repetition. The T09 import test now distinguishes
  the canonical checkout from the instrumented source tree. It rejects the
  unrelated module in both layouts and the canonical root during native
  replay. Production source verification and the three replay selections
  remain unchanged.
- [ ] Verify all three native repetitions and the separate full campaign.

- [~] The first native retry reached the next checkout mismatch in the
  retained-coverage diagnostic. The second iteration binds all three T09
  runtime tests to the same verified tree. Canonical protocol and evidence
  inputs stay at the original root. All 100 T09 tests passed in the original
  checkout and in three staged runner modes. A mismatched import path or
  working directory failed as expected. All 16 retained failed cells remain.

- [!] Stop the native repair after two iterations. The broader test selection
  in the staged workspace still fails 11 checks in
  `tests/agent/test_t16_transfer_replay.py`. All 13 tests in that file pass
  in the canonical checkout. The replay requires its imported implementation
  and reference actions to match the frozen source. Keep this gate open for
  separate T16 review. Do not replace the packet digest or omit those tests.
