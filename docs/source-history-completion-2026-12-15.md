# Source and history implementation review — 15 December 2026

This record covers the T01/T04/T05 engineering and public-source acquisition work.
It does not claim independent human rights review, a completed commentary study,
authenticated model runs or calibrated semantic scores. Whole-track closure remains
subject to the Conductor review and full harness.

## T01: accepted inventory and current controls

The 23 August addendum to
`docs/rights-review-packet-t01-2026-08-19.md` records a steward acceptance of two
headless-agent panel receipts for the then-frozen inventory. The packet's historical
label “D042” collides with a later, different decision-log entry. Cite the dated
packet and exact hashes below rather than treating that label as a new independent
human review. The historical packet remains unchanged.

| Accepted input | SHA-256 |
| --- | --- |
| `data/sources/source-registry.json` | `2270abde106c3a5962f04947eb38f1d67472354456fb5e3a41d93ffd0024f793` |
| `data/sources/rights-ledger.json` | `db3e940c1939947315baabb406804fc1cb915ba14f270254ab3466127d1bf73f` |
| `data/fixtures/corpus.jsonl` | `bf9f559ef4fe467044f12adb0052730fde79fa233cc5f381cc5b786ebc9090e5` |
| `data/fixtures/historical-observations.jsonl` | `858683f52118db73da21eb4ca89edb80421c08463f6e81f9e419415090dc73b6` |
| `data/derived/castillo-2026-prompt-corpus.jsonl` | `58827ed65540e4bb828d5d72525fd2b2cae9a605c606f9a9224cd46036610d33` |

All five byte bindings still match. The original disposition excluded restricted
historical bytes and did not authorize new third-party material. The current tree
retains only the new MIT source's links, hashes and publication metadata in
`data/candidates`; no raw candidate artwork or copied licence file remains. The newly
captured Simon metadata uses an existing metadata-only decision but is not part of
the old five-input receipt.

The executable audit now checks decision-to-use compatibility: a link-only source
cannot carry raw article text, arbitrary nested payloads or a contradictory rights
label, and unsupported/duplicate ledger decisions fail closed. Known restricted
sources cannot bypass their ledger decision with a project-original label. The
original technical audit covered 248 JSONL records and found no record-level
violations; its exact input hashes are in
`benchmark/evidence/source-history-2026-12-15/current-rights-audit.json`. This is E2
technical evidence, not an independent permission or legal determination. That
audit omitted raw files in the candidate directory. The post-review correction
extends the executable audit to those files; it does not retroactively turn the
earlier receipt into source clearance.

## T04: complete dated index, incomplete commentary study

