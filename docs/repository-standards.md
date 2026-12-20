# Repository standards and assurance

PelicanBench applies the estate's standards to a public research alpha with a
Python CLI, native rendering and research data. This review uses
[`repository-standards` at `157e0692`](https://github.com/edithatogo/repository-standards/tree/157e069251cab0eeb1aa1a894bcc8e5d40ecfe9e),
inspected on 15 December 2026. The existing maintenance adapter retains its
separately reviewed source lock. Adopting this profile does not advance the
benchmark's scientific evidence level or authorize a release.

The central [archetype profile](https://github.com/edithatogo/repository-standards/blob/157e069251cab0eeb1aa1a894bcc8e5d40ecfe9e/profiles/archetype-profiles.json),
[product metadata standard](https://github.com/edithatogo/repository-standards/blob/157e069251cab0eeb1aa1a894bcc8e5d40ecfe9e/docs/repository-product-metadata-standard.md),
[community contract](https://github.com/edithatogo/repository-standards/blob/157e069251cab0eeb1aa1a894bcc8e5d40ecfe9e/docs/community-bootstrap-standard.md)
and [FAIR profile](https://github.com/edithatogo/repository-standards/blob/157e069251cab0eeb1aa1a894bcc8e5d40ecfe9e/docs/fair-research-software-standard.md)
are the policy sources. This page records applicability, implementation and
remaining evidence separately.

The [current receiving observation](repository-reception-2026-12-16.md) records
PR #256's qualified source and protected reception. The
[15 December observation](repository-reception-2026-12-15.md) retains PR #249's
checks, published Scorecard and reconciled FAIR findings. Earlier receipts keep
their original source and observation scope.

The 16 December follow-through implements D063: verified bootstrap downloads,
the remaining adapter image, replayable synthetic fuzz failures and selected
provider-redaction mutation survivors. The central F05 contract was rechecked at
[`a3c1b1e4`](https://github.com/edithatogo/repository-standards/blob/a3c1b1e4dda6a6072a157729b3207c861e4be52a/docs/release-supply-chain-standard.md).
This does not update the separately pinned maintenance adapter or authorize any
release. Final-source execution and protected receiving are recorded separately
from implementation presence.

Dependency review of that first candidate exposed two existing uv 0.11.8
advisories. [D062's remediation](bootstrap-security-remediation-2026-12-16.md)
upgrades unfrozen installation paths and resolver images to verified uv 0.13.15
without changing project locks. The two frozen study workflows remain active
with the affected installer; their proposed administrative hold has not been
approved or applied. They remain an explicit security issue pending a governed
correction. Historical receipts retain their actual versions.

PR #257 was received at `b30a18dc` during this work. Its Git-derived version
authority, opt-in CLI logging and T09 computation changes remain intact. The
combined source preserves the received project locks. Its
[current qualification and receiving record](repository-reception-2026-12-16.md)
covers exports, versions, containers and fuzz replay. Earlier receipts remain
attached to their original source. D063 retains this PR's original
bootstrap/fuzz/mutation decision under a unique receiving identifier.

## Community accessibility follow-on — 16 December 2026

The community gate now selects the minimum received accessibility revision,
[`fa66ebd5`](https://github.com/edithatogo/repository-standards/tree/fa66ebd53c18d3272e21f7f3481c1dafac09d3d3),
from [central PR #517](https://github.com/edithatogo/repository-standards/pull/517).
The separate maintenance source remains unchanged. The action entrypoint,
transport helper and hash-locked parser dependencies retain their reviewed bytes;
the auditor, profiles, schemas and tests add the accessibility requirement.

The local [accessibility page](../ACCESSIBILITY.md) describes repository surfaces,
reporting, ownership, verification and assessment limits. It takes precedence
over the observed public account default. The narrow gate checks seven community
controls plus a separate local licence check. Its success does not establish
product accessibility, assistive-technology compatibility or WCAG conformance.
The existing participant-research protocol and scientific acceptance gates remain.
The earlier 17-control bootstrap observation below retains its historical scope;
it is not relabelled as an execution of the newer full 18-control profile.

The FAIR action's version annotation now uses the actual upstream tag `0.2.1`.
That tag resolves to the unchanged executable pin `4c11146488125aa6e1531184eed51d781bcd5871`;
the nonexistent `v0.2.1` spelling is removed. The dashboard's prior lookup warning
remains a dated observation until an actual updater refresh confirms its status.
This correction neither upgrades howfairis nor changes the provisional FAIR result.

[PR #263](https://github.com/edithatogo/pelican-bench/pull/263) received at
`94c948fbd886afc16483ec0dd7f6cb1e7281ea30`. Its selected central suite passed
80 tests, the complete local harness passed, and the actual receiving community
artifact passed all eight controls. The [receiving FAIR observation](https://github.com/edithatogo/pelican-bench/actions/runs/49790126743)
detected repository, licence and citation recommendations, retained registry and
checklist non-detections, and warned that recent README changes might not yet be
reflected. That observation preserves the provisional assessment and cache caveat.

## Adopted controls

| Area | Implementation and evidence | Scope of the claim |
| --- | --- | --- |
| Homepage and discovery | [README](../README.md), [getting started](getting-started.md), accurate GitHub description and topics. | The native fixture is runnable without model credentials. The README identifies research-alpha limitations and retains detailed programme material in linked documentation. |
| Community standards | [Conduct](../CODE_OF_CONDUCT.md), [contributing](../CONTRIBUTING.md), [support](../SUPPORT.md), private [security reporting](../SECURITY.md), issue forms, PR guidance and Discussion forms. | Issue and PR creation currently require collaborator access. The public Q&A route is documented; no invitation or response SLA is promised. |
| Complete bootstrap profile | [Applicability declaration](../.github/community-bootstrap.json) and the [17-control inspection](evidence/community-bootstrap-2026-12-15.json), with [source and settings context](evidence/community-bootstrap-2026-12-15-context.json). | Fifteen controls pass; the optional, unqualified devcontainer and non-template repository controls are not applicable. File inspection does not prove hosted behavior. |
| Licence and attribution | Complete [Apache-2.0 text](../LICENSE), [NOTICE](../NOTICE), updated [data card](data-card.md) and the existing [rights ledger](../data/sources/rights-ledger.json). | Restores the already selected project licence. Third-party sources and generated outputs retain their own rights; this grants no new corpus permissions. |
| Citation and software metadata | [CITATION.cff](../CITATION.cff), [CodeMeta 3](../codemeta.json), verified author ORCID and exact-commit citation instructions. | No DOI, methods publication, registry listing or release date is invented. The existing package/tag mismatch is an open release requirement. |
| Native community gate | [Repository health workflow](../.github/workflows/repository-health.yml) uses the central composite action at the reviewed full commit. | Seven community controls plus the local licence check are narrower than the complete bootstrap assessment; accessibility guidance is not product conformance. |
| ALint | [Configuration](../.alint.yml), checksum-verified ALint 0.24.0, bundled OSS and Actions profiles, `--untrusted --no-spawn`. | Scans first-party files without executing repository-defined commands. The pinned upstream Conductor submodule is excluded explicitly. Reports must contain all expected checks and no analysis failures. |
| RepoHealth | Checksum-verified RepoHealth 0.5.3 in the same workflow, complete Git history and a retained JSON report. | The score is advisory. All 36 checks must be present; a skipped dependency check remains unknown. Heuristics do not prove branch protection, test coverage or scientific validity. |
| OpenSSF Scorecard | [Isolated workflow](../.github/workflows/scorecard.yml), immutable action references, read-only source access, narrowly scoped signing/SARIF permissions and disabled cache access. | The [received run](repository-reception-2026-12-15.md#openssf-scorecard) published 6.6/10 for the exact merged commit. Its individual findings and unknowns remain visible; this is not Best Practices certification. |
| Dependency review | [PR workflow](../.github/workflows/dependency-review.yml) rejects introduced vulnerabilities, preserves failure status and does not need a PR-comment token. | Existing lockfile audits and dependency alerts continue. Licence reporting is not an assertion that all transitive licence combinations have been approved. |
| Security Insights | [Security Insights 2.2 declaration](../security-insights.yml) and [official-schema validation receipt](evidence/security-insights-2026-12-15.json), including a rejected wrong-type negative control. | A structured self-report of observed settings, support and remaining work; schema validity is not a security certification. |
| Workflow authority | Read-only defaults, nonpersistent checkout credentials and permissions limited to the jobs that need them. | Build validation and privileged publication are reviewed as different responsibilities. Existing branch protections remain the merge authority. |
| FAIR research software | [FAIR4RS mapping, ARDC assessment and evidence](fair-software.md), advisory public checker, and contextual rights in emitted RO-Crate metadata. | The assessment is provisional. Scanner execution, checklist results, independent review and owner acceptance remain distinct. |
| Reproduction accuracy | Generated `reproduce.sh` reads the final ID from the manifest it verifies. | Regression checks verify the reported ID and artifact fixity. The repair changes no normative scorer or frozen protocol input. |
| Property-based testing | [Generated safety/state properties](../tests/property/test_generated_safety_properties.py) and [extended assurance](../.github/workflows/assurance-depth.yml) select the 1,000-example CI profile, with recorded seed, actual statistics and source hashes. | Ten Hypothesis properties complement three deterministic property/invariant tests. Finite spaces can exhaust early; passing generated cases are not a count of unique serialized inputs. |
| Fuzzing | Existing seeded and Python line-guided campaigns, plus three-seed extended campaigns and the [synthetic corpus with bounded reduction and replay](fuzz-corpus.md). External process deadlines and failure receipts remain active. | Line guidance covers thirteen mutation families. The separate checksum-bound corpus retains exact failing inputs and reports exhausted reduction budgets. Native edge instrumentation, evolving corpora and sustained independent campaigns remain open. |
| Mutation analysis | Nine mandatory smoke sentinels, the complete mutmut campaign, the separate intact-decorator campaign, [provider-redaction survivor rechecks](provider-redaction-mutation.md) and [bounded native outcome witnesses](native-mutation-replay.md). | The historical ef77 native campaign killed 3,677 of 5,122 tested mutants and retains 1,445 survivors. The separate 54-hypothesis method campaign records 51 kills and three bounded equivalent outcomes. The new native diagnostic preserves raw outcomes and separates cleanup failures from witnessed test failures; targeted rechecks do not replace a full native denominator. |
| CPU and memory profiling | [Bounded fixture profiler](profiling.md), uninstrumented timing samples, cProfile, separate tracemalloc and Linux peak RSS, source/output binding and a scheduled workflow. | Measured resource diagnostics and execution guards are implemented. A stable versioned performance-regression budget needs further workload and noise qualification. |

## Existing capabilities retained

The repository already has a substantial native assurance system. Keep its
one-command [harness](../scripts/harness.sh), installed-wheel tests, coverage
threshold, type checks, rights checks, seeded adversarial tests, mutation
campaigns and cross-platform clean-clone evidence. The locked Python, Rust and
scene dependencies, pinned Conductor submodule and content-addressed research
receipts serve distinct purposes; a generic template must not replace them.

The [maintenance runbook](repository-maintenance.md) records deterministic PR
and CI assessment, bounded agent handoffs, independent agent review and protected
integration. A queued task is not evidence that an unattended model executed it.
No extra human approving review is introduced.

The [active default-branch ruleset](https://github.com/edithatogo/pelican-bench/rules/29489015)
requires an up-to-date PR, resolution of review conversations and eight named
checks: `python (3.14)`, `python-quality`, `installed-wheel`,
`privacy-and-secrets`, `renderer-bridge`, `rust`, `audit` and `ontology-shacl`.
It blocks branch deletion and force pushes, has no bypass actors and requires
zero human approving reviews. A new advisory score is not substituted for those
checks.

The GitHub community API already reported 100% before these changes, while
identifying the licence as `NOASSERTION` and inheriting the account's generic
conduct policy. That percentage does not measure onboarding quality, complete
licence text, the broader bootstrap profile or FAIR compliance. The local
guidance and independent inspections address those substantive requirements.

Browser inspection on 15 December 2026 confirmed private vulnerability reporting,
dependency graph/submission, vulnerability alerts, CodeQL default setup, secret
scanning and push protection enabled. These are observations of settings at that
time. The security dashboard still needs finding-level triage; enabled scanners
do not establish the absence of vulnerabilities.

The observed [CodeQL alert #1](https://github.com/edithatogo/pelican-bench/security/code-scanning/1)
was independently traced to hashes of environment-variable names and other
configuration content, rather than credentials. The focused credential-retention
suite and an isolated token-rotation check passed. The specific alert was
dismissed as a false positive with its rationale; the query and content-addressing
implementation remain active. See the [triage receipt](evidence/codeql-alert-1-2026-12-15.json).

The [16 December comparison](evidence/repository-reception-2026-12-16/upstream-freshness.md)
binds the estate standard at 4ffa433445e516337dde35f7041d6352905baa36.
Its core contracts and F05 obligations are unchanged; the new skill-update
standard explicitly records PelicanBench PR #255 as a receiving pilot.
Conductor-cycle and issue-lifecycle components remain uncommissioned
consumer options requiring their own runtime and receiving qualification.
The maintenance and adapted-Conductor pins remain unchanged.

## Further standards that apply

| Priority and owner | Required follow-through | Acceptance evidence |
| --- | --- | --- |
| T20: release authority | Separate build/validation from the privileged publication job; bind their handoff to source and artifact digests. Validate package, runtime, CFF, CodeMeta and tag identity. | Negative tests reject version disagreement, substituted artifacts and invalid handoffs. A future authorized tag must pass actual hosted publication and read-back checks. |
| T20: one version authority | [Tag-derived Python metadata](python-versioning.md), installed runtime identity and generated release citation metadata. Preserve historical tags and frozen evidence. | Actual build/install qualification must cover wheel, sdist, development commits, shallow clones and locked installs. Historical `v0.6.0-alpha.1` objects retain their original 0.4 metadata discrepancy; the migration does not certify that old release. |
| T12/T20: release supply chain | Adopt the central [F05 evidence contract](https://github.com/edithatogo/repository-standards/blob/157e069251cab0eeb1aa1a894bcc8e5d40ecfe9e/docs/release-supply-chain-standard.md): resolved release SBOM, fresh vulnerability database/report, verified provenance, reproducibility comparison and rollback instructions. | Exact published artifact digests, independently verified hosted attestations, database age no more than 120 hours, and two build results or specific documented nondeterminism. Offline assembly remains held and cannot assert a SLSA level. |
| T12/T20: bootstrap and image integrity | Enforce the reviewed [uv 0.13.15 wheel hashes](../tooling/uv-bootstrap-requirements.txt) in 22 installer commands across 16 workflows, locked local setup and both resolver image stages. Two active frozen study workflows still execute vulnerable uv 0.11.8; see the [remediation and pending hold](bootstrap-security-remediation-2026-12-16.md). | Require actual hash-tamper rejection, Linux/macOS bootstrap execution, fresh advisory checks and restricted-container smoke execution. The frozen-file contract proves identity only. Their operational containment is pending explicit approval, and upgrade requires governed protocol renewal. Distinguish adapter qualification from a renderer, server or published image. |
| T18/T20: optional runtime maintenance | Retain the qualified MeteorJSON replacement and fail-closed guards; keep generic dependency-resolving installs and the original unguarded reference app outside the supported claim. | Fresh closure audits, import and regression checks, and a reviewed renewal before the guard's 31 May 2027 deadline. Historical vulnerable manifests remain evidence, not supported install inputs. |
| T20: dependency ownership | Reconcile Renovate's intended sole-updater policy with the observed enabled Dependabot security-update writer. Keep alerts and protection active while verifying replacement behavior. | Historical root-Python vulnerability intake is now demonstrated by eight advisory-specific Renovate PRs; current leaf/npm and coupled uv bootstrap refresh coverage remains unqualified. The [current receiving note](repository-reception-2026-12-16.md#dependency-writer-evidence) retains the live settings and actual intake evidence. Require one commissioned PR writer for each dependency scope and no duplicate security-update PRs. A missing `dependabot.yml` does not prove hosted security updates are disabled. |
| T19/T20: FAIR adoption | The explicit central opt-in was received in [PR #500](https://github.com/edithatogo/repository-standards/pull/500), with status `requested`. Inspect actual checker results and reconcile the ARDC answers with the received consumer revision. | Source-bound local evidence, hosted observation, independent review and a separate owner acceptance decision. Registry enrollment alone does not advance assessment status. |
| T19/T20: preservation | Verify a persistent archive and software-registry entry for an actual version and its permitted deposit contents. | A resolvable identifier, actual deposited bytes, retrieval verification and preserved metadata. Do not add a placeholder DOI or publish restricted evidence. |
| T20: operational evidence | Measure schedule freshness, queue and dependency latency, repair time and retention over operation. | Recorded observations; the central freshness target is at most eight days. A newly green workflow does not establish sustained reliability. |
| T10/T20: CLI observability | [Opt-in CLI lifecycle events](cli-event-logging.md), private bounded retention, summary and retention commands. The new application boundary reuses the frozen command registry and preserves the original CLI source. | UTC timestamps, event/component/run identifiers, strict field validation and exclusion tests qualify the local implementation. Sustained retention, maintenance freshness and operational observations remain outstanding. |
| T17/T20: deeper assurance | Retain all mutation targets and survivors, extend consequential redaction assertions, and qualify exact synthetic fuzz replay and bounded minimization. The separate decorated-method campaign is already received. | Witnessed new fault detection, equivalent-outcome rationale, changed-source replay rejection and current-source full campaigns. Native edge fuzzing and sustained independent assurance remain distinct acceptance requirements. |
| T20: performance regression budgets | Extend the fixed-fixture profile to representative workloads and qualify a versioned runtime/machine comparison with a noise tolerance. | Repeated paired measurements and meaningful regression limits; a single shared-runner timing observation is not a stable budget. |

Security Insights is applicable to this public executable research software
because it processes untrusted artifacts. Its declaration must describe the
observed support and security process, including open evidence, rather than
advertise certification. OpenSSF Best Practices enrollment is a later maturity
decision under the central pilot policy; no passing badge is implied here.

The devcontainer remains optional until qualified against the native rendering
contract. Additional Allstar, Minder, dependency bots or merge writers are not
installed: the estate's existing control owners must remain explicit. Criticality
scores are prioritization aids and cannot replace the benchmark's evidence gates.

## Reassessment

The initial reviewed homepage candidate completed `bash scripts/harness.sh` with Python
3.14.11 and the CI-pinned uv 0.11.8: 2,133 tests and 58 subtests passed, eight
optional/delegated tests were skipped, and combined coverage was 92.41%.
[The receipt](evidence/harness-reviewed-2026-12-15.json) identifies the source
files and [complete log](evidence/harness-reviewed-2026-12-15.log), including
unavailable native tool lanes. The first failed integration attempt is retained
alongside the correction; it is not counted as a pass. The frozen protocol
verification checked all 61 files without a missing or mismatched input.

The advanced-assurance follow-up retains its separate
[positive execution record](evidence/assurance-depth-2026-12-15/positive-execution.json)
and [independent failure controls](evidence/assurance-depth-2026-12-15/independent-review.json).
Thirteen property tests passed, including ten generated properties with 9,064
reported passing cases. All six fuzz campaigns passed, covering 1,140 mutation
cases; the three guided runs recorded positive Python line coverage. The
[subsequent profiling qualification](evidence/assurance-depth-2026-12-15/profiling-runtime-review.json)
passes five guard cases on both standard and free-threaded Python, with all 14
fixture files matching across eight passes and both runtimes. Eight
representative behavioral mutants were detected; six
workflow shell controls and both real CLI failure callbacks passed. These
targeted results do not replace the integrated harness, receiving checks or
the retained full mutation campaign.

The first hosted free-threaded run exposed an allocator reservation that exceeded
the test's requested memory ceiling before the guard was applied. The profiler
now refuses such a ceiling, checks actual virtual mappings and tests native
mapping failures separately from allocations within an existing arena. The
[new integrated harness](evidence/assurance-depth-2026-12-15/runtime-fix/full-harness.json)
passed 2,146 tests and 58 subtests with eight explicit skips and 92.42% combined
coverage. The original failed hosted observation and prior local results remain
available; the repaired candidate still requires its own receiving checks.

The privacy caller now pins the protected central reception at
`44d047c547f64f36072c2dfef24f0e28db2ce93d`. The
[reception record](evidence/privacy-policy-reception-2026-12-15.json) verifies
that scanner implementation and rules remain unchanged while the exact original
nonsecret digest occurrence is admitted. The current receipt uses explicit
`sha256:` content identifiers; staged findings and unreviewed history remain
blocking. The consumer's own receiving privacy check is still required.

The 15 December [native health reports](evidence/repository-health-2026-12-15/execution-summary.json)
retain 18 passing ALint rules and the advisory RepoHealth result of 89/100 with
`DEP-05` skipped. [Release-boundary review](evidence/release-boundary-review-2026-12-15.json),
[Renovate authority review](evidence/renovate-validator-review-2026-12-15.json)
and the [workflow lifecycle inspection](evidence/workflow-lifecycle-2026-12-15.json)
record the associated trust and concurrency checks. These are local observations;
the receiving revision needs its own hosted evidence.

Run the native harness after implementation changes and inspect the actual
`Repository health`, dependency-review, Scorecard and FAIR runs on the received
revision. Keep their source revisions, tool versions, reports, failures and
skips. Recheck local source hashes after edits; retain a new observation when a
hosted setting or result changes. No health score, README badge or policy file
can promote a research release or close a rights decision.
