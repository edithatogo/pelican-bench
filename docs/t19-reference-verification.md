# T19 primary reference verification

## Result and scope

On 15 December 2026, the five current source records were checked against their
primary pages or pinned GitHub source. The actual SourceRight 0.1.20 binary accepted
the canonical CSL and reported five provider candidates, five queued reviews, zero
metadata conflicts and zero errors. Its five remaining warnings are missing DOI
warnings for web pages, a social post and software/source repositories. No DOI was
invented. A provider candidate establishes the recorded bibliographic observation;
it does not establish scientific support, human review or permission to reproduce
the source.

The execution receipt is
`benchmark/evidence/all-tracks-2026-12-15/t19/execution-receipt.json`.
It identifies the exact binary, source files, bundle and reports. The executable
release is pinned to commit `6df14bdda5d95c5ecfe619cd2e456cb47474e015` and binary SHA-256
`9c4379be86a96cc8dc266b4011a6f8fcee3cd00b1e9720a87981ed31e9e5bc36`.
This is the actual release executable, distinct from the older publication provider's
SourceRight submodule. The workflow verifies the same binary digest before execution.

## Observations and corrections

| Record | Primary evidence | Bounded result |
| --- | --- | --- |
| Simon Willison archive | Public tag page | Corrected the publication title to the page title. |
| Rare Insights article | Public article read through the web reader | Reconfirmed the earlier title, byline and 19 April 2026 date correction. Direct HTTP separately returned 403; that failed transport is recorded. |
| Sergio Paniego post | Public post, direct HTTPS 200 and matching canonical URL | Corrected the catalog description to the observed HTML title. The web reader's failure is retained as a transport limitation. |
| Krita CLI | README at `e0980ce92994ec89bd8af95e8f8307da5f9c0a2b` | Corrected the publication title to the source heading; no new publication date or authorship inference. |
| Six admitted bicycle SVGs | README heading at `f57fa0b6587d4d7a4dbea95a06d850fb07200c61` | Corrected publication metadata only. README stays link-only; the prior exact six-artifact rights decision remains unchanged. |

Version 2 of the publication metadata corrections permits an explicitly absent
date or creator. It preserves the original value when no correction was observed.
The version 1 contract still requires its creator and date. Historical source
registry bytes are unchanged. The manuscript's two affected BibTeX titles were
corrected as well. No article or README body was copied into the repository.

An actual first tool execution exposed a provider interaction: a numeric HTTP
status of 200 inside candidate data was interpreted as a publication year by the
pinned SourceRight recency scanner. Transport observations now remain in their
separate evidence files. The original report and the report before title corrections
are retained alongside the final report; these failures were not overwritten.

## Binding and review controls

`publications/arxiv/reference-verification.json` binds every exported CSL record to
one bounded primary-observation file by SHA-256. Missing, unknown, duplicate or
stale references fail export. Changed evidence bytes, path escape, symlinks,
oversized files, naive timestamps and claims of an unperformed human review are
rejected. The initial and regression failures were reproduced before implementation;
42 focused publication, evidence and integration tests passed after correction.

The evidence files distinguish observed metadata from unavailable observations.
An unavailable source produces no provider candidate and remains unresolved. An
available source stays queued for bibliographic review; its identity-binding value
of 1.0 is not a calibrated probability of factual accuracy. SourceRight reports are
written outside the immutable generated bundle so they cannot invalidate its
manifest.

The next gates are independent implementation review, the complete repository
harness and the actual hosted provider run on the final source. Scientific review,
authorship/category/licence decisions, empirical results and publication retain
their existing requirements. This increment has no normative score, study-lock,
participant, release or submission effect.
