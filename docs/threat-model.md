# Threat model

## Assets

Hidden/rotating tasks, rights-controlled source material, provider credentials,
model outputs, human annotations, scorer integrity, release manifests and public
trust.

## Threats

- Malicious SVG scripts, external loads, XML entities, oversized paths and
  renderer denial of service.
- Hidden text, metadata or visual prompt injection targeting learned judges.
- Public-scorer overfitting, task leakage, exact-prompt memorisation and
  benchmark-specific fine-tuning.
- Judge family self-preference, correlated ensemble errors and human rater bias.
- Supply-chain compromise, unpinned actions, arbitrary model code and mutable
  model endpoints.
- Rights violations, attribution loss and private Entire checkpoint leakage.
- Metric drift, silent scorer changes, cherry-picked samples and false precision.

## Controls

Bounded parsing, deny-by-default artifact policy, offline rendering, isolated
containers, rotating challenge tasks, family-diverse judges, bridge sets, manual
rights gates, content hashes, immutable revisions, dry-run remote writes,
attestations and public threats-to-validity reports.

## 15 December 2026 review controls

- Explicit Boolean public flags prevent string coercion from exposing sealed tasks.
- Rights decisions govern actual record uses and nested content, not just known
  source identifiers. The later exact-inventory admission below records the
  separately approved six-SVG source scope.
- Pairwise agreement uses canonical pair orientation and distinct raters; singleton
  observations cannot distort its chance marginals. Unreplicated reliability and
  non-finite or unordered trajectory inputs cannot manufacture valid estimates.
- The fixed CPU canary verifies immutable model/runtime/licence bytes and records
  every attempt. Quantisation, one model and a small public task set limit inference.
- Development Hub exports use a fixed allowlist, explicit public flags and byte
  read-back at an immutable remote revision. They contain no participant data.
- Publication preparation retains missing reference verification and authorship
  decisions. Automated protected-literal checks do not establish factual support.
- Release uploads refuse conflicting assets and basename collisions instead of
  overwriting previously published evidence.

The detailed comparability determination is in
`docs/v1-pilot-amendment-008.md`. Browser contracts and agent review remain technical
evidence; human usability, expert validation and independent reproduction require
the corresponding real observations.

## Requested-track follow-up review

Bibliographic field names alone do not establish metadata-only use: a complete
source artifact can be placed in a permitted scalar field. Bounded plain-text,
hash, date and link checks close the reproduced paths while source-aware rights
review remains necessary for content indistinguishable from a genuine title.

Malformed competency references must be rejected before logical compatibility
evaluation. A lookup failure is not evidence that a valid animal/object/relation
combination is incompatible. Similarly, a completeness report must account for
duplicate source records before deduplication; unique coverage alone can hide a
malformed feed. The corrected gates preserve existing canonical outputs and
historical reports, as recorded in D051 and the requested-track review receipt.

## Approved engineering and source handoff

An admitted source identifier is not permission for arbitrary future files. The
steward-approved six-SVG decision binds the exact inventory path and byte hash;
replacement manifests, additional files, relabelled sources and unrelated corpus
uses cannot inherit it. Scope markers are indivisible: retaining a decision
receipt while removing its scope and inventory must fail closed. Three fixity
checks preserve the reviewed upstream bytes, including original line endings.
Historical receipts remain immutable, and the animated rejection stays in the
analysis denominator.

The optional HTTP collection surface accepts only explicit synthetic loopback
operation. Exact Host/Origin checks, bounded request resources, closed operator
routes and scoped authorization protect the underlying collection service.
Cancellation must not release capacity before a worker stops. Consent retries
require a separate client nonce and the original invitation and consent, with a
bounded in-memory lifetime; they cannot extend absolute session or withdrawal
deadlines. Delayed browser responses must not restore forgotten credentials.
No browser storage, remote request or URL token is part of the qualified interface.
These controls do not establish production deployment or participant governance.

The archival handoff preserves every outstanding requirement in a linked active
track and retains the original files byte-for-byte. Automated tests enforce the
approved mapping, unchanged evidence levels and release blocker criteria. An
engineering archive cannot serve as evidence for scientific or operational
acceptance. See D052 and `conductor/acceptance-transfers.json`.

## Retained compressed evidence

Tracked-text scanning does not inspect compressed contents. The supplemental lane
reads immutable changed ZIP blobs and bounds sizes, expansion, paths, framing and
CRC validation. Unsupported binaries, links, malformed archives, missing runtime
dependencies and incomplete provider coverage fail closed. Overlapping UTF-8 chunks
and metadata retain original sensitivity paths and literal filename components.
Blocking receipts redact paths. Both provider references use one reviewed commit;
extracted contents stay transient. Scheduled baseline scans retain their original
scope; this lane does not establish TAR/XZ, PNG/MP4 or whole-history coverage.
