# Implementation plan

## Current primary-reference verification — 15 December 2026

Five primary-source metadata observations are now bound to the exact CSL exports.
The actual SourceRight executable accepts the records and retains five queued
bibliographic reviews, zero metadata conflicts and zero errors. Four source-title
differences were corrected through a versioned publication-only overlay; unknown
dates/authors and historical registry bytes remain unchanged. The first report,
including the provider's mistaken interpretation of HTTP 200 as a publication year,
is preserved. Transport status now stays outside bibliographic candidate data.
See `docs/t19-reference-verification.md` and its exact execution receipt. Full
Conductor review and final-source hosted reception follow in PR #246; scientific,
authorship and publication requirements remain open.

## P0 Contract

**Phase state:** `complete`

- [x] Task: Define scope, MoSCoW requirements and acceptance criteria.
- [x] Task: Record architecture, dependencies, risks and score-compatibility class.
- [x] Task: Create remote-ready parent and phase issue definitions.
- [x] Task: Phase verification and checkpoint. Evidence: `publications/substack`, `publications/arxiv`, `CITATION.cff`.

## P1 Prototype

**Phase state:** `complete`

- [x] Task: Implement the smallest end-to-end vertical slice.
- [x] Task: Add deterministic fixtures and documented failure cases.
- [x] Task: Integrate schemas, provenance and a CLI or adapter boundary.
- [x] Task: Phase verification and checkpoint. Evidence: `publications/substack`, `publications/arxiv`, `CITATION.cff`.

## P2 Validated

**Phase state:** `complete`
**Evidence level:** `E2` fixture-verified publication hand-off

- [x] Task: Build a deterministic rights-aware hand-off bundle with manifest and checksums.
- [x] Task: Export an exact SourceRight CSL workspace and explicit Authentext/scholarly review briefs.
- [x] Task: Add front-matter-aware Substack and template-shaped arXiv/OSF inputs.
- [x] Task: Add a placeholder-bearing Postiz distribution template with an approval-gated manual-write contract.
- [x] Task: Reproduce the publication bundle byte-for-byte through the harness.
- [x] Task: Execute the hand-offs against installed external tools and retain their reports. SourceRight, Authentext and hosted central-provider receipts are retained; scholarly publication remains open.
- [x] Task: Phase verification and validated checkpoint at E2 publication-preparation scope. The actual external-tool receipts, hosted PDF audit and consolidated full harness are retained. Scientific review and publication remain open.

**Current limitation:** External preparation tools and the actual hosted PDF audit have executed. Authorship, scientific/reference review and publication are still open; results sections cannot be completed before prospective benchmark runs.

## P3 Hardened

**Phase state:** `planned`

- [ ] Task: Meet stable performance, fuzzing, security and supply-chain budgets.
- [ ] Task: Complete bridge, migration and deprecation policy.
- [ ] Task: Validate operational ownership, incident response and archival.
- [ ] Task: Phase verification and stable-release checkpoint.

## Provider consolidation — 13 December 2026

This bounded maintenance change moves the existing arXiv preparation hand-off to
`repository-standards/publishing/arxiv`. It does not change benchmark tasks,
scores, empirical claims, rights decisions or publication authority.

Historical acceptance before receiving this consumer, reconciled on 15 December:
PR #197 merged at `d50dc36700206052453a5c357b493dc5d467e3bb`; the central provider
is received at the pin recorded below. Main `79e2581` passed the full harness.
Hosted preparation run `49532940743` at source `e74ccb0` passed the actual provider
tests, manuscript build and reference-tool execution. Its artifact omitted the two
hidden SourceRight files; that separate retention defect is being corrected in
PR #246 and is not treated as a complete final-source receipt.

The original failed local attempt below remains historical evidence.

- [x] The generated local quality command selects the central publication component even when its checkout path contains spaces.
- [x] The ecosystem registry retains the historical donor identity and requires the successor's publication interfaces.
- [x] Publication bundles remain deterministic and external writes remain disabled.
- [x] The existing full harness and the consumer's own hosted checks qualify the final candidate.
- [x] The central provider is received on main before this consumer is merged.

The local candidate passed all 12 focused publication/ecosystem tests and Ruff
on Python 3.15.2 after initializing the pinned Conductor submodule. The full
harness was attempted and its pytest process was killed; the execution
environment then went offline. The patch was reconstructed from the same
immutable GitHub base. Actual hosted qualification for the reconstructed head
remains required; no full-harness success is claimed.

