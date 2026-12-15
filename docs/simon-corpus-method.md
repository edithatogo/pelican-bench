# Simon corpus NLP and idea-coverage method

## Acquisition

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

### Annotation identity and replay

Annotation pipeline `0.2.0` binds every annotation and document-level idea to the
source, document record, exact text and source span. A shared archive `source_id`
therefore does not collapse different posts or revisions into the same identity.
Use the importer's stable `record_id` when available. If it is absent, the explicit
content-derived fallback identifies the text; it does not establish an independent
publication or sampling unit. Capture time and unrelated bibliographic corrections
do not alter the derived identity.

The `legacy_ids` mapping retains the older annotation and idea identifiers for
comparison. That mapping may be many-to-one because pipeline `0.1.0` used only the
source and extracted labels. Do not join new study rows on those legacy identifiers.
The category, entity and relation extraction semantics remain unchanged.

```bash
# Separate corpus command: version 0.2.0 document identities by default.
python -m pelicanbench.corpus_cli annotate-corpus \
  --source permitted-documents.jsonl --output annotations.jsonl

# Explicit historical replay, preserving the old output shape and IDs.
python -m pelicanbench.corpus_cli annotate-corpus --source permitted-documents.jsonl \
  --output annotations-legacy.jsonl --pipeline-version 0.1.0
```

The frozen `pelicanbench analyse-corpus` command and the unversioned Python API
retain the original 0.1.0 behavior. Version selection belongs to the separate
corpus module above. This keeps the protocol-bound benchmark CLI bytes and
behavior unchanged; the protocol lock is not regenerated for the corpus repair.

Keep source permissions and the human review requirements below in force. An
identity repair does not validate extraction accuracy or idea coverage.

## Gold set and validation

The first empirical release requires 100 double-annotated documents, stratified over time, model family, post length and commentary type. It reports span and relation precision, recall and F1; exact and relaxed span matching; per-class support; adjudication; inter-annotator agreement; and errors on held-out posts.

Model-assisted extraction may propose annotations, but the held-out evaluation and normative idea mappings must be human-reviewed.

## Coverage guarantee

Each extracted idea receives a stable `idea_id`, source span, confidence, review state and mapping to one or more requirement, ontology, rubric, test or roadmap record. The coverage report identifies unincorporated ideas rather than allowing a summary model to decide that they are unimportant.

The current empirical bridge already has a narrower executable guarantee: all 48 source-study prompts, eight animals, six mobile objects and both extracted relation classes are represented exactly. This does not substitute for the full Simon commentary study.

## Analysis

Topic prevalence, critique dimensions, model-family trajectories, prompt variants, artifact complexity and commentary sentiment are descriptive. Causal claims about model improvement require prospective bridge runs or explicit assumptions. Simon's commentary is one historically important annotation layer, not unquestionable ground truth.
