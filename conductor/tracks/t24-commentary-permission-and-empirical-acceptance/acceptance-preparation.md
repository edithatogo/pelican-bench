# T24 commentary acceptance preparation

## Decision and scope

**Prepared for review; empirical acceptance remains blocked.** This packet uses only
the already admitted metadata at remote main
`06713ef8a630492d5d27075365a7b7fec863acd3`. It supplies no source permission,
custodian appointment, human annotations or empirical findings. T24 stays **E2,
P0–P2 complete as inherited engineering evidence, P3 partial**.

The binding [inherited method](inherited-corpus-method.md), [specification](spec.md)
and requirements in the [acceptance plan](plan.md) remain unchanged. The
[current method](../../../docs/simon-corpus-method.md) explains the existing
document/revision-bound pipeline. This preparation adds an evidence handoff, not
a replacement study or orchestration system.

## Available evidence and source holds

| Evidence | Verified inventory | Acceptance meaning |
|---|---:|---|
| Dated archive metadata | 164 unique post URLs | Discovery frame only |
| Dated feed metadata | 30 unique post URLs, all in the archive | Overlapping bibliographic records |
| Archive entries absent from the feed | 134 | Feed incompleteness retained |
| Retained, admitted Simon full-commentary documents | 0 | No eligible commentary sample |
| Human annotation/adjudication receipts supplied to this preparation | 0 | No agreement, accuracy or held-out result |
| Project-original fixture documents | 3 | Engineering replay only |
| Castillo design-bridge prompt records | 48 | Engineering/design coverage only |

The [generated receipt](acceptance-preparation.json) binds every input by SHA-256,
including both existing metadata inventories, the archive audit, operative rights
records, corpus custody record, inherited method and extraction implementation.
It preserves the 30 exact URL associations with both `archive:` and `simon:` record
IDs. A URL match does **not** establish matching text revisions. The archive has
164 distinct URLs, not 194 independent documents. Unknown full-text length,
model-family and commentary-type strata remain unassigned; titles, URL slugs and
tags do not supply reviewed annotation strata.

The operative [source registry](../../../data/sources/source-registry.json) allows
Simon links and bibliographic metadata only. The
[rights ledger](../../../data/sources/rights-ledger.json) retains
`link-only-until-review` for post text and linked SVG/images. Every Simon record in
the two bound inventories inherits that hold. Existing content hashes record
fixity; they grant neither access nor analysis permission.

No new acquisition was performed. The receipt omits titles, article bodies,
excerpts and annotation spans. The script calls the existing rights audit before
writing anything, rejects duplicate URL/record identities and disagreed archive
counts, and stops if the metadata-only rights scope changes. A successful check
means that this preparation is reproducible; it never authorizes study execution.

## Independent rights review handoff

