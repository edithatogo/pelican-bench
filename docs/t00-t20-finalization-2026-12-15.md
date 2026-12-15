# T00–T20 engineering finalization — 15 December 2026

**State: integration and receiving in progress.** This continuation starts from
PR #248 at `f646322ffa5336028079e8836720f1e0cc5caaf0`. It receives the reviewed
engineering changes and their evidence before reconciling completion states.
Applicable checks on the final integrated source remain required. Main PR #249
was received at `bee3e1cce466e16a0f79fbb9bc6a0d598b0758c5`; its source and
additional release obligations are being integrated before the new full harness.
Earlier f646 executions do not qualify those inherited changes.

## Changes being integrated

| Area | Change and purpose |
| --- | --- |
| Work accounting | Conductor status and release manifests count global and metadata-embedded phase packages. The f646-based preparation graph contained 28 tracks, 112 phases, 33 packages and five release blockers: **178 work items**; integrated views are regenerated from the authoritative registry. Regression cases cover empty, global, embedded and combined inventories. |
| Mutation runner | Two specific Bandit annotations document independently reviewed subprocess boundaries: fixed interpreter/arguments, canonical selectors, sanitized environment, resource bounds and cleanup. The executable AST and existing security baseline remain unchanged. |
| Supplementary animation | Receive the SVG/SMIL producer, capture helper, tests, qualification and recovery archive as the separate `svg-video` reference path. Replace two runtime `assert` guards with explicit `ValueError` checks; three new regressions bring the focused Python suite to eight passing tests. Independent source-equivalence review verifies all eight SVG/parent files and six optimized negative controls. Historical capture bytes remain unchanged. |
| Evidence privacy | Scan selected immutable text-ZIP blobs using the pinned provider, bounded framing/CRC/path/expansion checks and complete scanner coverage. Preserve original directory sensitivity for contents and literal filenames; redact paths in blocking receipts. The workflow binds its action and source checkout to one provider revision, with a Renovate hold on that reviewed consumer pin. |
| Receipt integrity | Explicit digest serialization preserves the historical full-harness execution facts and source digests, with the original Git blob linked. Exact review of credential-shaped source digests belongs to the trusted provider; the consumer adds no exclusion. |

The [historical archive review summary](../benchmark/evidence/t00-t20-finalization-2026-12-15/archive-privacy-independent-review.json)
records defects in filename sensitivity and receipt redaction. Its original
complete receipt bytes were not recovered; it does not qualify the reconstructed
scanner. The [recovery candidate](../benchmark/evidence/t00-t20-finalization-2026-12-15/privacy-archive-recovery-candidate.json)
records that distinction and the additional literal-path-component correction.

Independent qualification of the retained `8310d10` scanner/provider pair is recorded in the
[real scanner negative controls](../benchmark/evidence/t00-t20-finalization-2026-12-15/archive-privacy-current-negative-controls.json),
[current archive-scanner review](../benchmark/evidence/t00-t20-finalization-2026-12-15/archive-privacy-current-independent-review.json)
and [current workflow review](../benchmark/evidence/t00-t20-finalization-2026-12-15/workflow-current-review.json).
All three report passing their declared checks; the latter two record no remaining
blocking findings. They retain the detector, text-ZIP and hosted-execution limits
in their receipts. The earlier reconstructed summaries remain historical records.

