# Decision log

## 15 December 2026 — Adopt shared repository maintenance

The owner requested the repository-standards self-maintenance setup, including
deterministic and agentic PR management. Reuse the reviewed central PR planner,
public CI intake and reusable conflict observer at
`6b9674be130517fcad26ee6225bb2f9c1c6fe5af`. Keep the paired source references in
one lock and reject drift. The local adapter only bounds observations, verifies
their identities and prepares sanitized work items.

The automated review identified starvation when the intake repeatedly exhausted
its request budget on the same older PRs. Preserve an advisory numeric PR position
in the observer's own artifact and rebind it to fresh inventory for the next run.
Fix the highest PR number for each cycle so newly arriving PRs cannot postpone
the next cycle indefinitely.
This scheduling hint carries no earlier CI evidence or publication authority.
Keep collection bounded and prioritize the selected PR in the handoff queue.

Adopt the shared Renovate provider preset while limiting native automatic merges
to patch/pin updates for an explicit quality-tool allowlist in root optional
dependencies. Runtime, renderer, action, submodule, major and lockfile-only updates
remain reviewed. Existing strict required checks and zero required human
approvals remain. Enable conversation resolution in the existing native ruleset;
held dependency PRs must also have native auto-merge disabled and be converted to
draft, because a label alone does not block native merging.

Use the installed Conductor protocols and a repository-maintenance skill for
authorized agent implementation and independent review. The shared unattended
local model lane is still shadow-only and has no admitted worker. The scheduled
queue therefore records `not_executed`; it does not claim model inference or
grant new write authority. This integration changes maintenance orchestration,
not normative benchmark contracts or scientific evidence levels.

The PR-target observer's repeated startup failures were traced to GitHub's public
event policy before any job executed. Supported main-push, completed-CI, schedule
and dispatch events provide the wakeups without changing that policy. Both
observer event lists exclude each other. Evidence and operating instructions:
`docs/repository-maintenance.md` and the owning T20 plan.

## 15 December 2026 — Implement the approved repository review

The owner authorized the review recommendations and remaining engineering work.
Use the existing Conductor tracks and existing adapter/runner rather than adding a
parallel coordinator. Protocol amendment PB-AMD-005 records the statistical,
semantic-evidence, quarantine and provenance corrections in current revision r5;
the r4 lock and historical fixture outputs remain preserved.

The independent Ponytail review reproduced provider-error credential retention.
The adapter now redacts its explicitly configured credential before retention, with
mocked error and successful-response tests. No real provider call was needed.

CI consumes the committed lock. Remove unused scientific/data-loader dependencies,
retain an empty compatibility analysis extra, and separate the lightweight Hub
client from the optional Gradio explorer. The core/dev/Hub closure passed a strict
hashed audit. Four unresolved orjson advisories keep Space publication blocked in
both the workflow and direct apply script. No vulnerability waiver is introduced.

Restore the historical T14 renderer-lock bytes that match the frozen decision
packet, preserving the intervening main version in an archive. Qualify the current
toolchain against measured public-fixture references in a separate E2 receipt.
This does not change the frozen study, custody or human-evidence authority.

Receive PR #197's publication successor in this integration. Its candidate pin is
superseded by repository-standards main
`18cb345a12664b9564e7c86f9b6e08ab31f8c234`, after PR #437 and subsequent policy/tool
updates. Preserve the former donor's provenance and all manuscript/publication
decisions. The two conflicting lint edits use the implementation's behaviour-preserving
forms instead of version-specific Ruff suppression names.

Keep `dependencyDashboard: true` while the pinned shared validator installs
Renovate 44.166.0. The object migration in PR #194 fails that validator; the
provider's current main has the same version. The repository contract accepts
both enabled shapes so a later qualified migration is possible, but this change
does not advance the reusable workflow or add another dependency writer.

Activate repository ruleset `29489015` for the default branch, with no bypass
actors: require a pull request, zero mandatory approvals, an up-to-date branch,
and the GitHub Actions checks `python (3.14)`, `python-quality`, `installed-wheel`,
`privacy-and-secrets`, `renderer-bridge`, `rust`, `audit` and `ontology-shacl`.
Block deletion and force
pushes. Manual-only and path-filtered jobs are not universal merge requirements.
The observed ruleset is retained with the review evidence.

See `docs/review-remediation-2026-12-15.md` for acceptance evidence and remaining work.

## Code-only GitHub delivery, 2026-08-31

The user authorized a pull request, exact-head Actions verification and merge.
A fresh branch from public main isolates reusable engineering from private study
preparation. Only an inactive, non-study toy preview and closed synthetic imports
accompany the code fixes. No private branch history, fresh candidate assets or
allocation maps are pushed. HF hosting, collection, unblinding, normative promotion,
attestation and release remain separate gates. Evidence:
`docs/code-only-delivery-20260831.md`. No test budget or coverage threshold is relaxed.

## D001 — Pelican-on-a-bike is the heritage anchor, not the primary leaderboard

**Options:** exact prompt only; weighted anchor; dynamic suite with anchor reported separately.
**Decision:** dynamic suite, with the exact prompt retained as a prominent longitudinal tracer.
**Rationale:** the public prompt is culturally useful but highly exposed and increasingly optimisable.

## D002 — Report a score vector before a composite

**Options:** one scalar; several independent dimensions; conjunctive gates plus vector and secondary composite.
**Decision:** critical gates and a multidimensional scorecard, with any aggregate versioned and secondary.
**Rationale:** aesthetics must not compensate for absence of the animal, vehicle or interaction.

## D003 — Separate generation strata

Direct raster generation, SVG/code generation, reference-grounded editing and tool-using agents receive separate tracks. Cross-track summaries may compare cost or success thresholds, not claim a single capability ordering.

## D004 — Python reference, Rust hardening, Mojo experiment

Python provides the executable V1 reference and research integration. Rust is the target hardened parser/geometry/WASM core. Mojo receives conformance-tested experimental kernels but cannot become the only normative implementation while the language and toolchain remain unstable.

## D005 — Benchmark-owned PelicanCanvas with application adapters

**Options:** Krita-only; Penpot/Figma-only; benchmark-owned intermediate canvas plus adapters.
**Decision:** PelicanCanvas is the canonical deterministic environment. Penpot is the preferred open real-application target, Figma an optional commercial comparison, Inkscape a renderer/editor target and `krita-cli` a legacy continuity adapter.
**Rationale:** the benchmark must not be coupled to one unsupported plugin or proprietary application.

## D006 — Three related ontology layers

Maintain separate animal and mobile-object ontologies, plus an interface ontology for relations such as rides-on, drives, pilots and passenger-in. Integrated scene ontologies compose these layers. This prevents bicycle-specific assumptions from being imposed on a tuk-tuk or kayak.

## D007 — Rights-aware longitudinal archive

Public visibility does not imply redistribution permission. Until rights are resolved, store URLs, hashes, metadata, independently written annotations and permitted derivatives. Simon Willison’s commentary is a historically valuable annotation, not infallible ground truth.

## D008 — Entire provenance is distinct from run provenance

Entire records agent-development context on its checkpoint branch. Evaluation runs independently record exact tasks, prompts, model revisions, environment digests, artifacts, costs and hashes so scientific reproducibility does not depend on one development tool.

## D009 — V1 is an MVP

V1 releases typed tasks, ontologies, deterministic SVG scoring, fixture runs and a minimal agentic environment. Human calibration, rights-cleared full history, all-model automation and production application adapters are versioned follow-ons, not prerequisites for a useful first release.

## D010 — Self-learning is proposal-driven

Agents can infer and test heuristics but cannot silently mutate normative tasks, rubrics or scorers. Promotion requires human review, contamination assessment, a regression comparison and rollback criteria.

## D011 — Separate source, render and semantic evidence

**Options:** continue source-role scoring; hide source labels before scoring; create a strict
evidence firewall.
**Decision:** use source only for security and artifact diagnostics, derive visible features
from a canonical render, and require source-independent semantic assessment bound to the
render hash.
**Rationale:** the original scorer could be reward-hacked through IDs, classes and invisible
labelled elements. The benchmark must not reproduce the proxy-optimisation failure it aims
to study.

## D012 — Separate scenario, prompt, condition, trial and evaluation identities

**Options:** one task identifier including random seed; task plus run seed; a fully separated
experimental identity model.
**Decision:** use stable semantic, prompt and condition IDs, then record stochastic model
invocations and scorer applications separately.
**Rationale:** repeated generations must remain replicates of the same item so reliability,
prompt effects and model-by-item interactions are estimable.

## D013 — V1 is an affordance-stratified prospective SVG benchmark

**Options:** full multi-track V1; exact pelican prompt only; narrow one-shot SVG V1 with
representative mobility interfaces.
**Decision:** V1 uses one-shot SVG generation across four interface strata, while repair and
agentic tracks mature independently in V1.x.
**Rationale:** a narrow empirically valid benchmark is preferable to a broad suite whose
measurement properties are untested.

## D014 — Use interoperable research-object provenance

**Options:** Entire only; custom run manifests only; layered provenance.
**Decision:** retain Entire for development history and add content-addressed run manifests,
W3C PROV JSON-LD, RO-Crate metadata, SBOMs and release attestations.
**Rationale:** development provenance and scientific reproducibility answer different
questions and should not depend on one vendor or format.

## D015 — Replace generic validation claims with E0 to E5 evidence levels

**Options:** retain P0 to P3 as the only maturity signal; add informal notes; add explicit
evidence levels and release blockers.
**Decision:** keep Conductor phases for work organisation, add E0 Defined through E5
Operationally hardened for claim strength, and use five cross-track release blockers.
**Rationale:** completed repository tasks do not establish human alignment, empirical
validity, independent reproduction or operational maturity.

## D016 — Canonical renders use an opaque, aspect-preserving canvas

**Options:** preserve transparent pixels; hash alpha and undefined transparent RGB; composite onto a fixed background.
**Decision:** preserve SVG aspect ratio, centre the result on a square opaque white canvas and hash visible RGBA pixels. Inkscape bridge renders use the same contract.
**Rationale:** transparent RGB values and viewer backgrounds can vary without changing the intended picture, while forced square export can geometrically distort the scene.

