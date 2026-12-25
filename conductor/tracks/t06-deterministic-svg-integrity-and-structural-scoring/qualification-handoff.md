# T06 qualification handoff

Prepared 20 December 2026 (Australia/Brisbane) against received main
[`06713ef8a630492d5d27075365a7b7fec863acd3`](https://github.com/edithatogo/pelican-bench/commit/06713ef8a630492d5d27075365a7b7fec863acd3).
This document prepares the remaining acceptance work. It records no new human
observations, independent scorer study, prospective compatibility result or
normative promotion. T06 remains **P2 partial, P3 planned, E2**.

## Received evidence and scope

The [track plan](plan.md), [metadata](metadata.json) and
[measurement-validity blocker](../../release-blockers.json) distinguish completed
engineering controls from outstanding validity evidence. RB-01-C1 covers the
render/semantic evidence boundary; RB-01-C2 covers the five normative metamorphic
checks and canonical fixture renderer bridge. Human calibration (C3) and the
independent scorer challenge (C4) remain open.

The [namespace comparison](../../../benchmark/evidence/all-tracks-2026-12-15/t06/namespace-compatibility-final.json)
retains 13 public SVGs and eight synthetic cases. Eleven public SVGs passed the
source gate, with no additional namespace rejection; five source-accepted
synthetic cases would gain a rejection. These are development comparisons, not
held-out validity estimates. The motivating public canary and original receipts
retain their original outcomes.

The [current renderer receipt](../../../benchmark/toolchains/renderer-current.json)
records two public fixture comparisons and an Inkscape bridge. Its source,
dependency and runtime bindings determine where it applies. It does not establish
broader font/feature compatibility or independent empirical reproduction.

The normative scorer remains `svg-multilayer/0.2.0`. Keep its source, rubric,
protocol locks, source fixtures and historical outputs unchanged. The
[namespace diagnostic](../../../docs/svg-namespace-candidate.md) remains advisory;
passing it cannot grant source admission, judge eligibility or semantic credit.

### Geometry and resource limits retained

The source inspector provides bounded-profile diagnostics, not complete SVG
geometry conformance. Its circle/ellipse viewport bounds transform two opposite
points; general rotations and shears need a separate compatibility decision.
Changing those bounds can alter visible/hidden counts and the normative
vector-quality dimension. The new translation/scale/matrix checks cover only
their declared benign examples. Paths and text do not receive exact source
viewport bounds, and wheel candidates cannot establish vehicle semantics.

The path-budget check establishes inclusive cumulative accounting for two short
paths. It does not establish worst-case time, memory or sustained performance.
T17's existing qualification and declared P3 budgets remain the route for those
claims; no additional parser or fuzzing framework is introduced here.

## Engineering replay available now

Use the approved locked environment and the repository's existing commands from
the repository root. Each attempt needs a fresh output path and retained logs;
the examples below are commands to execute, not execution receipts. Read the
[native prerequisites](../../../docs/getting-started.md) first.

```bash
uv run --locked --extra dev python scripts/verify_svg_namespace_compatibility.py \
  --output artifacts/t06-namespace-review.json

uv run --locked --extra dev python scripts/qualify_renderer_toolchain.py \
  --output artifacts/t06-renderer-review.json

uv run --locked --extra dev pelicanbench scorer-challenges \
  --source benchmark/fixtures/svg/pelican-bicycle-valid.svg \
  --output artifacts/t06-scorer-review.json

uv run --locked --extra dev bash scripts/harness.sh
```

The namespace runner admits only its existing
[hashed plan](../../../benchmark/qualification/t06-namespace-compatibility-plan.json),
six source/protocol bindings and enumerated public inputs. A drift refusal is a
failed prerequisite, not permission to refresh expected hashes or broaden its
scope. The renderer command's explicit output preserves the current and
historical receipts. Missing Inkscape or other required native tooling is recorded
as unavailable; a mock or skipped comparison cannot supply that evidence.

Retain the tested commit and tree, dirty-file identities where applicable,
commands, exit statuses, complete test counts, skips, logs, input/output digests
and actual runtime versions. Compare the frozen protocol inventory before and
after execution. A local review or harness pass remains separate from protected
PR checks and receiving-main execution. The integrator owns those receiving steps.

## Prospective compatibility acceptance

**Owner:** the benchmark steward and T06 issue assignee `edithatogo` decide the
intended compatibility population and any normative promotion. A prospective
input custodian and independent compatibility reviewer have not been named in the
current T06 record. Their appointments, admitted inputs and prespecified numerical
tolerances remain required before this study can claim prospective acceptance.

Reuse `inspect_svg`, `render_svg`, `audit_svg_namespaces`, `compare_renderers` and
the existing scorecard contracts. The current namespace CLI is a retrospective
replay; this handoff does not claim it accepts a new prospective inventory.

Before observing candidate outcomes, retain a reviewed study record containing:

- The exact old and candidate commits, scorer/rubric/protocol versions, renderer
  identities and dependency locks. State whether only namespace admission or a
  score-affecting change is being considered.
- The complete input inventory: artifact/task identity, original bytes and length,
  SHA-256, source/revision, rights-ledger decision, selection rule, applicable SVG
  profile and prior exposure to developers/reviewers. Keep source families grouped
  when separating development and prospective material.
- The admitted feature/namespace strata, sampling frame, exclusions, missingness,
  comparison tolerances, error denominators and decision rule. These values are
  not established by the thirteen-file retrospective sample. The steward must
  settle them prospectively rather than select them after seeing discrepancies.
- A contamination statement excluding the motivating canary, current fixtures and
  their derivatives from independent validation. Sealed, retired, repair-study
  and participant inputs are not authorized by this packet.

Retain one paired record per admitted input, including rejections and failed
renders: original input hash, old admission result and reason, candidate diagnostic
and completeness, canonical render identity or error, bridge-render diagnostics
where supported, and any change in eligibility. For a future score-affecting
proposal, also retain every dimension and critical gate under both versions,
with task/render-bound assessments and missing assessments explicit. Do not award
semantic scores from source labels, coarse geometry or a fixture assessor.

**Decision:** the reviewer accounts for the complete input denominator and every
discrepancy. Missing namespaces and foreign extensions that the current renderer
accepts are explicit compatibility changes, not automatic corrections. Failure of
an admission condition or missing outcome prevents acceptance for that scope.
Broader tolerance/rank/human-alignment claims require the prespecified study and
the evidence relevant to that claim. An accepted diagnostic study alone does not
authorize its use as a normative gate.

## Independent scorer review

**Owner:** T17 ([#117](https://github.com/edithatogo/pelican-bench/issues/117)) owns
the independent challenge; T06 supplies the source/render/score package. The
steward must name a reviewer who did not author the scorer changes and record
their prior exposure, environment and declared scope. No such completed
independent study is supplied here.

Provide the unchanged [scorer card](../../../docs/scorer-card.md),
[source/render/semantic contract](../../../docs/source-render-semantic-contract.md),
existing [challenge protocol](../../../docs/scorer-challenge.md), known-regression
register, exact input manifest and actual engineering receipts. Reuse the
existing [submission fields](../../../.github/ISSUE_TEMPLATE/scorer-challenge.yml)
for source/task/scorer identity, artifact and score, observed mismatch and expected
comparison. Retain original reports, including negative and inconclusive results.

For the semantic/structural comparison, use permitted public or separately admitted
safe artifacts and declare the complete reviewed set before scoring. Review
source diagnostics, visible geometry, semantic dimensions and critical gates
separately. Record failures, abstentions, disagreement, judge/model revisions and
whether any judgement came from a fixture. Attribute each finding to its actual
tested version and retain an independent review of its resolution.

The five built-in metamorphic checks and a second agent's source review establish
bounded engineering evidence. They cannot replace the independent study required
by RB-01-C4. T17 retains ownership of security qualification and the existing
fuzz/mutation/OCR programmes; this packet adds no such campaign. Follow the
repository's existing private reporting route for material unsuitable for a public
scorer report. Contacting reviewers or publishing submissions needs separate
authorization; neither is performed here.

## Human-calibration evidence package

**Owner:** T07 ([#53](https://github.com/edithatogo/pelican-bench/issues/53)) owns
the study and calibration analysis, with participant/platform acceptance in T26
and T27. The benchmark steward's
[scoped determination](../../../docs/participant-governance-determination-2026-08-23.yaml)
already exists. It binds the unchanged protocol; material changes require a new
determination. The production operator, panel allocation, recruitment channel,
study contact, retention/withdrawal arrangements and approved private collection
environment are not established by T06's fixture evidence.

Use the existing [preparation and return-validation workflow](../../../docs/human-calibration-preparation.md),
[study specification](../../../benchmark/human-calibration/study-spec.json) and
[operations policy](../../../benchmark/human-calibration/operations-policy.json).
The 96-artifact target and historical workload are planning assumptions. Retain
the actual generated assignments, shortfalls and effective sample-size limitations.

T06's input handoff must bind each candidate to its canonical PNG, task, model
revision, observed automatic scores and judge disagreement, plus rights and source
provenance. Missing disagreement is not zero. The artifact manifest must cover
the candidate set exactly with paths, hashes, lengths and consistent task prompts.
Do not substitute synthetic responses or fixture assessments for missing data.

When the responsible operator has admitted these inputs and has existing approved
key custody, `plan-human-calibration-study` creates the new blinded/restricted
bundle. Preserve its returned manifest hash independently. This session creates
no blinding key or credentials and authorizes no collection. Before recruitment,
the owner must demonstrate the existing production requirements for identity,
invitation delivery, accessible consent/withdrawal, private storage and recovery.

Participants receive canonical images and opaque assignments. Models, automatic
scores, duplicate relationships and research mappings remain restricted. For a
rater/task, lock all original and repeated blind responses before prompt
disclosure; pairwise stages require their linked criterion responses. A browser
that merely hides already-delivered mappings does not establish blinding.

The operator returns immutable stage responses and consent/receipt identities to
`validate-human-calibration-returns`, using the independently retained bundle hash.
A valid partial return remains incomplete. Hash validation establishes integrity
against the bundle, not real participation, consent comprehension or production
stage locking.

For analysis, T07 must join validated responses to the restricted task labels,
duplicate relationships and observed automatic-judge probabilities through exact
assignment/artifact/task identities. Preserve this mapping and its provenance
without exposing it to raters. `analyse-human-calibration-jsonl` uses supplied
`expected_animal`, `expected_mobile_object`, `expected_relation` and
`duplicate_group_id`; absent reference labels currently yield zero-valued summary
accuracy/Brier fields. Those defaults are not observed calibration results.
Its recognition Brier summarises participant confidence against scene recognition;
it does not by itself measure automatic-judge calibration.

Use the existing adjudication and stopping commands on the qualified analysis
layer, retaining all original observations and analyses with/without adjudication.
Read `ready_to_stop` and every named gate in the stopping report: process exit zero
alone does not mean that stopping is permitted. The frozen policy requires stage
minimums, invalid-response bounds, recognition Brier, nominal agreement and repeat
consistency. Missing mappings or metrics remain unmet evidence. Automatic-judge
calibration and the prespecified task/rater/panel uncertainty analysis still need
their own observed results before RB-01-C3 or RB-03 can close.

## Promotion, migration and remaining ownership

Use only existing approved local environments or free public runners for admitted
public engineering material. Restricted mappings, participant records and secrets
remain in approved private storage. This handoff permits no new spend, model call,
credential, permission, public release or normative amendment.

Under the [release policy](../../../docs/release-policy.md), changing admission,
rendering, questions, thresholds, dimensions or weights needs a compatibility
decision. The steward must approve the proposed scope, bridge evidence, version,
protocol amendment, rollback conditions and release notes before promotion. Keep
old and new results paired under distinct versions; never overwrite or relabel
historical outcomes. An unsuccessful candidate remains advisory. A subsequent
rollback restores the prior approved implementation/version for future execution
while preserving every intervening artifact and decision.

| Unmet acceptance | Responsible owner and next action | Required return evidence |
| --- | --- | --- |
| Prospective compatibility | Steward/T06: name custodian/reviewer and approve scope, inventory and tolerances before execution. | Complete source-bound paired results, contamination assessment, independent determination and any human promotion decision. |
| Independent scorer challenge, RB-01-C4 | Steward/T17: appoint independent reviewer and admit a bounded study. | Actual reviewed cases, complete outcomes, version-bound findings and independently reviewed resolutions. |
| Human and automatic-judge calibration, RB-01-C3/RB-03 | T07 with T26/T27 operators: qualify collection, recruit under the existing scope and execute the frozen study. | Validated real responses, blinding/consent evidence, complete denominators, calibration/reliability/uncertainty results and adjudication sensitivity. |
| P3 budgets and sustained operation | T06/T17/T20: identify actual supported environment and operational owner; qualify existing controls against declared budgets. | Observed resource/performance and security/supply-chain evidence, incident/recovery exercise, migration record and sustained operating evidence. |
| Engineering reception | Designated integrator: review this focused PR and inspect its actual required checks and receiving-main results. | Exact-head review, complete required gates and receiving receipt; no automatic scientific status promotion. |

P2/P3 and the parent [#45](https://github.com/edithatogo/pelican-bench/issues/45)
remain open until their actual criteria pass. Update only evidence supported by
the returned observations; preparation, local tests and hosted CI do not supply
human, prospective or independent scientific observations.