The official [tag archive](https://simonwillison.net/tags/pelican-riding-a-bicycle/)
was read across all six advertised index pages. It contained 164 unique canonical
post URLs, matching the page's advertised population. The
[Atom feed](https://simonwillison.net/tags/pelican-riding-a-bicycle.atom) contained
30 of those URLs, leaving 134 absent from the feed. The first page was re-fetched
byte-identically to guard against pagination changing during acquisition.

`data/sources/simon-archive-2026-12-15.json` records the retrieval interval, each page
hash and count, feed hash, complete URL inventory, missing feed URLs and the recheck.
The accompanying `data/derived/simon-*-metadata-2026-12-15.jsonl` files retain only
bibliographic fields and fixity. Article bodies and linked images/SVGs were not
retained. `scripts/audit_simon_archive.py` provides the same bounded acquisition
and coverage comparison for a new output directory.

This completes the dated bibliographic enumeration; it does not complete NLP
coverage. The existing protocol still requires a compatible raw/derived source
decision, a backup corpus custodian, 100 double-annotated documents, measured
span/relation performance, adjudication and human-reviewed held-out idea mapping.
No synthetic document or agent annotation was substituted for those requirements.

## T05: dated acquisition and current metadata-only disposition

The [upstream source](https://github.com/bbinwang/pelican-bicycle/tree/f57fa0b6587d4d7a4dbea95a06d850fb07200c61)
expressly applies MIT to SVG artwork and configuration in its
[licence statement](https://github.com/bbinwang/pelican-bicycle/blob/f57fa0b6587d4d7a4dbea95a06d850fb07200c61/README.md#license).
The [permission notice](https://github.com/bbinwang/pelican-bicycle/blob/f57fa0b6587d4d7a4dbea95a06d850fb07200c61/LICENSE)
and six unchanged SVGs were acquired at original PR #211 commit
`53efee37b0d33df01c1c3d449c1e0a56d392b67b`. Their byte sequences matched the
upstream Git blob identifiers and SHA-256 inventory entries.

Post-review correction: that commit included the raw files without a new recorded
rights-ledger decision. A candidate directory in a public Git repository still
redistributes its contents; `release_eligible:false` did not satisfy the repository's
rights policy. The receiving tree therefore removes all seven copied files and
retains only their immutable URLs, hashes, lengths, dates and former filenames.
The current manifest binds the original acquisition revision and inventory hash
`sha256:cf716d9b0184d3d7b1997ddf56ae285edf010bff614a8f75325879d6dcb429cb`.
This correction does not erase files from the earlier public commit or rewrite the
historical acceptance packet. New redistribution requires its own recorded decision.

| Introduction commit | Publisher Git timestamp | SVGs |
| --- | --- | ---: |
| `8dec7ffc5bac8eda112d7ed5bdde6177dbf329d6` | 2026-08-02 15:17:56 UTC | 4 |
| `b14acbb2ebe9d9be5f0dec3d35d8f4ae6fcaa432` | 2026-08-16 09:29:51 UTC | 1 |
| `f57fa0b6587d4d7a4dbea95a06d850fb07200c61` | 2026-12-13 04:26:38 UTC | 1 |

These are publication-commit timestamps, not generation times. Filenames provide
publisher-declared model labels; no immutable model revisions, original run receipts
or independent generation attestations are available. The convenience archive uses
different models/settings and cannot estimate causal improvement or reliability.

The dated canonical static analysis accepted and rendered five SVGs; it rejected
the animated Qwen3.8 SVG and retained that failure in the six-artifact denominator.
The original analysis report remains byte-identical, binds the original acquisition
manifest and unchanged accepted ledger, records the actual runtime and remains
`E2`, `release_eligible:false` and
`empirical_release_claim_permitted:false`. Source counts and nonblank rendering do
not establish anatomy, mechanics, species recognition or interaction success. It
does not claim that the current tree retains or can reanalyse those raw artifacts.
The current analyzer refuses the metadata-only inventory. It also checks actual
candidate-file presence against a compatible ledger decision before reading bytes;
candidate labels and manifest approval flags do not grant permission.
Candidate metadata accepts bounded identifiers, confined paths, fixity hashes, ISO dates
and brief attribution text. It rejects nested payloads, raw markup and substantial prose
in otherwise permitted fields. These schema limits do not establish rights clearance
or general de-identification of arbitrary content.

`longitudinal.py` now orders offsets by UTC instant, rejects nonfinite values and
duplicate observation identities, and bounds input streams. It preserves the prior
slope formula on valid finite inputs. Earlier fixture observations, scorer rules and
frozen evidence remain unchanged. The operational and compatibility procedure is in
`docs/longitudinal-image-analysis.md`.

## Verification and unresolved gates

The original focused source-rights, archive, candidate-integrity and longitudinal
suites passed 78 tests. Those regressions first failed on the previous implementation:
restricted payloads were accepted, offset timestamps could reverse chronological
trend direction, duplicate/nonfinite observations were not rejected, and an
unbounded input stream could be fully consumed. Existing longitudinal reference
tests still verify the preserved formula. Ruff, Ty and Basedpyright pass for the
owned Python modules and scripts at that checkpoint. The post-review candidate
regression separately reproduced the missing coverage: an unregistered raw SVG in
`data/candidates` passed the old audit despite being redistributed by Git. The
corrected audit rejects that file, unrelated-use decisions, undeclared or changed
candidate bytes, and symlinks. Analyzer regressions now generate disposable
project-original SVGs and their exact byte/Git-blob hashes; they do not require the
external artwork to remain in the test repository.

T01 may be reviewed as a scoped E2 rights-control closeout using the dated accepted
inventory; it must not be described as new independent human source approval. T04
remains blocked on its source, custodian and empirical annotation requirements.
T05 retains a dated acquisition analysis and a metadata-only candidate inventory;
new source admission, semantic validation and a qualified temporal study remain
open. A passing engineering harness cannot supply those missing observations.
