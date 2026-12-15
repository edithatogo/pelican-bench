# Requested-track completion follow-up

**Date:** 15 December 2026. **Base:** main
`45fc51bb759ecf2890752fc13de6a6e7db8008a9`, received through PR #211.
**Requested tracks:** T02, T03, T04, T05, T11 and T18.
**State:** implementation, independent review and protected verification passed for
`975abbc221e7b29b3e9617d594a30fef1d432f45`. Integration and issue reconciliation are
tracked by [PR #245](https://github.com/edithatogo/pelican-bench/pull/245).

## PR-first check

PR #211 was already merged. The current open-PR collection was empty, and the
receiving main tree was `4c45a95e34ec6da4c82e7caf73ad316f1f3581b9`.
The prior requested-track fixes were present. This follow-up uses an isolated
checkout of that exact receiving commit and preserves the prior staged workspace.
See [the preflight receipt](../benchmark/evidence/requested-track-followup-2026-12-15/pr-preflight.json).

## Additional implementation

| Track | Change | Acceptance boundary |
| --- | --- | --- |
| T02 | Add read-only Ubuntu/macOS tagged-source recovery and comparison against the exact retained receipt. | A configured workflow is not a hosted result. A successful source replay does not establish an actual published-package recovery or operational appointment. |
| T03 | Prepare unchanged JSON-LD exports, a resolver registration template, manifest and 108 local identifier traces. | The namespace remains unregistered. The target is deliberately unresolved until licence/version/hosting review; no Apache or live-resolver claim follows. |
| T04 | Repair annotation and idea identity collisions across documents and revisions. The separate corpus CLI defaults to pipeline 0.2.0 with source/document/content identity; 0.1.0 remains available for exact replay. | Extraction labels, the original CLI and canonical fixtures remain unchanged. Machine proposals do not establish human-reviewed commentary coverage. |
| T05 | Accept the steward-approved six-SVG MIT source decision, verify all acquired bytes, bind permission to the exact inventory and rerun descriptive analysis. | Source permission is now recorded. Empirical admission and actual generation/model provenance remain open. |
| T11/T18 | Add a separately versioned, dependency-free HTTP adapter and browser interface over the existing collection service, restricted to explicit synthetic loopback use. | Public hosting, production identity/recovery/private storage, real participant collection and accessibility co-design remain separate acceptance requirements. |

## Corpus identity compatibility

Two documents from the Simon importer share an archive source identifier but have
different record identifiers. The former annotation pipeline ignored the latter,
so distinct documents could share annotation IDs and idea IDs. Version 0.2.0 binds
both identifiers to the document and exact text, records a source span and carries
the historical ID mapping. That mapping is explicitly many-to-one when the old
identifiers collided. A content-derived fallback does not prove independent
publication identity.

The separate `python -m pelicanbench.corpus_cli annotate-corpus` command defaults
to 0.2.0 and offers `--pipeline-version 0.1.0` for exact historical replay. The frozen
`pelicanbench analyse-corpus` command and unversioned Python API keep their original
0.1.0 behavior. The original CLI bytes and protocol lock remain unchanged. The
versioned command reproduces the original full output for all three canonical
fixtures at a fixed clock; semantic summaries remain equal. Review also found that
an empty input could bypass version validation, which now occurs at the separate
command boundary before reading any rows.

See [the method and replay commands](simon-corpus-method.md) and
[the original regression/compatibility receipt](../benchmark/evidence/requested-track-followup-2026-12-15/t04-corpus-identity.json).
The later [CLI receiving-fix receipt](../benchmark/evidence/requested-track-followup-2026-12-15/t04-corpus-cli-receiving-fix.json)
records restoration of all 61 frozen protocol file identities and the separate
versioned entry point without rewriting the earlier receipt or protocol lock.

## Rights and archival decisions

Two independent agent runs checked the [candidate decision](t05-candidate-rights-decision-2026-12-15.md)
against the original upstream licence, its express SVG scope and all eight
metadata rows. The repository's rights runbook reserves final source admission
to the steward; an external legal reviewer is not required. The panel receipts
are evidence for that decision, not the decision itself. Model attribution,
generation timing, semantic calibration and empirical temporal validity are
unchanged by a source licence.

The separately approved [archival proposal](track-archive-handoff-proposal-2026-12-15.md)
retains all original acceptance in linked successors before any engineering scope
is archived. The steward approved that scope separation in this task. Its baseline
binds all 18 original specification/plan/metadata files, 22 incomplete plan tasks
and three incomplete work packages. Detailed method requirements and conditional
specification tasks also survive the transfer. The original engineering issues
close only after protected reception; the acceptance successors remain active.

| Engineering archive | Active acceptance successor | GitHub parent |
| --- | --- | --- |
| T02 | T22 — Contract operational acceptance | [#216](https://github.com/edithatogo/pelican-bench/issues/216) |
| T03 | T23 — Ontology empirical and namespace acceptance | [#221](https://github.com/edithatogo/pelican-bench/issues/221) |
| T04 | T24 — Commentary permission and empirical acceptance | [#226](https://github.com/edithatogo/pelican-bench/issues/226) |
| T05 | T25 — Source admission and temporal acceptance | [#231](https://github.com/edithatogo/pelican-bench/issues/231) |
| T11 | T26 — Hosted deployment and operational acceptance | [#238](https://github.com/edithatogo/pelican-bench/issues/238) |
| T18 | T27 — Participant and accessibility acceptance | [#244](https://github.com/edithatogo/pelican-bench/issues/244) |

The three unfinished packages move from #76, #172 and #173 to #234, #236 and
#242 with unchanged criteria. The original package issues are superseded only
after receiving checks pass; their criteria are not marked complete. The full
graph contains 28 tracks, 112 phases, five release blockers and 33 nested packages.

The [source-admission receipt](../benchmark/evidence/requested-track-followup-2026-12-15/t05-source-steward-decision.json)
records the separate exact-artifact approval. All six SVGs and the MIT notice
match the three required fixity checks. A new permission scope binds the source,
manifest path and manifest byte hash so editing the inventory cannot add another
artifact under the same decision. The fresh six-outcome analysis preserves the
animated rejection and keeps empirical and release claims false.

## Evidence

All follow-up receipts are in
[`benchmark/evidence/requested-track-followup-2026-12-15`](../benchmark/evidence/requested-track-followup-2026-12-15/).
They preserve exact input hashes, separate local results from hosted observations,
and retain unresolved permissions, deployment, operational and participant gates.
Independent review passed the corpus identity, exact source-admission, HTTP/browser
and archive-preservation checks. The archive review verifies all 18 original
track files and the complete T04 method byte-for-byte, all pending and conditional
tasks, unchanged package criteria, unchanged release-blocker semantics and 147
current Markdown links. Its only finding was the old README graph count, which
is corrected to 145 parent/phase/blocker items with packages counted separately.

The first two full local harness attempts were terminated with exit 137 during
pytest, without a complete result. Their actual logs are retained. Targeted
resource diagnosis reproduced termination while accumulated repository copies
occupied shared temporary memory; the same test passed when its own copies were
removed. Disk-backed temporary storage and hosted CI provide subsequent full
verification. One outdated publication test expected four source records after
the approved fifth source was added. It now compares the exact exported source
identities against the registry; all ten publication metadata tests pass.

The third local attempt reached at least 63% before the workspace disconnected.
Its final result and temporary log were unavailable after the runtime reset, so
it is not counted as a pass. The hosted full run completed 1,987 passing tests and
five explicit optional skips, with 92.29% combined coverage, but correctly failed
the changed frozen CLI hash. The receiving correction restores all 61 locked
inputs and moves version selection into the separate corpus module above.

The receiving security audit also required explicit qualification checks in the
two new scripts. All 43 original predicate expressions are retained in calls that
raise on failure independently of assertion compilation settings. The local
browser subprocess has two scoped review comments for its operator-selected
interpreter and fixed argument list; no global scanner baseline is changed.
The PR review's failed-image transition finding is addressed by clearing old
response state before loading and enabling a new assignment only after its own
media and empty fields are ready. Its regression is part of hosted Chromium
qualification. See `initial-receiving-findings.json` and the follow-up review
receipts in the evidence directory.

## Protected receiving verification

All eight required checks passed for implementation commit
`975abbc221e7b29b3e9617d594a30fef1d432f45`: Python 3.14, Python quality, installed
wheel, privacy and secrets, renderer bridge, Rust, security audit and ontology
SHACL. The full hosted `scripts/harness.sh` completed with `HARNESS_OK`, **1,992
passing tests, five explicit optional skips and 11 passing subtests**. Combined
coverage is **92.30%**, above the unchanged 90% gate; line coverage is 94.39% and
branch coverage is 86.05%. The separate required renderer and SHACL jobs passed
their actual-engine checks. The optional mutation extra and dedicated OCR lane
are not inferred from their full-suite skips.

The [protected verification receipt](../benchmark/evidence/requested-track-followup-2026-12-15/protected-receiving-verification.json)
binds the exact tested tree, required check identities, full-harness results and
retained artifact metadata. This supersedes the initial failed receiving attempt
as current implementation evidence without rewriting its historical record.

Fresh Ubuntu and macOS clones both passed the same complete 1,992-test harness
with 92.30% combined coverage. Their actual replay artifacts agree on the source
tree and deterministic result hash. The separate tagged-source recovery also
passed on both systems: 19 files, 16 schemas, 33 accepted fixtures and 33 rejected
malformed fixtures. The [cross-platform receipt](../benchmark/evidence/requested-track-followup-2026-12-15/cross-platform-receiving-verification.json)
includes the downloaded comparison result and its verified artifact digest.
These runs remain source-reproduction evidence; they do not substitute for an
appointed backup steward or independently witnessed published-package recovery.

The [HTTP and browser receiving receipt](../benchmark/evidence/requested-track-followup-2026-12-15/t11-t18-http-browser-receiving.json)
records 18 synthetic HTTP responses, nine actual Chromium stages, one deliberately
failed media request, no JavaScript errors and a clean server exit. The failed-media
regression confirms that stale answers cannot be submitted under the next
assignment and that reloading produces empty fields. The isolated browser tooling
audit, official SDK replay and container qualification also passed. Source hashes
and Git blob identities match the tested implementation. The corresponding PR
review thread is resolved after independent review and the hosted regression.

The subsequent evidence and metadata commit changes no runtime source or gate.
It must satisfy the same protected checks before merging. Main reception and the
native GitHub issue relationships are verified after the protected merge; the
source-bound receipts do not claim those later events in advance.

No normative score, ontology source, frozen study protocol or historical receipt
is changed by these engineering repairs.