## D017 — Generate the GitHub work graph and status views from source records

**Options:** manually maintain issue manifests and status Markdown; synchronize only remote issues; generate all derived views deterministically.
**Decision:** Conductor metadata and release blockers are authoritative. The 22 parent tracks, 88 phase issues, five release blockers, track registry and status table are generated and checked in the harness.
**Rationale:** evidence claims and issue state must not drift across duplicated documents.

## D018 — Freeze deterministic human-calibration sampling before ratings

**Options:** convenience sample; judge-disagreement-only sample; balanced deterministic stratification with prespecified pair generation.
**Decision:** stratify by interface, model, score band, disagreement and validity, then generate stable within-task cross-model pairs.
**Rationale:** calibration must cover ordinary performance, boundaries and likely failure modes without allowing post-outcome sample selection.

## D019 — Failed provider invocations remain benchmark trials

**Options:** abort the whole run; silently omit failures; retain failed invocations and optionally continue.
**Decision:** failed generations receive stable trial identities, bounded error records and `failures.jsonl`; the runner can continue under an explicit policy. Retrying and checkpointing are adapter layers, and child commands inherit only an environment allowlist.
**Rationale:** reliability and refusal/error rates are part of model-system performance, and dropping them biases the denominator. Resume capability must not expose unrelated secrets or create duplicate paid calls.

## D020: Do not fabricate a resolver lock in a restricted package environment

## D021 — Rights review packets are fail-closed and artifact-scoped

**Options:** rely on the current ledger prose; review a convenience sample; require a
content-addressed packet covering every mirrored artifact with independent agent provenance.
**Decision:** use the content-addressed, artifact-level packet in
`docs/independent-rights-review-packet.md`. Missing coverage, uncertain permission,
conflicts, or unverifiable provenance defer the item to link/metadata-only and leave RB-05
and T04/P3 partial.
**Rationale:** public visibility is not redistribution permission, and repository automation
cannot establish source-owner authority or independent clearance.

**Options considered:** commit an incomplete `uv.lock`; use only unconstrained dependency ranges; retain a labelled installed-environment snapshot and require a real registry resolution before V1.

**Decision:** retain `constraints/reference-environment.txt` as development evidence, document its limitations, and require a complete `uv.lock`, OCI digest and release SBOM before the stable benchmark release.

**Rationale:** an incomplete lockfile looks authoritative while omitting packages that the configured mirror could not resolve. Explicitly weaker evidence is safer and more reproducible than false precision.

## D021 — Integrate the first-party ecosystem through an executable registry

**Options:** import every repository; document only a short informal list; maintain a typed
registry with direct, pattern, candidate, watch and excluded dispositions.

**Decision:** maintain `benchmark/integrations/ecosystem-registry.json`, validate every
declared evidence path, and publish an audit report. Treat absence of irrelevant assets as
an explicit decision rather than an integration failure.

**Rationale:** repository count is not a quality measure. Thin contracts preserve Dylan's
existing capabilities without turning PelicanBench into a tightly coupled umbrella repo.

## D022 — First-party models do not bypass qualification

**Options:** automatically include Dylan's Hub models; exclude them until V1; include them
as candidates under the ordinary eligibility rules.

**Decision:** include the MLX and PEFT Qwen3 Hermes adapters as qualification-gated pilot
candidates with an explicit runtime profile. Record other first-party model repositories as
considered and not required where their current capability does not match text-to-SVG.

**Rationale:** evaluating first-party models is scientifically useful, but ownership is not
evidence of immutable identity, valid SVG output, licence compatibility or stable runtime
behaviour.

## D023 — Publication is a content-addressed hand-off, not an autonomous write

**Options:** publish directly from the benchmark CLI; maintain disconnected prose drafts;
create a frozen bundle consumed by SourceRight, Authentext, Substack, OSF and arXiv tools.

**Decision:** generate a rights-aware bundle and machine-readable action plan. Every
authenticated external write remains a separate, explicit, approval-gated operation.

**Rationale:** the repository should automate reproducibility and preflight while retaining
human control over authorship, claims, licensing, registration and publication.

## D024 — Human-rating exchange is privacy-minimised by construction

**Options:** export a generic survey table; permit free-text and platform identifiers;
release only stable task/artifact IDs and categorical responses with pseudonymous raters.

**Decision:** prohibit direct-identifier columns and unstructured participant notes in the
V1 calibration table. Export a data dictionary and manifest alongside the assignments.

**Rationale:** the benchmark needs preference and criterion evidence, not an unnecessary
participant-identification dataset.

## D025 — Formal ontology interoperability without false semantic or resolver claims

**Options:** keep ad hoc JSON only; import first-party ontology classes automatically; define
an explicit interoperability profile with reviewed mappings and namespace evidence.

**Decision:** adopt UOGTO's modular JSON-LD, SHACL, competency-question and modelling-decision
patterns through `benchmark/ontologies/interoperability-profile.json`. Treat UOGTO and HPO as
pattern and validation references rather than semantic imports. Reserve the PelicanBench w3id
namespace locally and mark it `registration-planned` until resolver evidence exists.

**Rationale:** common ownership does not make game-theory or clinical phenotype semantics part
of a visual benchmark. Formal validation is useful, while unreviewed imports and an unresolved
w3id claim would create semantic and publication debt.

## D026 — Social dissemination remains an approval-gated publication hand-off

**Options:** omit social distribution; autonomously schedule release posts; export a template
for the existing Postiz agent tooling.

**Decision:** include a placeholder-bearing Postiz JSON template and a `manual-write` action in
the content-addressed publication bundle. Require explicit approval of every target account,
time, article URL, message and uploaded media asset.

**Rationale:** publication automation can reduce clerical work but cannot decide representation,
timing, rights or public claims. Distribution is downstream of a frozen release and is not a
benchmark-validity requirement.

## D027 — Use a committed empirical bridge and a separate confirmatory panel

**Options:** treat the original 33 tasks as the candidate; copy the external factorial study
without extension; preserve an exact replication bridge and add a prospectively balanced
affordance panel.

**Decision:** retain the public heritage prompt, reconstruct the complete 48-prompt empirical
bridge, and use a separate 64-task confirmatory panel across body plans, mobile objects,
interface families and two prompt formulations.

**Rationale:** exact replication supports comparison with prior work, while the confirmatory
panel tests broader compositional constructs without pretending they were discovered by NLP.

## D028 — Human calibration is a staged, locked protocol

**Options:** show prompts before every rating; collect only overall preference; lock blind
recognition before prompt-aware defects and pairwise preference.

**Decision:** use a three-stage state machine: blind open-set recognition, prompt-aware
defect-first criteria, then blinded within-task pairwise comparison. Reject direct identifiers
and preserve content-addressed response receipts.

**Rationale:** prompt exposure contaminates recognition evidence, while a single preference
score cannot validate anatomy, mechanics and interaction constructs independently.

## D029 — Missing local analyzers are deferred evidence, not passing evidence

**Options:** omit unavailable tools silently; weaken the toolchain; provide repository-native
fallbacks and record third-party tools as deferred to CI.

**Decision:** always run the dependency-free static, prose, contract, mutation, taxonomy and
replay checks. Run Ruff, mypy, Pyright, Vale, Hypothesis, mutmut, Cargo, Mojo and Entire when
available, and record absence explicitly.

**Rationale:** constrained environments should still produce useful executable evidence, but
configuration alone is not proof that an unavailable tool passed.

## D030 — Coverage uses opportunity-weighted branch-aware totals

**Options:** enforce only line coverage; average line and branch percentages; weight every
executable line and branch arc once, matching coverage.py.

**Decision:** require at least 90% line coverage and at least 90% opportunity-weighted total
coverage. Report the raw branch percentage separately.

**Rationale:** an arithmetic mean gives a small branch set the same weight as all executable
lines and does not reproduce the authoritative coverage.py total.

## D031 — Committed sourced and derived records are fail-closed on rights coverage

**Options:** trust the source registry for third-party byte artifacts only; require a ledger
decision for every committed sourced record; infer coverage from file presence alone.

**Decision:** every JSONL record under `data/fixtures/` and `data/derived/` must resolve its
`source_id` to a decision in `data/sources/rights-ledger.json` or declare a `project-original*`
`rights_status` on the record itself; `scripts/check_rights.py` fails otherwise.

**Rationale:** byte-artifact checks alone let new sourced records enter committed benchmark data
without an explicit rights decision, so sourcing must fail closed at the record level to keep
any redistributed material clearly cleared.

## D032 — Rights auditing is bounded before parsing

**Options:** trust repository size; impose only a whole-file limit; bound ledgers, artifacts,
records and total record count while rejecting symbolic links.

**Decision:** enforce positive byte and record ceilings through `RightsAuditPolicy`, preflight
every input path before parsing and reject symlinked ledgers or sourced artifacts.

**Rationale:** rights validation processes untrusted provenance metadata. Explicit deterministic
ceilings prevent accidental or adversarial resource exhaustion, while symlink rejection keeps
the audit confined to the checked-out evidence set.

## D033 — Rights contracts require explicit version migration

**Options:** accept any structurally similar ledger; coerce older and future versions; support
only declared versions and require an evidence-backed migration.

**Decision:** accept rights-ledger schema `1.0.0` only, fail closed on absent or unsupported
versions and govern later bridges, migrations and deprecations through the source-rights
lifecycle policy.

**Rationale:** permissive coercion can silently change the meaning of a permission decision.
Exact version handling keeps rights interpretation reviewable and makes compatibility changes
release-visible without discarding historical evidence.

## D034 — Bound Atom ingestion before corpus analysis

**Options:** rely on network timeouts; bound only downloaded bytes; bound downloaded bytes, entry
count and per-entry extracted text before downstream NLP.

**Decision:** enforce positive configurable ceilings for all three dimensions and read at most one
byte beyond the feed limit to detect overflow without buffering an unbounded response.

**Rationale:** a timeout does not prevent memory or parser exhaustion. Layered deterministic
ceilings keep hostile or malformed feeds bounded while preserving the separate rights gate.

