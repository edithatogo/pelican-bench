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
  source identifiers. Candidate MIT assets remain outside the accepted inventory.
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
