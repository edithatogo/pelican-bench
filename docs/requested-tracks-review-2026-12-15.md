# Requested-track implementation and review — 15 December 2026

## Scope and preflight

The owner requested T01, T02, T03, T04, T05, T11 and T18 implementation,
Conductor review, fixes and archival, with PR inspection first. The preflight
found [PR #211](https://github.com/edithatogo/pelican-bench/pull/211) already
implementing the wider programme at `cba32800cf2256183dffc6e7eba527bc3a648637`.
Main was `9560ca732ac055e0c0d1867c717c39feccc5116f`, received through PR #207.
The requested engineering work was therefore reviewed from the existing PR.
No competing implementation or change to unrelated active work was needed.

The checked head had passed all eight protected checks. A separate native Penpot
qualification had failed and was already under active repair outside these seven
tracks. Its failure and the wider programme's receiving work remain distinct from
this scoped review. Checks on the earlier head do not qualify a later revision.

The Conductor implement/review adapters and each requested track's specifications,
plans, metadata and evidence were read. Independent agent reviews covered the
source controls, T02–T05 and T11/T18. These were engineering reviews, not human,
legal, participant or independently witnessed operational evaluations.

## Findings and applied corrections

| Track | Reproduced finding | Correction and regression evidence |
| --- | --- | --- |
| T01 | A complete synthetic SVG passed the link-only audit in nine permitted scalar/category locations, including `title`, `author`, `url` and `content_sha256`. | Bound UTF-8 metadata strings and category lists; reject raw markup and control characters; validate hashes, nonempty HTTP(S) links and dates. The initial regression run had 26 failures and three valid controls. The final metadata suite has 32 passing tests. |
| T03 | Unknown animal, object or relation identifiers became successful expected-negative competency results after a `KeyError`. | Validate references before logical evaluation and stop treating lookup failure as incompatibility. All six new cases failed before the correction; all 53 boundary tests pass afterward. |
| T04 | Repeated Atom records sharing an entry ID disappeared before duplicate URL accounting and could falsely establish feed completeness. | Keep conflicting-content validation, then count original feed records. The new duplicate regression failed before correction; three duplicate/conflict cases and the 26-test nearby suite pass afterward. |
| T11 | Current plan/work-package summaries still described transport/image qualification as unfinished after the successful hosted receipt. | Link the actual hosted container receipt and repaired explorer revision. Keep live endpoint deployment and participant-service qualification open. |

The T01 independent reviewer also reproduced a false positive for the legitimate
title `Testing x < y and y > z`. The tag detector was corrected before integration.
Positive cases preserve Unicode, empty and null optional values, HTTP/HTTPS links,
opaque Atom identifiers, `Metadata:`/`Data:` prose and spaced inequalities. The
metadata contract does not infer permission or identify arbitrary short or encoded
source content; source-aware review remains necessary.

No additional executable correctness defect was reproduced in T02, T05 or T18.
Their remaining acceptance criteria were checked against the current evidence.

## Compatibility and evidence boundaries

- All five previously accepted source inputs retain their exact hashes.
- All 194 restricted Simon metadata records remain byte-identical and pass the
  corrected audit; the complete audit passes all 248 sourced records.
- The seven canonical ontology sources, their feature profiles and JSON-LD
  exports are unchanged. All four canonical competency results are unchanged.
- The dated archive comparison retains all 19 shared report fields: 164 archive
  posts, 30 feed posts, 134 feed omissions and no duplicate feed URLs.
- Existing task commitments, protocol locks, scoring, frozen T14 evidence and
  historical receipts are unchanged. No new source is admitted or raw historical
  artwork redistributed.

Compatibility is unchanged for canonical valid inputs. Invalid metadata, unknown
ontology references and duplicate-feed inventories now fail the intended checks.
Those diagnostic corrections must not be described as new empirical validation
or as retroactive changes to the retained reports. D051 records this determination.

## Verification

The exact implementation tree is `2af49c619b2e2ea0e4070ae5d1ad69ea9bce4bdd`,
recorded in implementation commit `50d48b4719db13ace6f6249b714fd2a6ddc4d882`.
The isolated environment was built offline from the unchanged lock with Python
3.14.11. The complete `scripts/harness.sh` finished with `HARNESS_OK`:

- **1,857 tests passed**, with two explicit optional-tool skips.
- **92.29% combined line/branch coverage**: 94.41% line coverage and 85.90%
  branch coverage. The repository gates the combined rate and line rate.
- All **11 taxonomy groups** passed and all **nine mutation sentinels** were killed.
- Repository/schema/rights contracts, deterministic replay, fuzzing, renderer
  bridge, SBOM/publication packaging, Ruff, Ty and canonical Pyright gates passed.
- Public-API type completeness was **93.8%**.

The skipped tests required the optional genuine SHACL engine and native mutation
extra. Vale, Rust, Mojo, nightly Rust and free-threaded Python were unavailable
locally; their checks are not claimed as local passes. Entire reported enabled
configuration, no active captured session and hooks needing trust review. This
does not establish a development-session checkpoint.

The retained receipt and full log are
`benchmark/evidence/requested-track-review-2026-12-15/review.json` and
`benchmark/evidence/requested-track-review-2026-12-15/harness.txt`.
Later evidence/Conductor documentation changes receive their own contract and
prose checks. Final protected CI and main reception must be read from PR #211;
this local receipt is not a main-merge receipt.

## Archive disposition

| Track | Reviewed state | Remaining whole-track acceptance |
| --- | --- | --- |
| T01 | Existing accepted E2 technical archive retained; follow-up control defects fixed. | New source admission and independent human/legal conclusions are outside that accepted archive. Main reception remains a separate step. |
| T02 | P0–P2 complete at E2; P3 partial. | Backup contract steward and independently witnessed recovery of an actual published release with its prior receipt. |
| T03 | P0–P2 complete at E2; P3 partial. | Expert ontology review, real annotation validation, w3id registration and independent operational evidence. |
| T04 | P0–P2 complete at E2; P3 partial. | Compatible raw/derived-source permission, backup corpus custodian, 100 double-annotated documents, adjudication and held-out idea mapping. |
| T05 | P0–P2 complete at E2; P3 partial. | Artifact-specific admission, authentic generation/execution provenance, calibrated semantic annotation and empirical temporal validation. |
| T11 | P0–P1 complete; P2 partial at E2; P3 planned. | Eligible live compute-Space deployment and endpoint replay; production participant runtime/private storage remains separate. |
| T18 | P0–P2 complete at E2; P3 partial. | Participant co-design, native assistive-technology evaluation, qualified production collection/consent/private storage and actual human studies. |

Read-only T11 verification confirmed the published dataset and running repaired
static explorer at their recorded immutable revisions. The connected personal
account remained non-PRO and the intended OpenEnv Space was unavailable. Current
[Hugging Face documentation](https://huggingface.co/docs/hub/spaces-overview)
requires a qualifying plan to create a personal Docker Space. No plan or hardware
upgrade was activated.

The six unfinished tracks remain active under their existing acceptance criteria.
The Conductor work graph must be synchronized after the final PR revision reaches
main: close the accepted T01 parent/P3 only then, preserve the six active parents,
and reopen T11 P2 to reflect its explicit unfinished live surface. No participant
result, independent witness, source permission or paid entitlement is fabricated
to obtain an archive status.