## D035 — Require explicit Simon corpus schema migration

**Options:** accept structurally similar corpus objects; coerce versions at the NLP bridge; reject
unsupported versions until migration evidence is implemented.

**Decision:** the writer and empirical-NLP bridge accept schema `1.0.0` only and fail closed on
other versions.

**Rationale:** shape-based coercion can silently change identifiers, fixity or rights meaning.
Exact version handling makes migrations reviewable and preserves historical analysis semantics.

## D036 — Rights review runs through a subagent panel; the single human developer decides

**Options:** require an external human rights reviewer; rely on an authorial self-review; route
every contested artifact to a panel of independent subagent runs and have the single human
developer make the final decision from their options and recommendations.

**Decision:** rights review is performed by a panel of separate subagent runs with distinct
evidence chains, and the benchmark steward (the single human developer) makes the final
decision from the panel's options and recommendations. No independent human reviewer is
required; external source-owner or legal authority is not a precondition for closing T01 P3.

**Rationale:** the project operates a single-developer model; gating T01 P3 on an external
human reviewer or legal authority would hold the programme hostage to an unavailable resource.
Subagent-panel review provides reproducible, independently-checked evidence, while final
decision authority stays unambiguously with the human developer rather than with automation.

## D037 — Retain historical artifacts fail-closed pending rights determination

**Options:** promote agent-panel recommendations as rights clearance; retain uncertain
artifacts while recording their dispositions; or remove all historical references.

**Decision:** retain all mirrored historical artifacts as link-/metadata-only or quarantined
pending a rights determination. Agent analysis may inventory, hash, classify, and draft
dispositions, but cannot constitute independent legal/source-rights approval or authorize
redistribution. RB-05-C1 remains planned until every artifact has a recorded
permission/redistribution decision with redacted, hash-bound evidence. Any ambiguity remains
non-distributable; T04/P3 must not be promoted. This decision supersedes D036 wherever D036
would treat agent-panel evidence as rights clearance or permit phase promotion.

**Rationale:** reproducible agent evidence improves traceability but does not establish source
authority, permission, or redistribution rights.

## D038 — One human decision-maker with agent-panel advice for T14

**Options:** distribute decisions across multiple human approvers; let agents decide
normative or release questions; or route each human-dependent decision through an agent panel
to one accountable human.

**Decision:** the benchmark steward (the user) is the sole human decision-maker for T14.
Every human-dependent choice is first packaged and reviewed by separately run agents, whose
findings, options, risks, and recommendation are returned to the steward. The steward's
recorded decision is required before the choice is normative or release-affecting. Agent
advice does not constitute human-judgement data, independent approval, or release authority.

**Rationale:** a single accountable decision owner avoids conflicting approvals while
preserving adversarial, reproducible agent analysis before each decision.

## D039 — Authorize the bounded T14 calibration pilot

**Decision:** authorize a bounded, blinded T14 calibration pilot over project-original repair
fixtures only. The agent panel recommends the sample, rubric, exclusions, analysis, and
score-compatibility treatment; the benchmark steward is the sole human rater and
decision-maker. Agent outputs are advisory and cannot be represented as human ratings,
independent approval, or E3 evidence. Until the steward's ratings and hash-bound analysis are
complete, T14 remains P2-partial and score compatibility remains
`none-until-normative-release`.

**Decision receipt:** `13d48c64ec74b0a120f18fba1619037d90fc377968d2b83fb7868967cfeb84f9`.

## D040 — Accept the bounded T14 rehearsal and retain the release gates

**Decision:** merge the recorded two-episode steward rehearsal as E2,
non-promotional evidence. Retain it as a completed development rehearsal and authorize
additional project-original episode intake for the prespecified 72/24 calibration. Until
that sample is frozen and rated, T14 remains P2/P3 partial and score compatibility remains
`none-until-normative-release`. Accept the clean-clone rehearsal as E2 evidence only and
require a witnessed second-environment recovery rehearsal before T14/P3 promotion or
stable-release claims.

**Decision owner:** benchmark steward. Agent analysis remains advisory and cannot supply
normative calibration, independent approval, or witnessed recovery evidence.

## D041 — Defer the steward-dependent T14 calibration step

**Options:** require the benchmark steward to continue rating episodes now; let agents
produce ratings that stand in for human calibration; or have agents complete the
repository-owned preparation and analysis while placing the steward-dependent step on a
later roadmap.

**Decision:** pause steward action for the current T14 work period. A panel of agents may
intake and inventory eligible project-original episodes, prepare the blinded 72/24 sample,
run fixture and schema validation, and draft a hash-bound decision packet. Agent outputs
remain advisory and cannot be recorded as human ratings, independent approval, normative
calibration, E3 evidence, or a release decision. The benchmark steward remains the sole
human rater and decision-maker when the deferred roadmap item is reopened. Until the
sample is frozen and steward-rated, T14 remains P2/P3 partial and score compatibility
remains `none-until-normative-release`.

**Later roadmap item:** reopen the steward rating and decision packet after agent-owned
preparation is complete; then obtain the steward's hash-bound ratings and decision before
considering normative calibration, T14/P3 promotion, or score compatibility changes.

**Rationale:** this keeps current progress agent-led without misrepresenting agent analysis
as human judgement or allowing an accountable gate to be silently waived.

## D042 — Approve the T14 pre-freeze redesign and retain accountable gates

**Options:** freeze the existing 96-episode candidate with explicit construct and cluster
waivers; defer calibration; or redesign the fixed-size candidate before a later exact-hash
freeze while separating adversarial diagnostics from the normative sample.

**Decision:** approve the recommended D-T14-01 through D-T14-09 preparation slate in
`docs/t14-gate-decision-packet-2026-08-29.md`. Keep exactly 96 proposed normative episodes
as 24 four-episode scene clusters, with a proposed 18/6 whole-cluster development/held-out
allocation; cross moderate and severe manipulations within defect family; prepare visibly
distinct geometry; and prepare a separate 40-case non-normative diagnostic suite. Use
cluster-level inference and fail closed on sparse endpoints or any unmet promotion gate.
Agents may regenerate, validate, simulate, dry-run, and prepare hash-bound packets.

This decision supersedes D041 only to reopen repository-owned redesign preparation. It does
not freeze the sample, create or authorize human ratings, promote a score, establish
independence, attest, release, publish, or unblind. A fresh steward decision over the exact
reviewed hashes is required for freeze; accountable humans or independent actors must
perform rating, custody, witnessed recovery, and external challenge work; and each external
mutation requires its own later explicit authorization.

**Rationale:** redesign improves independent scene support and construct validity without
increasing the planned normative rating count. Separating diagnostics preserves the
confirmatory estimand while ensuring failure modes are exercised. Fail-closed boundaries
keep preparation from being misreported as empirical or independent evidence.

## D043 — Accept procedural self-custody and authorize a synthetic advisory panel

**Options:** wait for an independent human custodian; use benchmark-steward procedural
self-custody with explicit non-independence; or replace accountable custody and human
judgement claims with agent outputs.

**Decision:** the benchmark steward accepts procedural self-custody under the identifier
`benchmark-steward` and authorizes a role-separated subagent panel for synthetic,
non-normative advice. The study-specific secret and restricted mappings remain local and
outside the repository. Agent outputs may challenge the design, statistics, governance,
and operational packet, but they are not human ratings, independent custody, E3 evidence,
E4 reproduction, a freeze decision, or authority to promote, attest, release, publish, or
unblind.

**Rationale:** procedural blinding and adversarial agent review can test the complete local
machinery without misrepresenting organisational independence or human judgement. A later
exact-hash steward decision remains necessary before freeze, and later human or external
evidence remains necessary for empirical, independent, promotion, or release claims.

## D044 — Freeze the exact T14 procedural E2 preparation bytes

**Decision:** freeze the exact candidate, diagnostic, renderer, protocol, analysis,
allocation, procedural-custody, and synthetic-panel commitments recorded in
`benchmark/evidence/advisory/t14/procedural-freeze-decision-receipt.json`. The tested source
state is commit `a07e52b` with local full-harness result `HARNESS_OK`. The freeze is
procedural, non-independent E2 preparation only.

**Explicit exclusions:** this decision does not authorize ratings, score promotion,
attestation, release, publication, or unblinding. It does not create human judgement,
empirical calibration, independent custody, E3 evidence, or E4 reproduction.

**Amendment rule:** changing any frozen commitment requires a new prospective version, new
custody artifacts, new panel review, and a separate steward decision. Changes after outcome
exposure additionally require sensitivity analysis or a fresh validation wave.

## Test-only T14 repository delivery

The autonomous repository-delivery goal permits committing, opening PRs, checking CI and
merging ordinary repository work. Deliver synthetic storage/allocation helpers separately
from interface assets, unreleased diagnostic results and controlled study material. Keep
the helpers outside the shipped package, with no participant endpoint or asset reader.
This implementation choice does not amend D044 or exercise scientific/publication gates.
The user remains decision-maker rather than a required rater; agent advice remains synthetic
and non-independent. See `docs/t14-synthetic-contract-tests.md` for scope and limitations.

## 7 December 2026 — dependency-update authority maintenance

Use the already observed hosted Mend Renovate provider as the sole dependency
proposal authority once its applicable manager coverage and account scope are
confirmed. Replace the failed, write-capable scheduled action with a read-only
pinned configuration validation call, preserving the current dependency policy.
The local contract now checks the exact known caller shape and prevents adding
a second Dependabot configuration; it is not an estate-wide workflow parser or
provider entitlement check. Keep benchmark meaning and evidence levels unchanged.
See T12/#84, repository-standards #2 and renovate-config #15. Integration requires
the shared receiving revision and all normal hosted checks.

## D045 — Add four authoring conditions using upstream application tools

**Date:** 15 December 2026 (Australia/Brisbane).

**Decision:** add `pelican-four-stage/0.1` with `svg-code`, `penpot-app`,
`threejs-code` and `blender-app`. Preserve the existing one-shot heritage condition
and frozen SVG V1 files, identities and scores. Keep feedback, assets, budgets and
runtime/tool identities explicit; compare condition-specific outcomes before any
cross-media aggregate.

