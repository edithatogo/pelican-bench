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

The six-artifact inventory under `data/candidates/licensed-history/manifest.json`
has a new, explicit steward decision following two independent agent reviews.
The decision permits the exact six MIT SVGs and accompanying notice for attributed
descriptive analysis and public repository copying. Their actual bytes match the
reviewed SHA-256 values, Git blob identities and lengths. The README remains linked
metadata. The ledger binds the exact source, manifest path and manifest byte hash;
editing that inventory cannot silently expand the permission.

See the [source admission](t05-source-admission-2026-12-15.md) and its
[acquisition receipt](../benchmark/evidence/requested-track-followup-2026-12-15/t05-source-steward-decision.json).
The field `admission_status: pending-independent-review` continues to describe
empirical benchmark admission. Source permission does not grant that admission.

Original commit `53efee37b0d33df01c1c3d449c1e0a56d392b67b` retained those bytes
before this policy gap was corrected. The dated analysis at
`benchmark/evidence/source-history-2026-12-15/candidate-history-analysis.json`
remains unchanged and binds that original inventory. It records five accepted static
renders and one rejected animated SVG. The correction removes current-tree bytes;
it does not erase the earlier public commit or relabel the original report.

Following that recorded source decision and verified retained inventory, the
offline command can produce a new descriptive report:

```bash
python scripts/analyse_licensed_history.py \
  --output artifacts/licensed-history-new.json
```

The command still refuses a metadata-only inventory. Before byte analysis it
requires a compatible ledger decision and rejects altered bytes, missing notices,
duplicate identities, extra files, path escapes and changes to an inventory-bound
permission. Its regression tests use
disposable project-original SVGs with generated fixity records. Dates in the retained
acquisition report are upstream Git committer timestamps at three
publication commits, not generation times. Model names are publisher attribution;
immutable weight revisions and original execution receipts are unavailable. The
dated output does not authenticate those model labels or establish generation dates.

## Change and incident handling

The existing benchmark steward owns the source admission decision. Keep the original
acquisition receipt and accepted ledger unchanged while review is pending. On a
fixity or permission dispute, stop promotion, retain the questioned inventory and
record a superseding disposition through the existing source-rights incident
procedure. A fresh capture or changed analyzer receives a new report path; earlier
reports are not overwritten. A substantive score or feature change requires a
versioned compatibility determination and paired reanalysis on rights-cleared bytes.

The [new authorized analysis](../benchmark/evidence/requested-track-followup-2026-12-15/t05-authorized-history-analysis.json)
records all six outcomes: five static-profile accepts and one animated rejection.
It remains E2 descriptive evidence with both release and empirical claims false.

The 15 December input hardening preserves the prior slope formula for valid finite
observations; tests compare it against the previous reference implementation. It
corrects timezone ordering and rejects previously accepted duplicate/nonfinite
inputs. No frozen score, normative rubric, historical fixture or protocol receipt was
changed. The exact six-artifact source decision is now recorded; semantic annotation,
authentic generation/model provenance and prospective temporal validation remain open.

The earlier review packet, original acquisition and earlier descriptive report
remain identifiable. The later steward decision adds a bounded source permission;
it does not retroactively relabel earlier evidence or supply empirical validation.
