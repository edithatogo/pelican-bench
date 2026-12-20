# T24: Acceptance plan

## Scope and evidence

This is the active acceptance successor of T04. The complete original sources are retained beside this plan with immutable hashes. This transfer preserves requirements and evidence; it does not claim new scientific or production qualification. The original phase states are carried forward, including every incomplete phase. Prior complete P0–P2 records describe inherited engineering evidence only.

## Remaining acceptance

Obtain independent source and rights review for raw and derived commentary, appoint a backup corpus custodian, complete the unchanged 100-document double-annotation protocol and retain human-reviewed held-out and normative idea mappings. URL enumeration, prompt coverage and synthetic extraction are engineering evidence only.

## Preserved original unfinished plan tasks

The task text below is reproduced verbatim from the approved baseline. Historical statements remain visible; any later resolution must have a separately dated receipt and cannot erase the original obligation.

- [~] Task: Phase verification and stable-release checkpoint. Dated bibliographic enumeration is now complete: six archive pages, 164 unique post URLs and only 30 feed entries, leaving 134 feed omissions. Evidence: `data/sources/simon-archive-2026-12-15.json`, `src/pelicanbench/simon_archive.py`, `scripts/audit_simon_archive.py`, `tests/integration/test_simon_archive.py`. Independent source/rights review, a backup corpus custodian and the required human-reviewed commentary/NLP study remain outstanding; URL coverage does not close those gates.

## Unchanged commentary protocol

The entire original method is retained in [inherited-corpus-method.md](inherited-corpus-method.md). The [current method](../../../docs/simon-corpus-method.md) adds annotation identity and replay documentation without weakening the acquisition, gold-set, coverage or analysis requirements. The following original acceptance text remains binding:

The tag archive is the authoritative discovery surface. It reported 129 posts during
the 2 August 2026 audit. The dated 15 December acquisition enumerated all six index
pages and found 164 distinct post URLs, matching the advertised count. The Atom feed
contained only 30 of those posts: 134 archive entries were absent from the feed.
These are bibliographic coverage counts, not completed commentary or NLP coverage.
The page/Atom hashes, canonical URLs and retrieval times are retained in
`data/sources/simon-archive-2026-12-15.json`.

```bash
pelicanbench import-simon-atom \
  --output data/derived/simon-pelican-metadata.jsonl

# Check every advertised archive page and compare the bounded feed.
# Choose a new directory so earlier acquisitions remain available.
python scripts/audit_simon_archive.py --output artifacts/simon-archive-new
```

Default mode exports URL, title, dates, categories, stable record ID and content fixity only. It does not export post text. Raw content and derived NLP require a compatible source-registry decision; `metadata-only` fails closed.

A complete acquisition pipeline must:

- enumerate archive pages as well as the feed;
- deduplicate by canonical entry ID and URL;
- detect content-hash conflicts and revisions;
- store source and retrieval timestamps;
- keep post text, quoted third-party text and linked artifacts in separate rights classes;
- record model, prompt and artifact links without silently downloading them; and
- report archive-versus-feed coverage.

The archive audit performs the bounded URL inventory and comparison, including a
first-page byte recheck to detect a changing pagination window. It records incomplete,
overlapping or inconsistent page coverage explicitly. It does not download linked
artwork or persist article bodies. The dated capture does not establish that every
idea has been extracted, nor that the historical source has granted new reuse rights.

## NLP layers

- Document segmentation and quotation/source boundaries.
- NER for models, providers, dates, prompts, tools, file formats, animals, mobile objects and named people.
- Domain entities for animal anatomy, object mechanics, support, control, propulsion, containment, composition and SVG structure.
- Relation extraction: model-produced-artifact, author-critiqued-feature, output-failed-relation, model-compared-with-model and prompt-varies-from-anchor.
- Claim/evidence classification: observation, interpretation, prediction, benchmark suggestion, methodological caveat and humorous aside.
- Commentary taxonomy: anatomy, mechanics, interaction, composition, SVG structure, prompt following, surprise, progress, regression and contamination.
- Temporal model/entity resolution so renamed endpoints are not silently merged.

