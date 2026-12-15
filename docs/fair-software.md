# FAIR research software assessment

PelicanBench adopts the estate's optional FAIR software profile as an **advisory,
provisional assessment**. The 15 December 2026 review covers the public research
software and its bundled metadata. It does not establish empirical benchmark
validity, independent reproduction, a preserved release or FAIR certification.
The [assessment record](evidence/fair-software-2026-12-15.json) identifies the
base commit, selected ARDC answers and remaining evidence. That record preserves
the original local observation. The separately reviewed central opt-in was then
received through [repository-standards PR #500](https://github.com/edithatogo/repository-standards/pull/500)
at `44d047c547f64f36072c2dfef24f0e28db2ce93d`, with assessment status
`requested`. The [reception record](evidence/privacy-policy-reception-2026-12-15.json)
binds the protected integration. This registration does not promote the local
assessment to validated or accepted.

The subsequent [receiving observation](repository-reception-2026-12-15.md#fair-observations)
records the actual default-branch run after PR #249 merged. It found repository,
licence and citation metadata, did not detect registry or checklist badges, and
exited 1 because the README had no FAIR badge. These findings refine the hosted
observation; they do not validate the complete ARDC/FAIR4RS assessment.

The [estate policy](https://github.com/edithatogo/repository-standards/blob/main/docs/fair-research-software-standard.md)
distinguishes requested, provisional, validated and accepted evidence. Hosted
observations and an independently reviewed assessment are still required before
validation; owner acceptance cannot be inferred from a score. Existing security,
rights, scientific and release gates remain authoritative.

## Public checker and its limits

[The advisory workflow](../.github/workflows/fair-software.yml) reuses
`fair-software/howfairis-github-action` at
`4c11146488125aa6e1531184eed51d781bcd5871` (v0.2.1). It examines the public
repository URL after relevant main-branch changes, weekly, or on manual dispatch.
It has read-only permissions, no repository checkout, no additional credentials
and no cache access. It is not a required merge check.

The [pinned Dockerfile](https://github.com/fair-software/howfairis-github-action/blob/4c11146488125aa6e1531184eed51d781bcd5871/Dockerfile)
uses a mutable `python:3.9-alpine` tag, Alpine package resolution, upgraded
`pip`/`wheel`, and an unpinned `howfairis` installation. The action recipe is
pinned; its resulting runtime is not reproducibly locked. Build or network
failure remains an unsuccessful observation. Do not reuse this runtime for
benchmark execution or release qualification.

The action has no structured component outputs and does not accept a source
commit input. Its console describes the public default branch it reads, which
can move independently of the workflow commit. The
[upstream CLI](https://github.com/fair-software/howfairis/blob/f30207b84deef32935a5d0dabf1386a589c808d4/howfairis/cli/print_call_to_action.py)
uses its normal exit status to compare a README badge with the measured result:
an absent or outdated badge can produce exit code 1; exit code 0 does not imply
that every recommendation is met. A badge is not added to make this command green.

The scan does not use `continue-on-error`. A separate receipt job runs after
success or failure, including setup failure when GitHub can schedule it. The
`fair-software-observation` artifact and job summary record actual execution
status separately from assessment. Component fields remain `unknown` until a
reviewer reconciles the console evidence. A successful receipt upload means that
an observation was retained, not that PelicanBench passed FAIR assessment.

| howfairis component | Hosted result at this review | Local evidence to inspect |
| --- | --- | --- |
| Public version-controlled source | Met in the received console observation | Public repository and source history. The action does not expose the exact remote commit it inspected. |
| Recognised licence | Met | Complete [Apache-2.0 licence](../LICENSE), [NOTICE](../NOTICE) and separate third-party rights. |
| Software registry | Not detected | The checker mainly searches README badge patterns. No independently verified software-registry listing is claimed. |
| Citation | Met; CFF and CodeMeta detected | The checker tests URL existence. [CITATION.cff](../CITATION.cff) and [CodeMeta](../codemeta.json) have separate schema/semantic review; no paper or persistent identifier is invented. |
| Quality checklist | Not detected | The checker recognises a legacy Core Infrastructure Best Practices badge. [Contribution requirements](../CONTRIBUTING.md) and the [quality contract](quality-engineering.md) are separate evidence. |

These component observations come from
[run 49570382173](https://github.com/edithatogo/pelican-bench/actions/runs/49570382173)
using howfairis 0.14.2. The scanner build and measurement completed; the absent
FAIR README badge caused its exit status 1. The receipt job succeeded and retained
that failed scan status. The original structured component fields remain unknown
because the action exposes no such outputs; the independent reconciliation
records the console findings separately. Its recent-README caching warning does
not demonstrate that stale content was actually served.

## ARDC checklist: evidence-backed desk assessment

This is a separate, agent-prepared assessment of the 15 questions in the
[ARDC/Netherlands eScience Center checklist](https://ardc.edu.au/resource/fair-software-checklist/),
version 0.2. Question and answer IDs refer to the
[official questionnaire at commit c5b7c692](https://github.com/ardc-fair-checklist/ardc-fair-checklist.github.io/blob/c5b7c692279c3371c9a7bebc20c1f668517be422/pages/v0.2/questions.json).
The [checklist definitions](https://github.com/ardc-fair-checklist/ardc-fair-checklist.github.io/blob/c5b7c692279c3371c9a7bebc20c1f668517be422/pages/v0.2/ChecklistPreamble.vue)
scope metadata to files bundled with the software, excluding extra provider API
metadata. Answers concern this candidate working tree against base
`d7f128830a7f5c89248ce22fcb6e300b773ed187`; they require reconciliation with the
published revision. They are not a human attestation or an external certification.

| Question | Selected answer ID | Assessment and repository evidence |
| --- | --- | --- |
| `f:q0` Search discoverability | `f:q0:a2` | Public GitHub presentation with bundled metadata. A dedicated indexed software catalogue and verified search metadata have not been established. See [README](../README.md) and [CodeMeta](../codemeta.json). |
| `f:q1` Unique identifiers | `f:q1:a1` | The repository URI and commit-qualified source URI distinguish this software. Long-term preservation is a separate gap. See [CITATION.cff](../CITATION.cff). |
| `a:q0` Obtain the source | `a:q0:a3` | The public source can be retrieved using its GitHub HTTPS identifier; [installation instructions](getting-started.md) identify the repository. |
| `a:q1` Future resolution and preservation | `a:q1:a0` | No verified archival deposit or persistent release identifier is attached. Git hashes support fixity but do not guarantee future hosting. See [release policy](release-policy.md). |
| `a:q2` Retrieval protocol | `a:q2:a1` | Source retrieval uses HTTPS and Git, as documented in the [getting-started guide](getting-started.md). |
| `a:q3` Access control | `a:q3:a1` | Public source is openly retrievable; [restricted and sealed evidence](rights-and-ethics.md) retains its own access controls. |
| `a:q4` Metadata links to software | `a:q4:a2` | CFF `repository-code` and CodeMeta `@id`/`codeRepository` identify the repository. No preserved release DOI is claimed. |
| `i:q0` Exchange formats | `i:q0:a3` | JSON/JSON-LD, CSV and SVG are used in [schemas](../benchmark/schemas/), [rating exchange](../src/pelicanbench/human_study.py) and [run provenance](../src/pelicanbench/provenance.py). Domain-wide interoperability is broader than format selection. |
| `i:q1` Version and compatibility policy | `i:q1:a1` | Distinct alpha tags and a [compatibility policy](release-policy.md) exist. Package/CFF version 0.4 and the observed v0.6 tag require reconciliation before claiming consistently communicated release compatibility. |
| `i:q2` Dependency description | `i:q2:a2` | [uv.lock](../uv.lock), [Cargo.lock](../Cargo.lock) and the [scene lockfile](../web/scene-renderer/package-lock.json) contain resolved versions and source locations. Complete native/application runtime reconstruction is not established by those files alone. |
| `i:q3` Related software | `i:q3:a2` | The [source registry](../data/sources/source-registry.json) qualifies a software URI with type, intended use and rights; the [ecosystem registry](../benchmark/integrations/ecosystem-registry.json) records additional roles and boundaries. |
| `i:q4` Related data | `i:q4:a2` | The [source registry](../data/sources/source-registry.json) qualifies archive/artifact URLs with source class, provenance and permitted use; the [rights ledger](../data/sources/rights-ledger.json) narrows what may be reused. |
| `r:q0` Executability | `r:q0:a1` | Installation, frozen dependencies and [fixture commands](getting-started.md) support execution. [Clean-clone evidence](reproducible-environments.md) has a stated scope and does not establish independent scientific reproduction. |
| `r:q1` Modification and reuse | `r:q1:a2` | Source, [documentation](../README.md) and [contribution instructions](../CONTRIBUTING.md) are available. Publication through a package registry has not been verified. |
| `r:q2` Usage rights | `r:q2:a3` | Complete [Apache-2.0 text](../LICENSE), attribution in [NOTICE](../NOTICE), and machine-readable licence declarations apply to project code. Third-party material remains governed by its own notices and exact rights ledger. |

No aggregate score or checklist badge is published from these provisional
answers. The selected IDs make the assessment reproducible against the cited
questionnaire without conflating it with the five-part automated checker.

## FAIR4RS mapping

The [FAIR4RS 1.0 recommendation](https://doi.org/10.15497/RDA00068) and its
[primary explanatory paper](https://www.nature.com/articles/s41597-022-01710-x)
cover software identification, retrieval, interoperability and reuse. This
mapping identifies supporting evidence and the unresolved scope of each group.

| Principle group | Supporting evidence | Remaining requirement |
| --- | --- | --- |
| F1, F1.1, F1.2: software, component and version identity | Git revisions, alpha tags, package identifiers, versioned task/schema contracts. | Verify persistent archival identifiers; state component granularity; reconcile the package/CFF/tag mismatch. |
| F2, F3, F4: descriptive and discoverable metadata | README, CFF, CodeMeta, benchmark/data/scorer cards. | Verify published metadata, actual indexing and registry recognition; file presence alone is insufficient. |
| A1, A1.1, A1.2: retrievable source and permitted access | Public HTTPS source; documented access boundaries for sealed/human material. | Preserve those boundaries in each deposit and verify real retrieval of the identified version. |
| A2: metadata survival | Source/history packaging and [retention procedures](operational-procedures.md). | Obtain independent archival preservation and metadata availability beyond the live repository. |
| I1, I2: standards-based exchange and related objects | JSON Schema, JSON-LD/PROV, CSV exchange, SVG/GLB artifacts and qualified source records. | Validate each emitted object and its rights metadata; separately qualify live application exchange. |
| R1, R1.1, R1.2: accurate description, licence and provenance | Complete licence, attribution, rights decisions, Git history, run manifests and source identities. | Reconcile metadata against an actual release and retain real execution/publication receipts. |
| R2: dependencies and other software | Locked dependencies, submodule pin, ecosystem roles and source references. | Capture complete native tools and immutable runtime images; the advisory checker itself remains partly mutable. |
| R3: domain conventions | Benchmark/data/scorer cards, defined evidence levels and [release blockers](../conductor/release-blockers.json). | Prospective comparisons, human calibration, independent reproduction and sustained operational evidence remain separate. |

## Evidence needed for the next assessment

1. Use the [received commit and hosted observation](repository-reception-2026-12-15.md)
   as the current engineering record. Preserve the scan's failed exit status,
   unmet detection results and source-binding limits in later reassessments.
2. Independently review the ARDC answers, actual licence scope, author identity
   and release reproducibility. Do not promote a result from badge consistency.
3. Reconcile the existing `v0.6.0-alpha.1` tag with package/CFF metadata still
   identifying 0.4 alpha. A new version must preserve frozen protocol evidence
   and use the documented compatibility/migration process; do not retag or
   overwrite a historical release.
4. Verify any selected archive or software registry and the actual versioned
   deposit before adding its identifier. Packaging scripts and proposed targets
   do not establish that a deposit exists.
5. Keep external reproduction, release attestations, scientific promotion and
   the central FAIR registry decision distinct. These observations can support
   later validation and owner acceptance; they do not perform either transition.