The [retained recovered-runtime scan](../benchmark/evidence/t00-t20-finalization-2026-12-15/privacy-archives-recovered-8310d10.json)
uses merged provider `8310d1007d5da7fdf8d5e66555d8c015e46bc3a7` and binds the
then-current scanner digest to the six selected archives in the explicit d7f1288..f646322
range. It reports **1,693 selected and scanned files**: 850 overlapping content
chunks and metadata for 843 members, complete coverage, zero blocking privacy
findings, zero Gitleaks findings and 15,508 advisory observations. This is a new
execution; it does not reconstruct the unavailable r1/r2 receipt bodies or the
uncollected pre-outage r3 result. TAR/XZ, image/video content and whole-history
inspection remain outside this text-ZIP lane. See the [threat model](threat-model.md#retained-compressed-evidence)
and [D055](decision-log.md#d055--verify-retained-archives-and-complete-the-reviewed-engineering-integration).

The [recovery summary](../benchmark/evidence/t00-t20-finalization-2026-12-15/recovery-summary.json)
maps unavailable original receipt identifiers to explicit historical summaries
and separately bound current evidence. Native mutation and publication receipts,
including the complete survivor export, were recovered byte-for-byte and verified
again against the original provider artifacts. The first integrated harness
attempt exited 137 at approximately 9 percent before the environment disconnected;
that attempt is not a pass. Final integrated receiving remains pending.

## Evidence received and its limits

| Track | Observed evidence | Acceptance boundary |
| --- | --- | --- |
| T12 | Actual analyzer, prose, harness, Codecov and Renovate readbacks support the two recorded engineering package criteria. The receiving-main harness reported 2,097 passing tests, 11 optional skips, 58 subtests and 92.32% combined coverage. | Each observation identifies its own commit. The continuation changes `renovate.json`, so its new configuration still needs receiving. Supported-agent Entire session provenance, release attestations and independent published-release verification remain separate. |
| T15, static native path | Actual f646 run `49542739984` and artifact readback verify four Penpot contexts, eight initial/final native projects, 267 manifest entries and 374 shape snapshots. | E2 qualification covers the declared visible UI export. The upstream Plugin API export, semantic calibration, independent application reproduction and production operation remain unqualified. |
| T15, supplementary animation | Readback verifies all 661 inventory entries, 240 PNG frames and five MP4s. Each capture has 48 frames at 12 fps, 512 × 512 pixels and four seconds; both beach captures match. The separate guard bridge independently verifies the exact two-guard source diff, all eight current SVG/parent byte equalities and six negative controls under optimized code. | No fresh browser capture was performed. The original capture review passed five Python and three JavaScript tests; the changed producer's focused Python suite has eight passing tests. Retained motion does not establish pedalling, terrain physics, temporal semantics, independent model samples or native Penpot animation. |
| T17 | Historical f646 native run `49542740365` completed **5,112 mutants: 3,591 killed and 1,521 survived**; all survivors are retained verbatim. The separate 54-fault source campaign records 51 kills and three narrowly domain-equivalent survivors, with witnessed reach into 36 declared decorated method bodies. | The two campaigns retain separate counts. Native decorated-class generation is incomplete. Survivor triage, empirical attack discrimination, human adjudication, external challenge and sustained security remain open. |
| T19 | Complete historical run `49535088931` at `406c011` is independently read back. All 49 selected inputs match f646; all 48 bundle entries and 49 checksums verify. The retained PDF has two pages and six embedded fonts. | No publication workflow ran at f646. Five references remain queued with no human decisions. Scientific/editorial review, empirical results, authorship/category/licence decisions and authenticated publication remain open. |
| T20 | Existing committed development-source and cross-platform receipts remain available; work-item totals and historical receipt provenance are corrected. | Final integrated clean-clone receiving, published tag/attestations, independent study reproduction and sustained release history remain distinct gates. |

Primary receipts are
[`t12-provider-readback.json`](../benchmark/evidence/t00-t20-finalization-2026-12-15/t12-provider-readback.json),
[`hosted-f646322-semantic-readback.json`](../benchmark/evidence/all-tracks-2026-12-15/t15/hosted-f646322-semantic-readback.json),
[`t15-svg-animation-independent-readback.json`](../benchmark/evidence/t00-t20-finalization-2026-12-15/t15-svg-animation-independent-readback.json),
[`t17-native-f646322-receipt.json`](../benchmark/evidence/t00-t20-finalization-2026-12-15/t17-native-f646322-receipt.json),
[`t17-source-mutation-final-receipt.json`](../benchmark/evidence/t00-t20-finalization-2026-12-15/t17-source-mutation-final-receipt.json),
and [`t19-f646322-publication-readback.json`](../benchmark/evidence/t00-t20-finalization-2026-12-15/t19-f646322-publication-readback.json).
The [animation reference](svg-animation-reference.md) describes source, timing and
visual limits; the [guard review](../benchmark/evidence/t00-t20-finalization-2026-12-15/t15-animation-guard-review.json)
records the independently verified source bridge. The [serialization review](../benchmark/evidence/all-tracks-2026-12-15/validation/attempt2-serialization-review.json)
binds the historical receipt change to its immutable original.

## Recovered candidate harness attempts

The [retention receipt](../benchmark/evidence/t00-t20-finalization-2026-12-15/recovered-harness-retention.json)
binds the two exact process receipts and full text logs. Both attempts completed
with **exit code 1**, so neither is a full-harness pass. Their four before/after
input manifests are byte-identical; one exact [1,506-input manifest](../benchmark/evidence/t00-t20-finalization-2026-12-15/recovered-harness-inputs.json)
is retained with all four original bindings.

| Recovered attempt | Verified partial result | Stop point |
| --- | --- | --- |
| [Attempt 1 log](../benchmark/evidence/t00-t20-finalization-2026-12-15/recovered-harness-attempt1.log) | 2,349 tests passed, eight explicit skips, 58 subtests passed; 92.39% combined coverage. Repository/schema/generated-view checks passed. | The Conductor installation check rejected the recovered local submodule origin. The integrator corrected that local configuration before attempt 2. |
| [Attempt 2 log](../benchmark/evidence/t00-t20-finalization-2026-12-15/recovered-harness-attempt2.log) | The same pytest counts and coverage; the logged contracts/build/publication/mutation/taxonomy stages and Ruff lint completed. | Ruff formatting rejected one line in `tests/test_cycling_svg_animation.py`. The integrator corrected the formatting after this attempt. |

These results qualify only the recorded input manifest. The bounded T07
implementation and independent review are now retained. Subsequent T07/T17 work
and received-main integration required their own combined harness, recorded
below. Actual hosted receiving remains separate from these local observations.

## Final candidate evidence and scope boundaries

**T07 operations.** The [implementation receipt](../benchmark/evidence/t00-t20-finalization-2026-12-15/t07-operations-implementation-receipt.json),
[standalone qualification](../benchmark/evidence/t00-t20-finalization-2026-12-15/t07-operations-qualification.json),
[independent review](../benchmark/evidence/t00-t20-finalization-2026-12-15/t07-operations-independent-review.json)
and [independent controls](../benchmark/evidence/t00-t20-finalization-2026-12-15/t07-operations-independent-controls.json)
bind the frozen invitation/session recovery and managed-copy erasure module.
The combined focused/core/HTTP suite passed **137 tests** with no skips or
failures. Synthetic withdrawal reduced **22 rows to nine** and erased **two
owned managed copies**. This supplies neither real participant identity/delivery,
private hosting, operational secret custody, external backup erasure nor
accessibility qualification, and grants no collection authorization. The
[operations guide](human-collection-operations-v2.md) defines the bounded interface.

**T17 regressions.** The [selected survivor rechecks](../benchmark/evidence/t00-t20-finalization-2026-12-15/t17-svg-survivor-rechecks.json)
and [independent replay review](../benchmark/evidence/t00-t20-finalization-2026-12-15/t17-svg-survivor-independent-review.json)
verify allowed-element external-URI handling and offset/non-square viewport
geometry. The independent baseline passed all 30 tests. Isolated perturbations
whose function ASTs equal the retained native mutants produced exactly 18 URI
assertion failures and four viewport assertion failures, with zero infrastructure
errors. Canonical `svg.py` is unchanged and `tests/unit` selects the added tests.
These are not new native engine outcomes: final hosted receiving must kill both
selected mutant IDs, preserve every remaining survivor and derive fresh totals
from the actual artifact. The historical f646 totals remain separate. Broader
consequential survivor triage remains local qualification work.

**Current provider and provenance.** The paired action/provider pin is
**`44d047c547f64f36072c2dfef24f0e28db2ce93d`**. The
[forward receipt](../benchmark/evidence/t00-t20-finalization-2026-12-15/privacy-provider-forward-receipt.json)
and [independent review](../benchmark/evidence/t00-t20-finalization-2026-12-15/privacy-provider-forward-independent-review.json)
verify that ten scanner/action/rules/runtime/privacy-registry files match
`8310d10`, all 292 prior secret-review records remain, and one independently
recomputed historical workflow digest increases the registry to 293. Provider
hosted checks and 49 live archive/workflow contracts passed for that advance.
The six-ZIP and earlier negative-control receipts retain their `8310d10` execution
bindings and limitations; they are not rewritten as new runs at `44d047c`.

The [serialization mapping](../benchmark/evidence/t00-t20-finalization-2026-12-15/receipt-serialization-review.json)
binds reversible seven-byte `sha256:` insertions in five frozen canonical
receipts, preserving original/canonical hashes and original blobs. Every original
byte is recoverable and execution facts are unchanged. Earlier raw-hash references
remain intact and resolve through that mapping. The
[historical workflow source](../benchmark/evidence/t00-t20-finalization-2026-12-15/historical-privacy-workflow-source.yml)
and [reviewed 8310d10 source](../benchmark/evidence/t00-t20-finalization-2026-12-15/reviewed-privacy-workflow-8310d10.yml)
preserve their distinct source identities.

The [bound Bandit receipt](../benchmark/evidence/t00-t20-finalization-2026-12-15/final-bandit-reviewed-receipt.json)
and [report](../benchmark/evidence/t00-t20-finalization-2026-12-15/final-bandit-reviewed.json)
record unchanged inputs during that execution, exit zero, no errors and no new
findings under the retained baseline/inline annotations. They do not claim no
baseline findings or excluded checks, and subsequent integrated source still
requires its own final gate.

**Remaining implementation and acceptance.** T09 retains computational and
inference qualification: all seven diagnostic settings include a coefficient
result of 17/20, below the predeclared 90-percent floor. Prospective data or human
approval alone cannot close that computational gap. T14's participant-specific
production route remains contingent unimplemented scope; generic T07 operations
do not complete it. Human collection, analysis, unblinding, promotion and release
retain separate authorities. Received-main T20 obligations must enter the final
handoff. These gaps remain alongside empirical and sustained-operation acceptance.

**Received main.** PR #249 is integrated from
`bee3e1cce466e16a0f79fbb9bc6a0d598b0758c5`. The
[integration receipt](../benchmark/evidence/t00-t20-finalization-2026-12-15/main-249-integration.json)
retains 155 incoming files byte-for-byte, both branches' overlapping decisions
and learning records, the paired privacy provider and all 12 additional incomplete
T20 checklist entries. D057 preserves the parallel decision's earlier D054 link.
The [preservation check](../benchmark/evidence/t00-t20-finalization-2026-12-15/pre-harness-preservation.json)
confirms all 44 protected files and unchanged release blockers. The
[combined-source Bandit receipt](../benchmark/evidence/t00-t20-finalization-2026-12-15/final-bandit-integrated-receipt.json)
and [report](../benchmark/evidence/t00-t20-finalization-2026-12-15/final-bandit-integrated.json)
record exit zero, no new findings or errors, and unchanged captured source during
execution. The combined local harness is recorded below; hosted receiving remains
required.

## Final integrated local validation

The [retention record](../benchmark/evidence/t00-t20-finalization-2026-12-15/final-integrated-harness-retention.json),
[original receipt](../benchmark/evidence/t00-t20-finalization-2026-12-15/final-integrated-harness-receipt.json),
[exact log](../benchmark/evidence/t00-t20-finalization-2026-12-15/final-integrated-harness.log)
and [input manifest](../benchmark/evidence/t00-t20-finalization-2026-12-15/final-integrated-harness-inputs.json)
record a complete locked Python 3.14.11 harness: **2,473 tests and 58 subtests
passed**, eight optional cases skipped, **92.32% combined coverage**, and
**92.7% public-API type completeness**. The command returned zero with
`HARNESS_OK` after 188.314 seconds; all **1,663 captured input files** were
unchanged during execution. Provider-backed contracts used `44d047c…`.

Repository contracts, generated views, packaging, deterministic publication,
mutation smoke, taxonomy, Ruff, ty and configured basedpyright checks passed.
Vale, cargo, Mojo, nightly Rust and Entire were unavailable; the free-threaded
interpreter lacked pytest. The log records those unavailable lanes explicitly.
The native prose audit passed. Fresh protected hosted checks, full native mutation
and applicable artifact readback remain required. This evidence retention and
report update do not constitute a new native campaign or receiving-main pass.

PR #250 subsequently advanced main to
`e1c47a47c7599a844452dc0bea5c99e23fde0d21`. Its
[documentation integration receipt](../benchmark/evidence/t00-t20-finalization-2026-12-15/main-250-documentation-integration.json)
preserves all 19 changed documentation/evidence files. Implementation, tests,
workflows, dependency locks and frozen protocol inputs are unchanged. The current
prose audit, generated views and whitespace checks passed after receipt. Earlier
integration and harness observations retain their original source identities.

## Completion and archival boundary

Track and package statuses remain unchanged during this evidence-linking step.
Nine requested tracks are already archived: T00, T01, T02, T03, T04, T05, T11,
T13 and T18. The other twelve retain their original outstanding obligations.
Approved T22–T27 transfers and all five release blockers remain unchanged.

The [additional archival handoff proposal](t00-t20-archive-proposal-2026-12-15.md)
is **stale, unapproved and unapplied**. Its embedded source/package records are
an earlier preparation snapshot. Refresh after actual final hosted receiving,
including received-main T20 obligations, actual package reconciliation and drift
checks for every dependency/protected file. Approval must bind the complete
proposal JSON; the earlier 36-file aggregate identifies track sources only. No successor
track is created by this continuation; the strict archive validator remains in
force. This engineering work changes no normative score, frozen study protocol,
rights decision, participant permission, model eligibility or scientific acceptance.