Use Penpot's official MCP/Plugin API as the first native vector candidate and
Blender Lab's official MCP as the native 3D candidate. Figma is optional;
Inkscape remains a renderer/export fallback. Retain `krita-cli` as historical
proof-of-concept evidence without a production dependency or maintenance burden.
PelicanCanvas remains the deterministic fixture/reference environment. This
updates the production adapter choice in D005 without replacing its prior evidence.

**Implementation:** reuse artifact/provenance and failure contracts, upstream
GLB exporters and one common viewer. Keep native files and frozen exported scenes.
An ordinary `blender-bpy-reference` program is a trusted engineering fixture, not
a fifth stage, a live MCP qualification or evidence of GUI control. No custom
application bridge or general graphics framework is required.

**Evidence and scope:** the new catalogue and protocol are experimental. Each
slice needs actual verification before E2, and application control, calibration
and independent reproduction remain separate acceptance criteria. The earlier
T21 prototype covered supplied frame-score helpers only; its new static-scene
work is recorded as partial. Animation, rigs, physics and broad transfer follow
only after the static path is evidenced. This decision neither amends the frozen
V1 study nor authorises empirical or publication claims from synthetic fixtures.

Scene commands use the standalone `python -m pelicanbench.scene_cli` entry point.
Receiving the foundation review preserves the main CLI bytes and the existing r5
protocol lock, with no protocol amendment or regenerated historical scene evidence.

**Sources and owners:** `docs/four-stage-programme.md`,
`benchmark/experiments/four-stage-v1.json`, T15 (existing `T15-P2-W02`) and T21.

## D046 — Pair four cycling contexts across static and temporal media

**Date:** 15 December 2026. **Status:** accepted experimental engineering scope.

**Decision:** add `pelican-cycling-context/0.1` as a separate experiment: beach
footpath, velodrome, mountain-bike enduro world championships, and a Belgian
cobbled one-day classic. Each has SVG/Penpot static 2D, Three.js/Blender static
3D, and Three.js/Blender 3D video conditions: 24 primary cells per model and
independent replicate. SVG and Penpot animation are supplementary routes rather
than assumed capabilities. The heritage prompt, frozen V1/r5 contracts and
`pelican-four-stage/0.1` remain unchanged.

**Implementation:** reuse the existing trusted rider, native vector helpers,
Blender/Three.js exporters, bounded artifact checks and common capture approach.
A separate video profile samples 48 frames at 12 fps over four seconds from a
frozen animated GLB. FFmpeg encodes the frames; a hash-bound ffprobe report
records the resulting stream. Keep native projects, static views, animation,
frame hashes, runtime/source identities, failures and complete inventories.
Standalone `pelicanbench.cycling_cli` avoids changing the locked V1 CLI.

**Inference:** an independent creation attempt is the experimental unit. Views,
frames and edits are repeated observations. Reusing a static scene for a video
is a declared transfer arm, and the trusted engineering pilot uses that reuse
without pretending to fill independent model cells. A format-valid video is
not proof of coherent riding. Fixed-gear track motion, downhill coasting, tyre
contact, terrain response, identity and scene recognition need visual ratings
and calibration. No fixture receipt permits model ranking or live application
qualification.

**Ownership:** extend T15's existing application qualification and T21's media
work. Use generic race contexts with project-authored geometry; no event logos,
historical rider likenesses or third-party race footage are required. Source
references and prospective assessment criteria are recorded in
`docs/cycling-context-programme.md` and
`benchmark/experiments/cycling-context-v1.json`.

## 13 December 2026 — Consolidated arXiv preparation provider

**Decision:** use `edithatogo/repository-standards/publishing/arxiv` for the
existing local manuscript-quality hand-off, with candidate revision
`539f273e84cc5c336caedb31be4915b2ab04c06b` qualified before consumer receipt. The publication plan names
the component's working directory explicitly. Retain the former donor's
identity and original source revision as historical evidence.

**Acceptance:** test the generated command against an isolated checkout path
containing spaces; reject a successor registry entry missing publication
interfaces; retain deterministic bundles and disabled external writes; run the
full harness and native checks; receive the provider on main before merging
this consumer. No normative benchmark content, empirical evidence level,
rights clearance, publication authority or T14 freeze decision changes.

## 15 December 2026 — Remaining engineering completion

**Decision:** consolidate the approved remaining work into one receiving change.
Use the official static Space SDK for saved-result inspection and retain the
existing Python evaluator for local SVG scoring. Remove the unused Gradio runtime
and its 22 exclusive packages, including orjson; preserve the separate unqualified
human-study reference. This supersedes the explorer dependency hold recorded in
the earlier review, without claiming an upstream fix or authorizing publication.

Use explicit, matched judge quality observations for bounded sensitivity reports.
Raw agreement values remain diagnostic E2; empirical admission still requires the
independently approved calibration receipt. Record amendment PB-AMD-006 and archive
the preceding r5 protocol lock. Normative scores and candidate tasks do not change.

Reproduce committed source in a fresh locked environment, retain the full log and
observed runtime, and validate their identity before release packaging. Compare
Linux/macOS fixture outputs as technical E2 evidence. Describe universal Python
lock candidates in the SPDX SBOM and installed packages in execution receipts.
Neither record establishes an immutable operating system or independent study.

Qualify the compatible Action majors and use the final dependency-dashboard preset
accepted by Renovate 44 and 45. Replace the obsolete offline caller draft with the
provider-specific qualification handoff, keeping existing T17 ownership open.
A permanently queued workflow or an unrelated hosted-image success would not
supply the missing PelicanBench runner and scanner evidence.

**Evidence:** `docs/remaining-work-completion-2026-12-15.md`,
`docs/v1-pilot-amendment-006.md`, `docs/offline-security-qualification.md`,
focused regression tests and current renderer conformance. Final integrated and
native checks are recorded with the receiving PR. No human observations, live
paid provider executions, releases or external publication were manufactured.

## D047 — Receive cycling work and complete the governed preparation handoffs

**Date:** 15 December 2026. **Status:** accepted engineering scope; empirical gates remain open.

**Decision:** reconcile the existing cycling PR #207 with main after #206 and keep
the continuation in that receiving PR. Preserve the five original static receipts,
the twelve cycling reference bundles, historical r5/r6 evidence and the current
SVG task commitment. Keep the locked static explorer and external environment
installation in the scene workflow while adding the pinned cycling Blender lane.

The numerical-video review reproduced an unbounded exponent allocation before
`Fraction` conversion. Accept only bounded integer, decimal and rational ffprobe
forms before conversion; malformed reports produce invalid receipts. Reverify
the historical archives and fresh static/video exports without relabeling scripted
Blender fixtures as live MCP qualification.

Implement the missing three-stage preparation command by reusing the existing
sampler, same-task pair generator and stage receipts. Validate actual PNG bytes,
strict response fields and numeric types, blinded presentation, task-scoped rater
slots, repeats, assignment ownership and receipt chains. Require all same-task
blind answers before prompt disclosure, including repeats and cross-panel reuse.
Keep production storage, recruitment, consent execution and accessibility open.
Preserve the exact governed protocol and determination bytes; clarify historical
status and workload assumptions in the separate implementation guide.

Use GitHub Actions for the actual source/runtime readiness report and explicit
bounded model-canary execution. Reuse the existing executor and verify retained
receipts before accepting its completion. Provider configuration and scoped
authorization are external inputs; no model, credential, price or spending cap is
inferred. Record prospective PB-AMD-007/r7 and preserve the r6 lock verbatim.

**Evidence:** `docs/human-calibration-preparation.md`, `docs/qualification-actions.md`,
`docs/v1-pilot-amendment-007.md`, the focused regression tests and the local native
review records under `benchmark/evidence/completion-2026-12-15/pr207-local-native-review/`.
The full harness and protected final-source Actions runs remain receiving gates.

## D048 — Complete bounded engineering work and reconcile track closure

**Context:** On 15 December 2026 the owner requested implementation, Conductor
review, fixes and archival for T00–T20, using GitHub Actions and one consolidated
change where possible. This continues the existing scoped scientific decisions.

**Decision:** Implement and review the available engineering and remote technical
work. Record AMD008 before the fixed supplementary local CPU canary. Retain actual
failed outcomes, publish only the reviewed public development dataset and static
explorer, and keep participant, frozen T14, empirical promotion and scientific
release gates intact. Do not turn agent review into independent human evidence.

The accepted **23 August 2026 T01 rights packet** binds five original inventory
files and expressly closes its scoped P3 checkpoint. Its historical label `D042`
collides with the later T14 decision of that name in this log; the dated packet
and its exact hashes identify the rights acceptance. Preserve both historical
records. Reconcile T01's stale planned checkpoint against that accepted E2 scope
and archive after current verification. Its reviewers were separate agent runs,
not independent human rights experts. Newly acquired MIT historical SVGs are
quarantined candidates requiring their own admission; the earlier acceptance
does not cover them. T00's existing scoped archive is retained, with the actual
148-issue synchronization read-back replacing its stale blocked work package.

**Closure rule:** Other tracks remain active wherever their phase or nested work
package still requires actual participants, expert acceptance, independent
reproduction, model campaigns, live application qualification or production
history. Archiving does not waive those requirements. The work-graph validator
now rejects archives with incomplete phases or work packages.

**Compatibility and evidence:** See `docs/v1-pilot-amendment-008.md` and
`docs/tracks-t00-t20-review-2026-12-15.md`. Candidate task identities, normative
SVG weights and frozen T14 bytes remain unchanged. Historical diagnostic receipts
remain available; agreement, reliability and trajectory comparisons must identify
the corrected implementation revision.

## D049 — Apply review findings and retain observed execution outcomes

**Date:** 15 December 2026. **Status:** accepted engineering corrections; remaining
scientific and operational decisions retain their stated gates.

The first fixed GitHub Actions CPU canary completed all nine cells and failed
model qualification. Preserve its r8 receipt, including four valid secure renders,
three rejected complete SVGs and two incomplete generations. Do not reconstruct
the original message bodies that were not retained. AMD009 records the HTTPS
redirect repair and AMD010 introduces opt-in bounded, credential-redacted response
retention for future execution. Complete and truncated records both require a
valid full-content identity; truncation never implies full-body retention. Model
requests, candidate panels and the initial negative result remain unchanged.