**Responsible owner:** benchmark steward, currently represented by `edithatogo` on
[T24 #226](https://github.com/edithatogo/pelican-bench/issues/226) and
[P3 #225](https://github.com/edithatogo/pelican-bench/issues/225). The owner must
authorize the reviewer and any subsequent admission. Agent implementation review
does not satisfy independent source/rights acceptance.

The review decision must identify its reviewer, independence, date and exact
source/document revisions, and address each use separately:

| Material or use | Evidence needed before admission |
|---|---|
| Original commentary bodies | Permission or applicable licence, exact scope and permitted retention/access |
| Quoted third-party text | Separate quotation boundaries and applicable permission/exception determination |
| Linked artwork, images or SVGs | Separate artifact-specific review; a post-text decision does not cover them |
| Derived entities, relations, idea spans and excerpts | Explicit permitted analysis and disclosure scope; derivation alone does not make output publishable |
| Aggregate reports and normative mappings | Review of disclosure, attribution, restrictions and corrections/withdrawal requirements |

Retain the decision, approved uses, conditions, custody location and refusal/hold
reasons with the exact inventory. A later accepted decision must be recorded by
the authorized owner in the existing registry/ledger; this packet does not edit
those records or assume approval. Public PRs and public runners may contain only
the permitted metadata, project-original fixtures and approved code/evidence.

## Corpus custody handoff

The [corpus-specific operations record](../../../benchmark/evidence/snapshots/simon-corpus-operations.json)
names `benchmark-steward` as the current custodian, leaves `backup_role` null and
records the external source reviewer as `unassigned`. The
[corpus incident runbook](../../../docs/simon-corpus-incident-runbook.md) agrees.
The generic source-operations policy's backup/panel labels are not a distinct
corpus appointment or an independent custody rehearsal.

The steward's future appointment receipt must name an authorized backup, scope,
effective date, acceptance of responsibilities and permitted access. A separate
custody exercise must record which approved revision was retrieved/restored,
expected and observed fixity, restricted-access handling, retention and incident
escalation. The appointed operator must attest to the actual exercise. Neither
receipt exists in this preparation; no person or agent is appointed here.

## Unchanged 100-document study

The first empirical release still requires **100 double-annotated documents**,
stratified by **time, model family, post length and commentary type**. This means
two actual independent human annotations for each of 100 eligible documents.
Additional adjudication does not substitute for either initial annotation.

Before selection, the steward and study reviewers must:

1. Admit a rights-cleared, revision-bound commentary frame and retain excluded or
   held records with reasons. Preserve canonical publication identity separately
   from text revision. Multiple revisions or duplicate exports of one publication
   cannot increase the independent-document count.
2. Review the four required strata, eligibility rules, allocation, deterministic
   selection method and treatment of missing/ambiguous stratum information. No
   quotas, length bands or sample assignments can be inferred from today's
   metadata-only inventory.
3. Freeze development and held-out assignments before examining held-out labels
   or errors. Keep all revisions/duplicates of a publication in one partition;
   retain partition IDs, input hashes, selection version and exclusion reasons.
   The inherited method does not prescribe a split ratio: its size and sampling
   details still need a prospective protocol decision.
4. Freeze the annotation manual, label/relation definitions, quotation boundaries,
   exact/relaxed matching rules and analysis plan. Record protocol version and
   approval. Select and authorize human annotators and an adjudicator; retain their
   identity/access mapping privately.

None of these steps is marked executed. There is no selected sample or hidden
allocation in this packet. The 48 prompt records and three synthetic fixtures
contribute **zero** documents to the required commentary study.

### Annotation and adjudication records

Reuse pipeline `0.2.0` identities and the importer's stable document ID when a
permitted document is available. Retain `source_id`, `record_id`, exact text hash,
pipeline/protocol version and character-offset convention with every annotation.
Join on the document/revision-bound identity, never on `legacy_ids`. Keep
`0.1.0` only for the existing explicit historical replay.

Each independent human annotation must retain its pseudonymous rater ID, actual
completion time, entities with source offsets, relations and their endpoints,
claim/commentary labels, and confidence or uncertainty where the manual requires
it. Raters must not see each other's labels; any machine assistance and its timing
must be declared. Machine proposals cannot count as a human annotation.

Preserve both original annotations. Adjudication adds a separate decision with
the disagreement, adjudicator, rationale, protocol version and accepted label;
it must not overwrite the two original records. Rights-restricted spans and
private rater identities stay in the authorized private custody location.

## Held-out NLP and idea-coverage analysis handoff

Use the existing extractor and empirical bridge for their established purposes.
The current extractor is lexicon-based and proposes one document-level idea; its
successful replay does not establish atomic idea completeness or validated NER.
No additional metric engine is justified until permitted gold annotations and the
prospective analysis decisions are available.

| Required output | Preparation and remaining execution evidence |
|---|---|
| Span precision, recall and F1 | Evaluate the locked predictions against reviewed held-out labels for the same text revisions; retain exact and relaxed matching separately |
| Relation precision, recall and F1 | Freeze endpoint/direction/type matching and duplicate handling before evaluation; retain true-positive, false-positive and false-negative counts |
| Exact/relaxed span matching | Exact matching uses the reviewed label and identical offsets on the same revision; relaxed matching and overlap resolution still require a frozen prospective rule |
| Per-class support | Retain gold/predicted counts and denominators for every class, including absent or unevaluable classes |
| Inter-annotator agreement | Use the two pre-adjudication annotations; choose and freeze agreement methods suited to spans, relations and document labels, with their denominators and uncertainty |
| Adjudication and held-out errors | Preserve disagreements and reviewed error categories; changes prompted by held-out errors require a new evaluation version |
| Idea coverage | Enumerate every reviewed idea, its source span, confidence, review state and mapping outcome; expose unincorporated ideas and unresolved cases |

No metric is computed in the current receipt. Missing results are null, not zero
performance or perfect agreement. A human reviewer must accept the held-out
analysis and the normative mappings. Descriptive topic/critique/model-family
trajectories must not be interpreted as causal model improvement.

### Normative mapping review

Retain each stable `idea_id`, exact document revision/span and its proposed links
to existing requirement, ontology, rubric, test or roadmap records. Distinguish
machine proposals, human-reviewed mappings, disputed mappings and unincorporated
ideas. Validate target existence, preserve rejected links and reviewer rationale,
and leave unresolved ideas visible regardless of model confidence.

The human review receipt must identify the reviewed idea inventory and target
revisions, reviewer, actual decisions and unresolved items. Normative promotion
requires the existing explicit steward decision and compatibility process; this
preparation changes no rubric, ontology, scorer or frozen benchmark protocol.

## Reproduction and receiving gates

From the repository root, using the existing locked development environment:

```bash
uv run --locked --extra dev python scripts/prepare_t24_acceptance.py --check
uv run --locked --extra dev python -m pytest -q tests/contract/test_t24_acceptance_preparation.py tests/edge/test_corpus_identity.py tests/integration/test_corpus_identity_cli.py tests/integration/test_simon_corpus.py tests/integration/test_simon_archive.py tests/integration/test_empirical_nlp_bridge.py tests/contract/test_simon_corpus_operations.py
uv run --locked --extra dev python scripts/check_rights.py
uv run --locked --extra dev bash scripts/harness.sh
```

To regenerate after reviewing legitimate input changes, explicitly select
`--output conductor/tracks/t24-commentary-permission-and-empirical-acceptance/acceptance-preparation.json`
instead of `--check`. Review the changed bindings and holds; never regenerate a
receipt merely to conceal drift. The regression tests run in the existing harness.

Independent implementation review, the actual candidate's complete harness and
protected CI, and receiving-main evidence remain separate gates. The designated
integrator owns merge, pruning and archival. T24 closure additionally needs every
human, rights, corpus and empirical receipt above; this preparation closes none of
those acceptance gates.
