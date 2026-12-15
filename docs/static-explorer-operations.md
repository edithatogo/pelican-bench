# Static explorer operations and technical closeout

## Existing scope and evidence boundary

T13's current specification defines a read-only static inspector of local scorecard
JSON and runner JSONL. It filters recorded results and displays the imported JSON.
It neither renders supplied SVG, runs a scorer, verifies provenance nor collects
study responses. Rich visual comparisons and voting remain prospective features in
that specification. Human usability, accessibility co-design and scientific
calibration remain separate requirements for their respective studies.

This document applies the repository's existing operational procedures and release
policy to that static component. It introduces no new study, score or acceptance
requirement. Phase completion concerns bounded software behavior at E2; it does not
assert independent human review or sustained E5 operation.

## Resource and security checks

The input contract limits an import to 2,000,000 UTF-8 bytes and 1,000 records. Each
parsed file additionally admits at most 64 levels below its normalized batch root
and 100,000 JSON values/containers. An iterative traversal checks both limits before
the view changes. This prevents a small, deeply nested document from being accepted
and later overflowing the browser's JSON serializer. Validation errors preserve
the previously accepted rows and inspected JSON.

The qualification checks use the following engineering budgets, declared before
the closeout measurements:

| Check | Acceptance budget |
| --- | --- |
| Parse and filter a maximum-record batch in Node | Each observed run below 2 seconds |
| Browser import and filter a maximum-record batch | Each operation below 5 seconds |
| Browser inspect a near-maximum-byte record | Below 5 seconds, with no page error |
| Malformed/deep/node-heavy imports | Explicit rejection; previous rows/details preserved |
| Imported HTML, SVG and executable-looking text | Literal text only; no new DOM markup or page request |
| Local recovery drill | Detect changed/missing files, restore exact snapshot hashes, rerun browser checks |

These limits qualify the recorded runtime and fixture; they are not response-time
guarantees for every device. The byte, record, depth and node guards remain enforced
independently of measured timing. Generated adversarial records are software
fixtures and contain no participant data or model observations.

The application uses text-only DOM writes. Its content security policy disables
connections, forms, images and objects and permits only local scripts/styles.
No Python or npm runtime dependency is installed by this static Space. The browser
qualification dependency stays in the separately locked scene-renderer tooling.
Tests must record the actual browser and runtime, including any explicit local
Chromium executable; a cached browser is not described as the hosted CI runtime.

## Ownership and incident response

The benchmark steward already owns external publication and repository operations
under `docs/operational-procedures.md`; this component does not appoint an invented
backup or transfer that authority. The same incident classes, escalation and
decision-log procedure apply. A reviewer may prepare a tested fix and exact payload;
publication proceeds only through the existing authorized publisher.

For suspected execution, upload, source substitution or incorrect display, retain
the application revision, source commit, file hashes and a disposable reproducer.
Do not request participant files, provider credentials or sealed benchmark records
as diagnostic attachments. Stop further promotion of the affected revision, run
the source contract and browser checks, and record the repair. A failing imported
record must never cause a silent change to the underlying benchmark result.

## Recovery and publication

The public development Space's initial verified revision is
`29ee79665330ca4c96755f9592d8213d7cd1d6ab`, bound to source
`53efee37b0d33df01c1c3d449c1e0a56d392b67b`. Its immutable read-back and separate live
HTTP observation are retained in the dated track-completion evidence directory.
The host adds platform metadata to delivered HTML; only the application JavaScript
and CSS were byte-identical in the HTTP observation. Do not mistake live HTML
injection by the hosting platform for exact application-source identity.

The deep-JSON repair needs a new reviewed publication. The old revision remains a
historical receipt and is not a qualified rollback target for that known defect.
After publishing the reviewed repair, retain its source/Hub revision and manifest;
use that fixed version as the recovery baseline. If no previously qualified version
addresses an incident, suspend the affected viewer rather than restore a known
unsafe revision.

Recovery proceeds from the immutable reviewed source and publication manifest:

1. Recover the four application files (`README.md`, `index.html`, `explorer.mjs`,
   `styles.css`) into a new staging directory and compare their SHA-256 values with
   the retained manifest. Reject missing, additional, changed or symlinked assets.
2. Run the existing static contract and loopback browser checks on the exact
   recovered payload. Imported files remain local and no external service is called.
3. Preview the existing explorer publisher. An authorized apply creates a new
   publication commit; it does not rewrite historical Git/Hub objects or result data.
4. Verify every intended file at the immutable receiving revision, then check live
   application delivery. Retain both observations and update the recovery baseline.

The closeout's local corruption-and-restoration drill establishes only those tested
offline recovery mechanics. It does not claim an actual production rollback,
provider availability guarantee or independent operational acceptance. Final
full-harness reception and the reviewed repair's immutable publication read-back
remain required before whole-track archival.

## Compatibility, migration and later work

The former hosted Gradio evaluation is superseded by static inspection. The existing
`pelicanbench.explorer.evaluate` Python API remains the canonical local evaluator;
the viewer never recomputes imported values. Valid, bounded fixture records must
have identical parsed representations before and after a viewer change. The depth
and node repair intentionally rejects pathological inputs that previously failed
at inspection; it changes no score, threshold, task identifier or scientific claim.

Apply `docs/release-policy.md` to future schema/display changes. Retain old receipts
and give migrations explicit version and source bindings. Any later remote data
fetch, SVG execution, participant collection, voting or judge invocation changes
the present privacy/security boundary and requires its own reviewed contract and
qualification. Global empirical-release blockers remain open where their actual
calibration, study or reproduction evidence is absent.