Review of raw candidate SVG distribution found missing artifact-scoped source
clearance. Remove those bytes from the receiving tree and retain immutable metadata
and the historical analysis, without erasing prior Git history or inventing a new
rights decision. Audit raw candidate files and typed metadata directly: a
candidate label, nested object or scalar metadata field cannot waive the boundary.

Receive the shared numeric privacy review through repository-standards #463 and
pin its verified receiving commit. Preserve the unrelated image-source failure
as a separate qualification result. The privacy action does not use that image.
Do not weaken scanners or use a numeric false-positive review as source admission.

Qualify the official OpenEnv transport as an isolated optional development surface.
Use the maintained vendor-supported JSON compatibility replacement with an exact
lock, full audit, identity/regression guard and maintenance expiry. Preserve the
original failed audit. The scripted Canvas wrapper is not a benchmark scorer or
human study service. Actual container execution is a hosted gate; a Python package
audit does not qualify the base OS. The connected account has no PRO entitlement
for a new Docker Space; no plan, billing or hardware upgrade is authorized here.

Share the standard-library-only guard with the separate practice UI, verifying
its exact locked and audited runtime before UI imports. Preserve all governed
reference bytes and historical receipts. Re-run the established practice browser
checks; a successful technical replay does not qualify participant operation.

Repair the native mutation campaign's tracked-input staging, NumPy re-import,
coverage path and pytest routing defects without removing configured target
modules, test paths or assertions. Prove generated-code execution and retain
campaign results from the actual source. A miniature killed-mutant test is not a
full campaign. Qualify infrastructure changes through the same bounded full
GitHub Actions lane used for scheduled/manual execution.

Implement the optional rendered-text audit without changing the normative
firewall or scorer. Bound the local process and canonical pixels, fix descendant
cleanup, and retain actual transcription errors and clean-control false positives.
The audit is a manual-review signal; no outcome grants judge eligibility or
establishes malicious intent. Human adjudication and detector calibration remain
open.

The static explorer's nested-input guard and offline restore checks address its
declared artifact-inspection scope. T13 may close at E2 only after its repaired
source passes the full harness and immutable Hub publication/read-back. No human
usability, future voting service or sustained E5 operation is inferred. Other
tracks retain incomplete phases or work packages where their actual criteria
remain unmet.

Verify the current Entire binary and generated Codex hooks, but retain the actual
`trust_review_needed` and absent-session result. Do not reconstruct earlier session
provenance or upload transcripts. Correct the publication-only Substack title/date
against its primary page while preserving the historical source registry and
unverified SourceRight sidecar. Bibliographic metadata checking is not scholarly
acceptance or permission to submit a paper.

**Evidence:** `docs/tracks-t00-t20-review-2026-12-15.md`, the dated receipt directory,
`hf/openenv/evidence/2026-12-15/`, `docs/static-explorer-operations.md`,
`docs/quality-engineering.md`, `docs/entire-provenance.md` and
`publications/arxiv/reference-metadata-corrections.json`.

## D050 — Complete executable service and application gaps without promoting evidence

**Date:** 15 December 2026. **Status:** accepted engineering implementation;
scientific, participant and operational acceptance remain separate decisions.

The remainder review found executable work behind the broad T07, T09 and T15
blockers. Implement those components on the same consolidated PR, retaining their
explicit limits and testing their actual boundaries before changing track state.

T07 receives a separately versioned local collection service using the existing
prepared-study and response contracts. Consent acceptance, scoped bearer sessions,
blind-before-prompt disclosure, transactional response locking and withdrawal must
work with synthetic participants before any production claim. Independent review
reproduced response substitution, deletion and expired-session revival after direct
database edits. Bind retained responses to authenticated events and authenticate
the complete mutable authorization/store state. Preserve the failed revisions and
regressions; a plain response checksum or intact event chain alone is insufficient.
An external audit anchor includes both the event head and state identity. This
does not supply identity delivery, participant consent, private deployment,
backup erasure or independent operational qualification.

T09 receives an isolated Gaussian crossed-estimator candidate with explicit
within-interface object contrasts, covariance components and repeated-rating
identities. Keep the final likelihood, estimands and inference decision open.
The 320 seeded synthetic draws retained three rejected fits and undercoverage for
several conditional intervals. Do not suppress those outcomes, tune selected seeds
or call the conditional intervals qualified. Record the remaining computational
work: prospectively specified uncertainty/refitting, an established REML/finite-
sample comparison, full planned allocation size and distributional sensitivity.
The candidate cannot replace the frozen analysis or authorize empirical claims.

T15 receives a bounded disposable application driver using the pinned official
Penpot MCP/plugin, four predeclared cycling contexts, native editing/undo/reload
and complete native exports. Local helper/browser contracts do not qualify the
live application. GitHub Actions must retain the actual successful or failed
trajectory and cleanup result. Diagnostic failures must not bypass cleanup, and
loopback readiness must reject redirects. No real account, model call or production
deployment is part of this qualification.

Preserve the active bounded native mutation campaign when a meaningful new source
update arrives, keeping the newest pending source for its own full qualification.
This scheduling repair changes no configured module, test selection or time bound.
Results continue to identify the exact tested source; the earlier campaign cannot
qualify the queued tree.

Retain every supplementary r10 CPU execution. The a4 and 9d runs have matching
response hashes/statuses in all nine cells; the c800 run differs and includes two
source-accepted documents whose malformed namespace the renderer rejects. The
recorded platform difference does not establish causality. All runs failed the
frozen qualification thresholds. A separately bounded namespace diagnostic may
explain the public observation, but it changes no source gate, score, old outcome
or model eligibility. Normative adoption requires compatibility and contamination
review plus the existing promotion/amendment process.

Actual OpenEnv source/client/container execution, complete receipt retention and
cleanup now pass on the recorded 9d source. The 107 installed third-party package
identities match the audited closure. This closes that engineering gate only;
compute entitlement, production participant service and operating-system image
qualification are not inferred.

**Evidence:** `docs/tracks-t00-t20-review-2026-12-15.md`,
`docs/human-collection-service-v2.md`, `docs/t09-crossed-estimator-candidate.md`,
`adapters/penpot/qualification/README.md`, `docs/svg-namespace-candidate.md`
and the immutable source-bound receipts referenced by those documents.

## D051 — Correct metadata and validation evidence boundaries

**Date:** 15 December 2026. **Status:** implemented engineering review correction;
final protected reception remains separate.

The requested T01/T02/T03/T04/T05/T11/T18 review started from the existing
PR #211, avoiding a duplicate implementation. Synthetic negative inputs
reproduced three defects: source payloads in allowed bibliographic fields,
unknown ontology references accepted as successful negative competency cases,
and repeated feed records removed before duplicate accounting. Enforce bounded
plain metadata and typed fields, validate references before logical evaluation,
and count original feed records while retaining conflicting-content checks.
An independent review also corrected a metadata false positive for spaced
mathematical inequalities.

**Compatibility:** the five accepted source inputs, 194 Simon metadata records,
seven canonical ontology sources, all four canonical competency outcomes,
dated archive report, task commitments, protocol locks and scoring are unchanged.
Only malformed metadata, unresolved references and duplicate inventories receive
different validation outcomes. These checks do not grant source permission,
establish empirical annotation accuracy or promote a normative scoring heuristic.
Existing T01 technical archival remains accepted; the other six tracks retain
their documented human, source, deployment and operational requirements.

The complete implementation harness passed 1,857 tests with two explicit optional
skips, 92.29% combined coverage, eleven taxonomy groups and nine mutation
sentinels. The T11 work-package summary now links actual hosted image and repaired
explorer evidence while preserving the live endpoint gate.

**Evidence:** `docs/requested-tracks-review-2026-12-15.md` and
`benchmark/evidence/requested-track-review-2026-12-15/review.json`.

## D052 — Receive engineering repairs and preserve acceptance in linked tracks

**Date:** 15 December 2026. **Status:** steward-approved scope and source decisions;
implementation and independent review complete; all eight protected checks and
the full Python 3.14 harness passed on `975abbc221e7b29b3e9617d594a30fef1d432f45`.
PR #245 records integration and the later receiving-main verification.

Start from the verified receiving main for PR #211 and check open PRs before
implementing further work. The six requested tracks still contained executable
engineering gaps as well as requirements that need operational, expert or human
evidence. Keep those requirements distinct and preserve their exact wording.

T02 adds fresh Ubuntu/macOS recovery of the pinned historical source tag and an
exact comparison against its immutable receipt. Local source recovery does not
establish a hosted result, recovery of an actual published package, or an
independent operator appointment. T03 prepares the unchanged ontology exports,
resolver template and 108 local identifier traces without inventing a public
target, namespace registration, server execution or expert review.

T04 corrects document identity collisions with a versioned annotation pipeline.
Version 0.2.0 binds source, record, exact text and source span; explicit 0.1.0
replay retains historical outputs. Legacy identifiers may be many-to-one, and a
content fallback does not establish a distinct publication. Empty inputs must
not bypass version validation. Receiving tests caught that the new command options
changed a protocol-locked CLI. Restore that exact CLI and its legacy behavior;
provide the versioned corpus command in a separate module without changing the
study lock. Human-reviewed labels, source permission and the specified
double-annotation study remain acceptance requirements.

The steward separately accepted the exact six-SVG MIT source decision after two
independent agent reviews. Retain only those immutable SVG bytes and their
licence, with three fixity checks and attributed descriptive use. Bind permission
to the source, manifest path and exact manifest bytes. A scoped decision cannot
authorize a replacement inventory or unrelated corpus; removing its scope fields
while retaining its receipt must fail closed. Existing unscoped historical
decisions remain compatible. Preserve the earlier removal, analysis and panel
receipts. The fresh analysis retains all six outcomes, including the unrendered
animated rejection. Source permission does not prove model attribution, generation
timing, empirical admission or temporal validity.

