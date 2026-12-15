# Longitudinal image and SVG analysis

For every rights-cleared artifact, retain the original bytes, canonical render,
renderer version and extraction log. Suggested quantitative features include:

- Canvas dimensions, viewBox, element counts, path commands, transforms, groups,
  reusable symbols, text, embedded images, external references and file size.
- Connected components, wheel count/circularity/alignment, frame graph, pedal and
  handlebar candidates, animal/object bounding boxes and overlap.
- Pelican keypoints and features: bill-to-head ratio, pouch evidence, wing/body,
  leg/foot geometry and species confusions.
- Interface evidence: body support, control contact, feet/pedals, centre of mass,
  occlusion ordering and semantic role.
- Blind captions, atomic question responses and human pairwise outcomes.
- Artifact editability and local-edit preservation.

Time-series plots must display missingness and uncertainty. Renderer, scorer and
annotation revisions are covariates, not invisible preprocessing details.

## Implemented descriptive boundary

`image_analysis.analyse_svg` uses the existing static SVG inspector and canonical
renderer. Source element counts and nonblank renders are diagnostics; they do not
measure species recognition, anatomy, mechanics or interface correctness. Animated
or otherwise invalid inputs remain in the inventory with their rejection reason.
The listed semantic features above remain research requirements until calibrated
annotations and valid model-execution provenance exist.

`longitudinal.timeline_summary` accepts at most 10,000 uniquely identified
observations and one million annotation values. Numeric values and computed summaries
must be finite. Date-only observations use midnight UTC; timestamped observations
require an offset and are ordered by their actual UTC instant. Unknown dates are
counted explicitly and precede dated values for compatibility. The retained slope
is per observation, not per elapsed day or causal progress. Equal-time records retain
their input order, so their index slope must not be interpreted as temporal change.

## Licensed source candidate and reproduction

The 15 December candidate inventory is isolated under
`data/candidates/licensed-history/manifest.json`. The upstream publisher expressly
licenses its six SVGs under MIT; original bytes, the permission notice, immutable
Git links, Git blob hashes and SHA-256 hashes are retained. Independent admission to
the accepted source ledger is pending. A candidate analysis cannot grant permission
or promote itself into an empirical benchmark release.

```bash
python scripts/analyse_licensed_history.py \
  --output artifacts/licensed-history-new.json
```

The script rejects altered bytes, missing notices, duplicate identities, extra files
and path escapes. It measures all six artifacts, with five accepted static renders
and one rejected animated SVG. Dates are upstream Git committer timestamps at three
publication commits, not generation times. Model names are publisher attribution;
immutable weight revisions and original execution receipts are unavailable. The
actual dated output is retained in
`benchmark/evidence/source-history-2026-12-15/candidate-history-analysis.json`.

## Change and incident handling

The existing benchmark steward owns the source admission decision. Keep the original
candidate inventory and accepted ledger unchanged while review is pending. On a
fixity or permission dispute, stop promotion, retain the questioned inventory and
record a superseding disposition through the existing source-rights incident
procedure. A fresh capture or changed analyzer receives a new report path; earlier
reports are not overwritten. A substantive score or feature change requires a
versioned compatibility determination and paired reanalysis on the retained bytes.

The 15 December input hardening preserves the prior slope formula for valid finite
observations; tests compare it against the previous reference implementation. It
corrects timezone ordering and rejects previously accepted duplicate/nonfinite
inputs. No frozen score, normative rubric, historical fixture or protocol receipt was
changed. Independent source admission, semantic annotation and prospective temporal
validation remain open.