The current extractor is deterministic and lexicon-based. It is used for source audits and provisional annotation, not presented as a validated statistical NER model.

## Gold set and validation

The first empirical release requires 100 double-annotated documents, stratified over time, model family, post length and commentary type. It reports span and relation precision, recall and F1; exact and relaxed span matching; per-class support; adjudication; inter-annotator agreement; and errors on held-out posts.

Model-assisted extraction may propose annotations, but the held-out evaluation and normative idea mappings must be human-reviewed.

## Coverage guarantee

Each extracted idea receives a stable `idea_id`, source span, confidence, review state and mapping to one or more requirement, ontology, rubric, test or roadmap record. The coverage report identifies unincorporated ideas rather than allowing a summary model to decide that they are unimportant.

The current empirical bridge already has a narrower executable guarantee: all 48 source-study prompts, eight animals, six mobile objects and both extracted relation classes are represented exactly. This does not substitute for the full Simon commentary study.

## Analysis

Topic prevalence, critique dimensions, model-family trajectories, prompt variants, artifact complexity and commentary sentiment are descriptive. Causal claims about model improvement require prospective bridge runs or explicit assumptions. Simon's commentary is one historically important annotation layer, not unquestionable ground truth.

## Receiving and closure

- [ ] Retain independent acceptance evidence for every applicable outstanding requirement above.
- [ ] Run the complete repository harness and protected receiving checks for the actual revision; retain the receipts.
- [ ] Verify original package criteria, detailed protocols and release-blocker criteria before proposing P3 closure.

No successor P3 is complete. Future closure requires its own evidence and authorized decisions. The engineering archive is received only after the approved implementation, independent review, full harness and protected CI gates pass.

## Acceptance preparation — 20 December 2026

Reconciled remote main `06713ef8a630492d5d27075365a7b7fec863acd3`, received
[PR #245](https://github.com/edithatogo/pelican-bench/pull/245), and open
[parent #226](https://github.com/edithatogo/pelican-bench/issues/226) /
[P3 #225](https://github.com/edithatogo/pelican-bench/issues/225). No competing
T24 pull request was open at the initial reconciliation. P0–P2 remain inherited
engineering completion; P3 remains partial and evidence remains E2.

- [x] Prepare an offline, metadata-only acceptance packet from the existing source,
  rights, custody and dated inventory records. Preserve both archive/feed record
  identities, source holds and the unchanged 100-document protocol. Evidence:
  [preparation packet](acceptance-preparation.md) and its
  [19-input receipt](acceptance-preparation.json).
- [x] Verify the packet and existing permitted fixture/identity/import/archive
  behavior: 61 focused tests passed under Python 3.14.11. Independent review
  verified all 19 input bindings and all six implementation-candidate file blobs;
  two targeted reviewer checks passed after the bounded wording and stale-check
  fixes. Evidence: [implementation verification](implementation-verification-2026-12-20.json).
- [!] Complete the unchanged full harness and protected candidate checks. The local
  harness attempt was interrupted by an executor restart before a test result or
  exit code was retained. Its log reaches the syntax and test-stage headings only;
  this is not a pass. Hosted checks on [PR #280](https://github.com/edithatogo/pelican-bench/pull/280)
  were queued at handoff. The PR remains draft pending actual final-head results.
- [!] Independent commentary rights review, an authorized backup corpus custodian,
  permitted full documents, human double annotation, held-out analysis and human
  normative mapping review remain unavailable. Preparation supplies none of them.

Shared maintenance receiving work remains with its designated integrator. This
track does not edit the shared ledger, producer pins or other track records.

The reviewed implementation is `e22cfdb72cf41598a8e59fd6fe06372337272a60`, tree
`5584e4fe61546312598dcb795f3691a727b14a7d`. Subsequent changes in this PR only
record the observed verification and update these T24 handoff links. Current
source, rights, custody, inherited requirements, phase statuses and evidence level
remain unchanged. The integrator must verify the final PR head and receiving-main
checks; this preparation is not a T24 completion or archival recommendation.