T11/T18 add an opt-in loopback HTTP adapter and browser interface over the
unchanged collection core. Independent review reproduced premature worker-slot
release on repeated cancellation, lost consent-response recovery and a missing
initial-load retry. The receiving PR review additionally caught stale response
fields surviving a failed next-image load. Clear the active view and old fields
before loading, and activate the next assignment only once its own media and
empty fields are ready. Retain a worker slot until execution actually ends; require
the original invitation, exact consent and a separate client nonce for bounded
in-memory response retry; keep assignment reload available after consent. Explicit
qualification checks preserve all original predicates independently of assertion
compilation settings. This
does not provide durable crash recovery, public participant hosting or production
identity and storage. Actual synthetic HTTP and Chromium observations qualify
only their declared engineering scope.

The steward approved archiving the completed engineering scopes of T02, T03,
T04, T05, T11 and T18 after verification. Carry all unchanged outstanding
requirements into T22–T27, respectively. Preserve byte-identical original specs,
plans and metadata, all 22 incomplete plan tasks, conditional specification work
and the three incomplete packages. Retain their E2 evidence and unchanged release
blocker states and criteria. The strict archive validator remains in force.
Close original engineering issues only after protected reception; active successor
issues retain the unmet work, and superseded package issues do not claim completed
acceptance.

**Evidence:** `docs/requested-tracks-followup-2026-12-15.md`,
`conductor/acceptance-transfers.json`, the approved decision receipts and independent
reviews in `benchmark/evidence/requested-track-followup-2026-12-15/`, and
`benchmark/evidence/human-http-v2-2026-12-15/`.

The protected receiving receipt records 1,992 passing tests, five declared optional
skips, 11 passing subtests and 92.30% combined coverage. Actual synthetic HTTP,
Chromium media-failure recovery and isolated container qualification also passed.
These observations retain E2 engineering evidence and all acceptance boundaries;
the final evidence-only head remains subject to the same protected merge checks.

## D053 — Complete remaining engineering work with explicit acceptance boundaries

**Date:** 15 December 2026. **Status:** implementation and independent review in
progress under the user's T00–T20 request; additional scope transfers are proposed
only after the completed work and receiving evidence are reviewable.

The fresh preflight found no open PRs and received main `79e2581`. Nine requested
tracks already have reviewed archives. Preserve those archives, the earlier exact
six-artifact source decision and the approved T22–T27 acceptance transfers.

For T09, keep the original dense estimator, frozen analysis and failed simulation
receipts unchanged. A separate grouped covariance operator handles the planned
3,456-row scale without observation-sized dense matrices. The first full-size
moment/bootstrap result exposes residual-boundary failures, which remain recorded.
A distinct, predeclared constrained REML candidate profiles residual variance,
checks optimization boundaries and refits variance components in every bootstrap
draw. Independent dense algebra and pinned statsmodels comparisons qualify only
their stated numerical scope. Retain every failed fit/start and all fixed seeds;
finite-sample interval, human and prospective scientific acceptance remain open.

For T15, use actual native application failures to identify the missing effective
host port mapping. Keep the pinned images, internal network, fixed loopback origin,
HTTP-200 readiness and four-context replay criteria. Any transport correction must
bind to the owned frontend container and remain bounded, observable and disposable.
Unit tests cannot substitute for the actual successful native replay.

For T17, preserve the original native mutmut campaign and its generator limitation
on decorated methods. The supplementary source-mutation campaign leaves decorators
and canonical source intact, verifies a passing baseline and actual test-body/import
witnesses, and reports killed cases, equivalent survivors, exclusions and failures
separately. Recheck the concrete native survivors with the new analytical tests;
do not combine supplementary and native counts into a single mutation score.

For T19, bind primary bibliographic observations to exact CSL and evidence bytes.
Use a versioned publication-only title correction when the source catalog contains
a descriptive label, preserving unknown dates, authors and historical registry
bytes. Keep transport status outside bibliographic provider data after the pinned
SourceRight scanner interpreted HTTP 200 as a publication year. Retain initial and
corrected reports. A provider-candidate count is metadata coverage, not scientific
support, human review or new redistribution permission. No source body is copied.

Reconcile T07, T12, T14 and T20 with actual receiving evidence already obtained.
Keep new-source checks distinct from historical passes, and preserve participant,
Entire-session, exact-release, recovery-witness and sustained-operation requirements.
No protocol input, normative score, evidence level or release criterion is promoted
by this engineering work. The strict archive validator remains in force.

**Evidence:** the separately versioned T09 plans and advisory receipts,
`docs/source-mutation-campaign.md`, `docs/t19-reference-verification.md`, and
`benchmark/evidence/all-tracks-2026-12-15/existing-receiving-main.json`.

## D054 — Retain bounded engineering improvements and their negative evidence

**Date:** 15 December 2026. **Authority:** the owner's T00–T20 implementation,
review, repair and archival request; the earlier six-track scope and six-artifact
source decisions remain separately bounded.

Receive the remaining engineering changes in PR #246 and the parallel maintenance
source already received through PR #247. Preserve every frozen source, score,
protocol and T14 D044 boundary. The independent engineering reviews and actual
executions are summarized in `docs/all-tracks-completion-2026-12-15.md`.

The namespace proposal has a retrospective public-input compatibility and
contamination record; it does not become a normative gate. The separately
predeclared grouped/REML candidate removes the dense scale limitation and refits
variance components, but its actual diagnostic undercoverage remains a failure.
No seed is replaced, threshold relaxed or failed optimizer start discarded.

The fixed Penpot runtime uses the inspected bounded transport and actual native
UI export because its pinned Plugin API export fails upstream. Keep that failed
request and the original readiness failures. Native editable bytes require
correspondence to the observed application state in addition to valid archive
structure. Native fixture success does not establish semantic calibration,
independent reproduction, temporal capability or production operation.

The supplementary mutation lane preserves decorators and canonical source.
Its versioned second plan covers every declared method in the fixed inventory;
expected equivalent survivors and the old native counts remain separate. The
full native receiving campaign is an actual execution gate, not an inferred
zero-survivor claim. Primary-reference verification and complete hosted bundle
retention remain distinct from scientific, rights and scholarly approval.

The original T00, T01, T02, T03, T04, T05, T11, T13 and T18 engineering archives
remain intact. T22–T27 retain their approved acceptance scope. Any proposed
additional engineering archives must preserve unchanged outstanding requirements
in linked active acceptance tracks and obtain the required scope decision.
Do not extend the earlier six-track decision silently or relax the archive
validator. The complete harness and protected receiving checks remain required.

## D055 — Receive the reviewed T00–T20 engineering integration

**Date:** 15 December 2026. **Authority:** the owner's implementation, review,
repair and archival request; the earlier six-track scope approval remains bounded.

Continue PR #248 from `f646322`. Preserve native mutation survivors and source-bound
publication/application artifacts. Receive supplementary SVG animation at E2 only,
with identical fixture bytes after two explicit runtime guard repairs. Include
nested work packages in issue accounting. The trusted provider reviews two exact
historical source-digest findings. Scan changed text ZIPs with bounded extraction,
complete coverage, original directory sensitivity, literal path components and
redacted blocking receipts. Other binary contents remain outside that scan scope.

The local executor reset interrupted the first integrated harness (exit 137)
and left the final archive scan unverified. Recover source explicitly and requalify
restored bytes. Current evidence is in
`benchmark/evidence/t00-t20-finalization-2026-12-15/` and
`docs/t00-t20-finalization-2026-12-15.md`.

No score, frozen protocol, scientific threshold, rights/participant permission,
release blocker or evidence level changes. Additional engineering archives require
the separately prepared scope decision and unchanged active acceptance successors.

## D056 — Recover managed local collection operations without migrating stores

**Date:** 15 December 2026. **Authority:** the owner's T00–T20 implementation,
review and repair request; participant collection and publication remain gated.

Add `HumanCollectionOperationsV2` as an explicit opt-in authenticated store profile.
Its configuration marker and expanded state authenticator cover the managed-copy
inventory. The unchanged `HumanCollectionV2` constructor rejects this profile;
existing stores and the core, HTTP and browser paths are not migrated.

Recovery requires an independently retained checkpoint and a bounded authenticated
sibling journal. Admission and cleanup validate both under SQLite's writer lock.
Each live instance retains its newest verified checkpoint floor. Committed progress
can recover after process loss from the preceding external checkpoint, while an
ambiguous journal-before-commit state is refused. If the external checkpoint stays
old, coordinated rollback of both SQLite and the journal to that anchored state
can remain undetectable without a newer external or live verified checkpoint.
Nonblocking, no-follow journal reads reject unsafe file types.

Withdrawal commits capability revocation and managed-copy erasure intent before
unlinking files. Pending erasure resumes before ordinary operations. This guarantee
covers owned, registered local files and authenticated publication orphans only;
unmanaged exports, external backups and physical remnants remain unverified.
Hosting, identity, secret custody, human accessibility and actual participant
collection still require their existing acceptance. No collection gate is promoted.

**Evidence:** `docs/human-collection-operations-v2.md` and the source-bound
implementation, qualification and independent-review receipts under
`benchmark/evidence/t00-t20-finalization-2026-12-15/`.

<a id="d054--adopt-community-security-and-fair-standards-with-observed-evidence"></a>

## D057 — Adopt community, security and FAIR standards with observed evidence

Recorded as D054 in parallel PR #249; indexed as D057 when receiving that merged
work so decision identifiers remain unique. The original heading anchor is retained.

**Date:** 15 December 2026. **Status:** implementation and receiving validation
under the owner's homepage and broader repository-standards request.

Use the existing repository-owned harness, scientific contracts and protected
merge checks. Apply the estate profile at `157e0692` where it adds missing
capability: usable onboarding, complete community guidance, discovery metadata,
licence/citation clarity, continuous assurance and provisional FAIR assessment.
Keep the separately commissioned maintenance source lock intact.

Restore the full text of the already selected Apache-2.0 licence and retain
copyright in NOTICE. This is not a new licence grant for historical or generated
material. The data card must reflect the previously approved exact six MIT SVGs;
RO-Crate uses an explicit contextual rights statement for mixed run contents.
Remove the unsupported citation date and paper reference. Keep the observed
package/tag version discrepancy visible until a reviewed migration resolves it.

