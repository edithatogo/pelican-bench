# Data card

## Data classes

1. Project-original task specifications, ontologies, SVG fixtures, repair fixtures, and synthetic commentary.
2. Metadata and links describing public historical posts and artifacts.
3. Rights-cleared historical text, images, SVGs, or annotations when separately approved.
4. Prospective model outputs, run manifests, scores, trajectories, and human ratings.

## Rights policy

Public availability does not establish redistribution rights.
[`source-registry.json`](../data/sources/source-registry.json) records identity and
intended use; [`rights-ledger.json`](../data/sources/rights-ledger.json) records the
operative decision by artifact class. The repository redistributes project-original
fixtures, permitted metadata, and the six exact MIT-licensed SVGs in the
[approved inventory](../data/candidates/licensed-history/manifest.json), together
with their [MIT notice](../data/candidates/licensed-history/LICENSE).
The 15 December 2026 steward decision applies to that inventory only. It does not
establish authentic model-generation provenance, scientific admission, or a right
to mirror other historical works. Prospective outputs retain their provider and
per-artifact rights conditions.

## Sensitive data

V1 contains no patient, employment, or other personal sensitive data. Human-evaluation releases use pseudonymous rater identifiers and publish only the minimum required metadata. Free text is screened before release.

## Provenance

Records include source IDs, dates, model and revision identifiers where available, prompt data, rights state, content hashes, and annotation versions. Missing historical fields remain null rather than inferred.

## Known biases

The archive over-represents systems selected for public demonstration, successful or noteworthy outputs, English prompts, SVG-capable systems, and one culturally prominent prompt. The dynamic suite and prospective repeated runs reduce but do not eliminate these biases.