Candidate provider: `539f273e84cc5c336caedb31be4915b2ab04c06b` in
[repository-standards #437](https://github.com/edithatogo/repository-standards/pull/437).
This is a test pin until actual main reception. External tool execution and
scientific/publication gates above remain outstanding.

The exported internal metadata needs the receiver-schema mapping documented in
`docs/publication-roadmap.md`; it lacks the receiver's abstract, categories,
license and comments keys. This manual preparation and execution against the
actual manuscript remain external-tool qualification work. The command-path
test and repository checks do not establish that publication decisions are complete.

## 15 December 2026 — Receiving revision reconciliation

- [x] Verify repository-standards #437 is merged; advance the provider pin to received main `18cb345a12664b9564e7c86f9b6e08ab31f8c234`, including later policy/tool updates. This supersedes the candidate-only reception requirement above.
- [x] Integrate existing PR #197 with the approved review remediation and run current consumer checks. Received main `79e2581` and the primary PR readback are retained in the all-tracks evidence directory; PR #246 has its own final receiving gate.
- [x] Run the external preparation tools on the actual reviewed manuscript; retain the separate publication and scientific decisions. Actual SourceRight, Authentext and hosted central-provider execution are retained in the later P2 checkpoint below.

## T00–T20 completion and review — 15 December 2026

- [x] Implement the bounded engineering changes described in `docs/tracks-t00-t20-review-2026-12-15.md`. Evidence: `scripts/prepare_publication_provider.py`, `.github/workflows/publication-preparation.yml`, `benchmark/evidence/completion-2026-12-15/t19-local-tool-execution.json`, `benchmark/evidence/completion-2026-12-15/t19-authentext-verification.json`, `benchmark/evidence/completion-2026-12-15/t19-sourceright-validation.json`, `benchmark/evidence/completion-2026-12-15/t19-sourceright-coverage.json`.
- [x] Complete receiving validation and retain actual remote receipts in the consolidated review. PR #251 passed all protected checks; the independently verified PR #249 publication artifact retains all 49 current declared input bytes, its original execution identity and the open human/publication gates.

Actual SourceRight validation and Authentext protected-literal checks ran; the pinned publication provider passed its hosted tests, pdfLaTeX build and qpdf/font audit. The observed runtime is TeX Live 2023/Debian. Reference verification coverage, empirical results, authorship/category/licence decisions and actual scholarly publication remain outstanding.

- [x] Execute the received central provider on the actual manuscript: run `49459846361` passed eight provider tests, built the two-page PDF and passed qpdf/font audit. The archive was downloaded and its digest reverified. Submission was not performed.

## E2 preparation checkpoint — 15 December 2026

P2 closes for deterministic publication preparation and actual external-tool
execution, with the current full harness retained in `followup-implementation-review.json`.
The receiving workflow rechecks the final consumer source before merge. The older
candidate-provider checklist above remains a dated history; the received provider
and its actual hosted manuscript build supersede its missing-execution state.
P3 and whole-track archival remain open for scientific/reference verification,
authorship/category/licence decisions, empirical results and publication.

## Publication input receiving — 15 December 2026

The historical f646 publication receipt no longer has complete input equivalence
to the integrated source: the workflow concurrency setting, `CITATION.cff` and
`docs/data-card.md` changed in received PR #249. Its original receipt remains
unchanged. Actual PR #249 publication run `49569443046`, job `152630642391`,
succeeded with all 49 declared inputs byte-identical to `ef77d632`. Independent
readback verified its 48-file bundle, 49 checksum entries, source archive,
two-page PDF with six embedded fonts and SourceRight results.

This establishes the declared input projection, not whole-tree equivalence or a
new provider execution at ef77. The local integrated harness separately built
and compared two deterministic publication bundles using those current inputs;
it did not run the hosted provider's LaTeX/PDF/SourceRight toolchain. All five
references remain queued for human review, and the six human publication gates
remain open. No external publication, authorship decision or empirical acceptance
was performed. Exact source and artifact bindings are retained in
`benchmark/evidence/t00-t20-finalization-2026-12-15/t19-ef77-publication-source-review.json`
and `t19-pr249-current-publication-artifact-readback.json`.

## 20 December 2026 — Current-source local publication package

Current remote main `06713ef8a630492d5d27075365a7b7fec863acd3` confirms the
P0–P2 complete / P3 planned baseline. Issues #127 and #126 remain open; historical
PRs #246, #249 and #251 are received. No open T19 PR was found before this work.
This increment changes only T19 publication sources, its existing exporter and
provider hand-off, focused regression tests and this track's records. Shared
status views, rights records, scientific contracts and normative scores remain
unchanged.

- [x] Prepare the expanded methods/software-alpha manuscript and six accessible
  local series drafts from existing qualified inputs. Independent agent content
  review found no material unsupported claim; this is not human scholarly review.
- [x] Derive portable BibTeX from the corrected CSL records, preserve unknown dates,
  remove the unsupported Krita year, and reject unknown manuscript citation keys.
- [x] Carry native authored figure/table sources and the actual abstract through
  the existing provider; add source hashes, text equivalents, the existing licence
  and an unchecked human-author review checklist. No diagram framework or new
  dependency was added.
- [x] Pass 58 focused publication tests. Two 70-file bundles compare byte-for-byte
  with hash `sha256:9a122b0f11915af70d4683ca0fc5ebf14218dfea760b264ff22987f3b5a44cd3`.
  The pinned provider passes eight preparation tests, readiness-manifest validation
  and source validation. Exact source bindings are in `review-2026-12-20.json`.
- [~] Complete final native/hosted qualification. The full harness was started but
  the executor disconnected before a result. Local PDF creation stopped because
  the installed TeX configuration lacks `pdflatex.fmt`; no PDF success is inferred.
  Current-source checks, PDF/source regeneration and font/integrity review remain
  explicit acceptance gates until their actual results are recorded.
- [!] Human author/reference review, declarations, publication licence/category,
  final accessibility approval, underlying empirical evidence and the existing
  P3 stable-release criteria remain open. arXiv/Substack/OSF/dataset publication,
  merge, pruning and archival are outside this implementation increment.

The historical 49-input PR249 receipt remains a receipt for its original bytes.
It does not qualify this expanded manuscript. The new bibliography recheck
retrieved four of five primary sources; current Hugging Face retrieval remains
unverified, and all five human reference reviews stay queued. No new source
rights, human approval, scientific finding or phase promotion is recorded.

A bounded native recovery subsequently generated the normal pdflatex format from
installed resources. Its actual compilation exposed a missing title-footnote font
base and two overfull boxes. The redundant title footnote and the two unbreakable
labels were repaired; declarations still leave authorship unapproved. The local
filesystem then reported zero free bytes. Final PDF/harness qualification remains
pending; the pre-fix input identities and later layout changes are separated in
the review receipt.

## 20 December 2026 — Final local source qualification

This supplements the earlier failed attempts; it does not erase them. The 19
publication/code/test input blobs match PR #284 source commit
`99057c5b1a9f184cfda855604047d00010470342`. This follow-up changes only T19 records,
which are absent from the publication payload; final-head whole-tree checks remain
required.

- [x] Retest the reviewed layout fixes: 58 focused publication tests passed on
  Python 3.14.11 in 5.64 seconds.
- [x] Rebuild two clean publication bundles: all 70 declared payload files were
  byte-identical, with bundle identity
  `sha256:8525bea50aa6fb76f527a64510c2f5e581f63fd63a11b7255519ba7b58958be3`.
- [x] Execute the received provider twice after task-local TeX configuration
  recovery. Both `make quality` commands exited zero. The six-page PDF and
  five-file source archive were byte-identical across builds. All 10 fonts are
  embedded, subset and Unicode-mapped; the final TeX pass has zero overfull boxes
  and no undefined citations or references. Two underfull table-paragraph warnings
  remain. All six page renderings received agent visual inspection.
- [x] Produce seven local series HTML documents with one H1 and English language
  metadata per page; all 18 local navigation links resolve. Preserve the Markdown,
  native figure sources, plain-text extraction and unchecked author checklist.
- [x] Independently review the final bundle, PDF metadata, archive/source matching
  and HTML navigation. No material discrepancy was identified within this scope.
- [!] The provider explicitly skipped qpdf PDF audit, LaTeX lint and Vale prose
  lint because those tools are unavailable. Exit zero does not qualify those
  skipped checks. The PDF is untagged; PDF/UA and assistive-technology review are
  not claimed.

The exact hashes, commands, execution limits and outstanding owners/actions are
recorded in `review-2026-12-20.json`. The prior full-harness attempts did not
complete; the final retry and hosted-check outcomes are recorded separately
below. Human authorship, scientific/reference and accessibility approval,
underlying empirical qualification and P3 criteria remain open. P0–P2 remain
complete at E2, and P3 remains planned. PR #284 remains a draft for the independent
integrator; no scholarly publication, merge, pruning or archival is performed.

### Terminal full-harness result

The approved locked environment was restored successfully on Python 3.14.11.
The unchanged `bash scripts/harness.sh` completed syntax, then its pytest process
was killed after the progress display exceeded 75%; the final exit was **137**.
No assertion-failure traceback was reported before termination, but no completed
pytest summary or coverage result exists and later harness stages were not
reached. The termination cause is unverified; an out-of-memory diagnosis is not
inferred. The retained environment and harness logs are hashed in the review
receipt. No further retry is running. Required final-head hosted checks and the
skipped publication audit/lint gates remain pending; integration readiness is
therefore false.