Run ALint without command spawning and verify official archive digests. Require
the complete expected rule identities, severities and analysis results, rather
than accepting an empty report or a successful process exit. RepoHealth remains
advisory; its skipped checks are not successes. The 17-control community bootstrap
inspection and the seven-control native hosted gate have different scopes.

Isolate Scorecard publication from repository execution, reduce job permissions
and separate release build validation from privileged publication. Bind the
release handoff to source and artifact identity, and reject inconsistent version
metadata. A configured attestation action does not establish a SLSA level or a
verified release. Preserve existing zero-review protection and scientific gates.

The FAIR request authorizes an explicit central registry opt-in, not an accepted
assessment. The public checker has mutable internal runtime dependencies, no
commit input and a badge-sensitive exit status; retain those limits and actual
execution status. ARDC answers, FAIR4RS mapping, hosted observations, archival
identifiers and owner acceptance require their own evidence.

Inspect hosted settings independently of repository files. GitHub's private
reporting, scanning and push protection are active; issue and PR creation are
restricted to collaborators, so public support guidance uses Q&A. Hosted
Dependabot security updates are also enabled despite the intended Renovate-only
PR policy. Preserve protection while verifying and reconciling writer ownership.

The CodeQL weak-sensitive-hashing alert was independently traced to environment
variable names and configuration content, not actual credentials. Existing
credential-retention tests and an isolated token-rotation check passed. Dismiss
only that observed false positive with the reasoning recorded on the alert;
retain the query and SHA-256 content-addressing contract.

**Evidence:** [standards applicability and acceptance matrix](repository-standards.md),
[FAIR assessment](fair-software.md), `docs/evidence/`, the independently verified
fixture comparison and the final source's local and hosted validation records.

The owner subsequently made fuzzing, mutation analysis, property-based testing
and profiling explicit requirements. Preserve the native guided/seeded campaigns
and full mutmut target selection. Add process deadlines and multi-seed receipts,
generated safety/state invariants and directly reported Hypothesis statistics.
Retain the actual mutation survivors and decorated-class limitation. Profile the
public fixture with separate timing and instrumentation passes, source/output
binding and real resource guards; do not infer performance budgets or scientific
acceptance from these diagnostic measurements.

## D058 — Preserve issue identity during explicitly approved acceptance transfers

**Date:** 15 December 2026. **Authority:** the owner's implementation, review
and repair request. This implements a guarded capability; it does not approve
any additional archive or acceptance-scope transfer.

Existing unfinished work-package issues must retain their issue numbers and
discussions when their authoritative owner changes. GitHub's ordinary native
sub-issue attachment cannot replace an existing parent. Enable replacement only
for a separately approved successor whose metadata binds the exact registry,
complete proposal and owner-decision JSON hashes. Preserve the original package
criteria, status, evidence level, issue number and predecessor phase records.
Preview relation fields and unapproved records grant no replacement authority.

Before replacement, verify the same child issue identity and actual predecessor
phase. An already-correct successor parent is idempotent. After the API operation,
read back both unchanged child identity and the new parent. Unavailable or
unexpected parentage and failed post-write verification stop the approved move
path. Ordinary attachments and the already approved T22–T27 registry retain
their existing behavior and bytes.

The additional archival proposal remains unapproved. All five release blockers,
scientific gates, original acceptance criteria and the strict archive validator
remain intact. Actual issue creation and replacement require the eventual
owner decision and receiving checks; this implementation performs neither.

**Evidence:** `scripts/sync_github_issues.py`, its existing integration test
module, and the source-bound review and receiving records under
`benchmark/evidence/t00-t20-finalization-2026-12-15/`. The live predecessor
readback confirms all seven proposed package moves currently start from their
registered original phases.

## D059 — Reconcile dependency-managed skills with their local adaptations

**Date:** 16 December 2026. **Status:** implemented candidate; independent review
and final receiving checks remain explicit.

Use the existing Renovate submodule manager and Conductor refresh/check helpers.
A gitlink update selects candidate upstream code. The lock also binds all tracked
upstream file bytes, six local skill adapters and an independent review receipt.
The existing full harness validates that binding. A read-only proposal supplies
the exact comparison inputs without creating an acceptance result or changing
local operating instructions.

Remove the refresh helper's separate hardcoded commit, which could restore the
old source after a bot updated the Git dependency. Initialize the indexed gitlink
and fail visibly until the source and adapters are reconciled. Retain independent
agent review under the owner's existing authority; do not add a mandatory human
review for ordinary dependency engineering. Benchmark promotion keeps its
separate human decision.

The first candidate changes only eleven upstream catalogue URLs. Primary skill
prompts and local adapter bodies remain unchanged after source comparison.
The recorded receipt must reflect actual independent review before the guard
passes. It is provenance within the reviewed repository, not cryptographic proof
that a reviewer acted or evidence that a global skill cache was refreshed.

**Evidence:** `tests/test_conductor_install.py`,
`.conductor/vendor/UPSTREAM.lock.json`, `.conductor/vendor/REVIEW.json` and the
T20 dependency reconciliation work package.

## D060 — Derive new Python distribution versions from Git

**Date:** 16 December 2026. **Authority:** the owner's continued T00–T20
implementation and review request.

Use Hatch-VCS to produce Python distribution metadata from repository tags.
Runtime version access reads installed metadata lazily so the separate statistical
reference environment can still import source modules without installing the
Python 3.14 application. An uninstalled source tree has no asserted package
version. Preserve protocol, scorer and dataset version namespaces independently.

Keep project citation templates free of a mutable version. Generate release CFF
and CodeMeta from the normalized tag, verify actual wheel and sdist metadata, and
exercise the installed CLI outside the checkout. The privileged publication job
keeps its dependency-free source and complete artifact checks. No historical tag
or release asset is rewritten by this migration.

Ordinary build workflows fetch complete history. Two workflows are retained
verbatim in the r10 protocol lock; supported SCM shallow-clone deepening supplies
their build metadata instead. This is explicit build-time Git network access,
bounded by the pinned SCM implementation, and fetch failure is fatal. Release
preflight still requires complete clean history before dependency installation.
Locked installs must not rewrite the lock when commits or tags change.

**Evidence:** [version contract and qualification](python-versioning.md),
`scripts/qualify_python_version.py`, `scripts/check_release_inputs.py`, the actual
installed-wheel check and the final local and hosted receiving records.

## D061 — Keep operational logging outside the frozen benchmark CLI

**Date:** 16 December 2026. **Authority:** the owner's continued implementation
and review request, under the existing T20 structured-logging obligation.

The installed console entry point uses a separate application that reuses the
frozen command callbacks. Preserve the original CLI bytes and module invocation.
Logging is opt-in and keeps workload stdout intact. Emit an allow-listed lifecycle
schema containing UTC time, severity, event, component, random run identifier,
registered command, duration and bounded exit status. Do not record command
arguments, prompts, response payloads, paths, credentials or exception text.

Use the standard logging facade without modifying root handlers. Private POSIX
storage validates owned regular files and lifecycle pairs, excludes links and
unmanaged entries, and applies explicit count/age retention. Summary and retention
commands consume the actual stored format. Retention previews are read-only;
deletion requires their explicit apply option. Interrupted storage is not claimed
as a durable audit journal, and local fixtures do not establish sustained
maintenance or operational retention acceptance.

**Evidence:** [CLI event logging](cli-event-logging.md), application-boundary,
privacy, retention and process-exit tests, and the final review/receiving records.

## D062 — Upgrade the exposed bootstrap dependency and retain the frozen-workflow issue

**Date:** 16 December 2026. **Authority:** the owner's continuing hardening
request. This follow-up supersedes D063's original choice to retain uv 0.11.8 for current
unfrozen installation paths, while preserving the original observations.

The explicit hash-locked tool dependency made two existing uv advisories visible
to GitHub dependency review. Upgrade unfrozen installers and both resolver image
stages to independently verified uv 0.13.15. Keep project dependency locks and
scientific inputs unchanged; require exact export comparisons, independent
review and new execution evidence. Do not suppress the advisories or count
earlier successful uv 0.11.8 runs as qualification of the replacement.

The local CPU canary and model-qualification workflow files are frozen r10 study
inputs. Both remain active and execute the affected installer before their later
guards. Preserving their bytes does not establish safety. Automatic approval
review declined the proposed workflow-state hold without explicit authority to
stop those named runs; no disabling action or indirect substitute was applied.
Retain that unresolved exposure and the concrete approval scope separately from
the completed unfrozen remediation. A future authorized hold and governed
protocol renewal need their own observed execution identities.

**Evidence and restoration proposal:**
[bootstrap advisory remediation](bootstrap-security-remediation-2026-12-16.md).
No scientific phase, benchmark acceptance, release, advisory waiver or additional
human approving-review requirement is introduced by this engineering decision.

Receiving PR #257 at `b30a18dc31a05bee28e71a00d177d3c384683f66` changes
package version authority and its three project locks under that separately
reviewed work. Preserve those received bytes in this integration and qualify
the combined source anew; the earlier unchanged-lock comparisons retain their
original pre-reconciliation scope.

<a id="d060--verify-bootstrap-bytes-and-retain-replayable-assurance-failures"></a>

## D063 — Verify bootstrap bytes and retain replayable assurance failures

Initially published as D060 in PR #256. Reindexed after receiving PR #257, which
uses D060 for versioning and D061 for logging. The original source-bound
observations retain their historical identifiers; D062 supersedes the bootstrap
version choice below.

**Date:** 16 December 2026. **Authority:** the owner's continuing repository
hardening request, including fuzzing and mutation analysis.

Extend the existing standards installation in two bounded work packages. T12/T20
owns installer and adapter integrity; T17 owns synthetic fuzz reproduction and
consequential mutation-survivor assertions. The current ZIP-directory repair is
separate work. Preserve the dependency versions, full native mutation target
selection, frozen benchmark contracts and all scientific acceptance gates.

Use a reviewed wheel-hash allowlist for the existing uv bootstrap version and
reject source distributions or unlisted bytes. Local setup must consume the
reviewed project lock rather than fall back to an unbounded dependency resolver.
Pin the remaining adapter container inputs and qualify the actual container in
CI. A pinned image does not itself prove that its application starts or preserves
the intended fixture behavior.

Two installer commands are themselves locked study inputs: the local CPU canary
and model-qualification workflows. Their upgrade is held for a governed protocol
renewal. Preserve their exact bytes, bind the two named exceptions to the current
study lock, and apply hash enforcement to the other 22 workflow installers. A
generic exception must not silently admit new unhashed installation paths.

Retain exact synthetic fuzz failures with their target-source identities and
provide bounded deterministic reduction and replay. A failed original input
remains a failure even when reduction exhausts its budget or cannot reproduce
it. Record Python-level coverage separately from native edge instrumentation;
this work does not claim an evolving corpus or OSS-Fuzz integration.

Select mutation follow-ups from actual archived native survivors. Require a
passing baseline, verified mutated imports and witnessed behavioral assertions.
Keep equivalent outcomes and the original full-campaign denominator visible;
a targeted recheck is not a replacement full mutation score. Review provider
credential redaction using synthetic credentials and exact payload-preservation
assertions.

The implementation and receiving evidence will be linked from
[repository standards](repository-standards.md). Engineering qualification does
not authorize a release, accept a FAIR assessment, advance a Conductor phase or
close sustained-operation requirements.

## D064 — Retain harness evidence before coverage postprocessing

**Date:** 16 December 2026. **Authority:** the continuing repository-hardening
request. **Owner:** T20 engineering evidence integrity.

Independent inspection of the
[receiving Python job](https://github.com/edithatogo/pelican-bench/actions/runs/49703542820/job/153106480621)
found that Codecov regenerated `coverage.xml` after `HARNESS_OK`. Its line and
branch totals agree with the harness, but the uploaded XML no longer matches the
digest recorded by the repository-verification receipt. Preserve that observed
mismatch and the original artifact; do not rewrite the receipt to accept it.

Upload the existing CI evidence artifact immediately after the harness and
before Codecov. Keep its complete paths, immutable action pin and `always()`
condition. Keep Codecov's failure gate and all test/coverage thresholds unchanged.
The resulting artifact must contain the original receipt-bound XML even if later
coverage publication regenerates its working copy. Qualification requires an
actual hosted run and comparison of every embedded artifact digest, followed by
the same check on receiving main. This step-order repair changes no scientific
input, lockfile, score, phase status, workflow hold or release authority.

## D065 — Prepare resolver bootstrap updates as one reviewed proposal

**Date:** 16 December 2026. **Authority:** the owner's continuing implementation,
PR review, protected merge and cleanup request. **Owner:** T20 maintenance.

Renovate's observed dependency dashboard detects both resolver containers but
omits the hash-locked Python bootstrap because `pip_requirements` is not enabled.
Enable that manager only for `tooling/uv-bootstrap-requirements.txt`; its default
file matching would otherwise include historical evidence snapshots. Group the
PyPI and container candidates for review and keep their automatic merge disabled.
The existing narrow quality-tool automerge policy remains unchanged. Preserve the
boolean dependency-dashboard setting accepted by the hosted validator pinned to
Renovate 44.166.0. Its first PR #260 run rejected the newer object representation
even though a local 45.34.3 validator accepted it; validation evidence must name
the deployed tool version.

Use an offline proposal helper to validate version-specific PyPI wheel metadata,
the named Linux/amd64 container manifest and its configuration digest. Prepare
the wheel allowlist, source inventory, both resolver image references, deployment
version guard and container provenance together. Bind every proposed file to its
original bytes. A proposal writes a patch and receipt outside the checkout; it
does not install software, modify tracked files, publish a branch or approve its
own evidence. Source authenticity must come from separately retained official
retrieval and independent review, not from a filename or a self-asserted URL.

The repository contract rejects incomplete updates and changed wheel inventories.
Synthetic negative cases must cover malformed or substituted metadata, missing
hashes, mismatched image/configuration identities, unsafe input paths and source
drift. Preserve all project dependency locks and all 61 r10 frozen inputs.

Qualification of this engineering path does not commission the hosted updater,
resolve current leaf/npm vulnerability intake, disable Dependabot, approve either
frozen workflow hold, renew a protocol or advance a scientific phase. The existing
dependency-writer acceptance row remains open. Follow
[the bootstrap update procedure](bootstrap-updates.md).

## D066 — Qualify bounded local test feedback without changing acceptance

- **Date:** 2026-12-16
- **Context:** Issue #168 requests measured acceleration and optional tool trials.
  The full suite, existing profiler, deterministic transports and clock inputs
  already cover their respective acceptance needs.
- **Decision:** Add one optional testmon dependency group and a serial four-file profile with
  conservative invalidation, explicit counts and source-bound receipts. Retain
  ordinary pytest as the baseline and full CI as the acceptance gate. Evaluate
  additional tools in disposable environments. Strengthen the existing audit to
  include the new optional dependency; do not add another dependency writer.
- **Controls:** Invalidate on any failed/interrupted run, including baseline;
  distinguish zero selection from a pass; preserve exact-size boundary regressions
  found by the optional mutation trial. No cloud selector or model credentials.
- **Compatibility:** Engineering feedback only. Normative source, frozen inputs,
  release permissions, phase states and scientific promotion criteria are unchanged.
- **Evidence:** [Profile and execution boundaries](test-feedback.md);
  `scripts/local_test_feedback.py`; `tests/unit/test_local_test_feedback.py`;
  `tests/unit/test_svg_namespace_audit.py`. Local measurements and hosted receiving
  outcomes must be recorded before completion is claimed.

## D067 — Adopt local accessibility guidance and correct FAIR version discovery

**Date:** 16 December 2026. **Authority:** the owner's continuing repository
implementation, review, protected merge and cleanup request. **Owner:** T20.

Advance only the independently pinned community action to the first received
accessibility control, `fa66ebd53c18d3272e21f7f3481c1dafac09d3d3`.
Its action entrypoint, transport helper and locked parser requirements retain
their existing bytes. Review the changed auditor, profiles, schemas and tests;
run their existing negative cases and the actual consumer gate.

Add local guidance for documentation, CLI, reports and experimental interfaces.
State unassessed surfaces, reporting routes and ownership without claiming WCAG
conformance or participant acceptance. Preserve the separate research protocol,
scientific gates and frozen study inputs.

Correct the FAIR action's version comment to the actual upstream tag `0.2.1`,
which resolves to the already pinned commit. The executable source is unchanged.
Separate successful tag lookup from an observed hosted updater refresh.

The maintenance pin, permissions, dependency locks, release authority and frozen
workflow holds are unchanged. Qualification requires independent review, the
full harness, protected checks and actual receiving observations. See
[the adoption record](repository-standards.md#community-accessibility-follow-on--16-december-2026)
and [accessibility guidance](../ACCESSIBILITY.md).

## D068 — Qualify native mutation outcomes with test-call witnesses

**Date:** 16 December 2026. **Authority:** the owner's continuing implementation,
review, protected merge and cleanup request. **Owner:** T17, with T20 reception.

Add a separate bounded diagnostic around the pinned mutmut 3.7.0 pytest boundary.
Keep every original native exit and ledger entry. A qualified outcome needs a
passing baseline, verified generated module and function code, bound test inputs
and a witnessed test call. Collection, setup, teardown and post-session cleanup
failures remain unsuccessful qualification outcomes; an exit of one alone does
not establish that an assertion detected the mutation.

Use the three previously discrepant native keys as the default selection, with
fresh workspaces, serial children, at most three repetitions and a 900-second
execution budget. Preserve the runtime type-string no-op as a control. Add direct
assertions for exact task/seed forwarding and the returned HTTP-status metadata
key. These test changes do not alter the production adapter implementation.

Qualify genuine native controls for a behavior-changing fault, a runtime no-op
and an injected cleanup failure. Independently review the runner and workflow,
then require actual final-source replay, the full harness, protected checks and
receiving-main observations. Add the diagnostic inputs to the existing full
mutation qualification trigger; preserve its complete targets, commands and
120-minute bound. The separate diagnostic does not replace that campaign.

The new witness cannot recover missing historical per-mutant failure evidence
or establish a cause for previous same-tree differences. Historical denominators,
all 61 frozen inputs, scoring, T17/T20 phase states and scientific promotion
requirements retain their existing scope. See [the replay contract](native-mutation-replay.md)
and [mutation evidence guidance](quality-engineering.md#mutation-evidence-and-remaining-sensitivity).
## D069 — Share the PR observer through repository standards

**Date:** 20 December 2026. **Authority:** the owner's request to make the
repository-standards maintenance setup faster to deploy across repositories.
**Owner:** T20, with the existing central F03 adoption work package.

Move the maintained PR observer and its behavioral tests to the shared producer.
Keep a generated configuration and thin reusable-workflow caller in PelicanBench.
The central enrollment binds the repository's numeric identity, default branch,
native check names, Conductor track, work limits and preservation requirements.
Bind both observer calls and the conflict caller to the same reviewed immutable
producer revision. The shared workflow reads consumer configuration as data and
executes only the pinned producer implementation.

Use the existing central adoption command's `pr-observer` component for planning,
rendering, drift checks and receiving receipts. Rendering creates a fresh proposal
directory; it does not overwrite a checkout, change settings or activate a writer.
Keep the existing Renovate restrictions, native product workflows, merge rules
and scientific acceptance requirements. An observation receipt establishes only
the deployed observer's execution; it does not replace native check evidence.

The independent migration review found exact agreement with generated files and
passed all eight local configuration guards. The central suite retains the
observer's behavioral contracts, including six real-collector fairness cases.
Full native harness, final producer identity, protected PR checks and receiving
execution must be recorded separately before the migration is accepted.

Reserve D068 for the existing native-mutation work in PR #264. This work neither
receives that proposal nor changes its production or test paths. See the
[maintenance runbook](repository-maintenance.md) and the
[central implementation](https://github.com/edithatogo/repository-standards/pull/626).
