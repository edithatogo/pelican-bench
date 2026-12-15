# Human-calibration preparation and return validation

**Implementation status: 15 December 2026.** This is a local preparation and
integrity-checking workflow for the existing SVG study. It creates no participant
responses and does not operate a participant-facing service.

## Governed scope and historical status

The [steward determination](participant-governance-determination-2026-08-23.yaml)
already records the scoped exemption. It binds
[`human-evaluation-protocol.md`](human-evaluation-protocol.md) at SHA-256
`b1d666083e925f105f4c59cf0516b1fa00ecf80a2a9dbe1dc8d74ee4cec6f6be`.
Those protocol bytes and the original determination remain unchanged.

The protocol's closing statement that participant governance is still open is
historical: the scoped determination is recorded. Its stated 1,987 assignments and
32.3 rater-hours are historical planning assumptions, not counts verified for a
current artifact set. Use the newly generated study plan for counts and explicit
shortfalls. The target of 96 artifacts is a planning target, not an empirical
precision or power guarantee.

The reference Gradio interface has no approved production store, authenticated
assignment service or durable consent process. Recruitment, operational
accessibility, consent execution and observed ratings remain open. Material study
changes still require a new determination. The cycling and video experiment has
its own scope; this bundle does not authorize collection for it.

## Inputs and deterministic preparation

Supply explicit candidate records, the unchanged study specification, and an
artifact manifest resolving every candidate to an available canonical PNG. Each
manifest entry binds artifact and task identity, workspace-relative file path,
byte length and SHA-256. Selection needs observed automatic scores and judge
disagreement; missing disagreement is not silently replaced by zero.

The planner uses the existing stratified sampler and within-task, cross-model
pair generator. Panel eligibility and ordered stages come from the study
specification. Repeated assignments retain their restricted links so the approved
collection system can send them to the same pseudonymous rater without revealing
the duplicate designation. Input order must not change the selected assignments.

Rater slots are scoped to a panel, task and replicate. They do not fix the total
panel population at the number of ratings per artifact. An operator may assign one
person to several different tasks, but that person cannot occupy two rating slots
for the same panel/task. The actual panel size and allocation remain operator
decisions before collection.

The blinding key is supplied through an environment variable and retained outside
the exchange bundle. It is used for opaque presentation identities; it is not a
participant identifier or a replacement for the collection system's separate
salted rater identity. A prepared exchange cannot authenticate a participant.

## Keep presentation and research mappings separate

The blind presentation includes only opaque assignments and canonical images.
Model names, task semantics, automatic scores, duplicate relationships and the
prompt belong in restricted materials. The production platform must disclose a
prompt only after all original and repeated blind responses for that rater and
task are durably locked. This prevents an earlier model's image or a repeat from
revealing the expected task before another blind answer. Pairwise comparisons
require the linked criterion responses. A repeat's blind response follows the
original blind response and precedes prompt disclosure.
Client-side hiding is insufficient because the participant could inspect data
already sent to their browser.

The bundle contains assignments, the exact study specification, a derived plan,
artifact bindings, a data dictionary, response schema, participant-information
template and production checklist. Templates have unresolved operator fields for
the actual collection platform, study contact, compensation, retention and
withdrawal arrangements. Their existence is not approval of those arrangements.

## Commands and input fields

Configure a dedicated `PB_STUDY_BLINDING_KEY` of at least 32 bytes through the local
environment and retain it separately for reproducibility. Then prepare a new bundle:

```bash
pelicanbench plan-human-calibration-study \
  --candidates candidates.jsonl \
  --artifact-manifest artifacts.json \
  --artifact-root retained-renders \
  --study-id svg-calibration-preparation-01 \
  --consent-version reviewed-consent-v1 \
  --output artifacts/human-study-preparation
```

Each candidate supplies `artifact_id`, `task_id`, `scenario_id`, `model_id`,
`interface_stratum`, `animal_id`, `automatic_score`, `judge_disagreement` and `valid`.
Scores and disagreement must be finite numbers in [0,1]; validity is a boolean.
The artifact manifest is an object with `schema_version: "1.0.0"` and an `artifacts`
array. Each entry supplies `artifact_id`, `task_id`, `path`, `sha256`, `byte_length`,
`media_type: "image/png"` and the exact `prompt`. Entries for a task must agree on
its prompt and animal identity. The manifest covers exactly the candidate set.

The resolved artifact manifest is retained in `restricted/study-plan.json` rather
than emitted as an unfilled template. `blinded/assignments.csv` and its JSON
equivalent contain presentation aliases. `restricted/study-spec.json` preserves the
supplied specification, while `restricted/store-handoff.md` provides the production
checklist. The root `manifest.json` binds every output file. Retain the returned
`manifest_hash` independently of any file later returned by the collection platform.

```bash
pelicanbench validate-human-calibration-returns \
  --source returned-responses.jsonl \
  --bundle artifacts/human-study-preparation \
  --expected-manifest-hash "$PB_RETAINED_PREPARATION_HASH" \
  --output artifacts/human-return-validation.json
```

A return row contains only `assignment_id`, `artifact_id`, `panel`,
`consent_version`, `rater_hash`, `stage`, `response` and `receipt`. Stage-specific
fields are defined in the emitted response schema. A valid partial return reports
`complete: false` and its missing assignments. Invalid or mismatched inputs fail
without generating replacement responses.

## Return integrity

The return validator requires the independently retained preparation-manifest hash.
It verifies the bundle before accepting responses, checks the known assignment,
panel, artifact, stage and consent version, rejects duplicate records, and
recomputes response receipts in their permitted order. Linked stages and repeats
must use the same pseudonymous rater as required by their assignment.

Stage responses have explicit allowed fields and value types. Booleans and numeric
strings are not ratings; arbitrary nested contact fields cannot enter through an
extra response key. Permitted recognition and defect text remains task-response
text and still needs the study's privacy handling. A schema cannot establish that
free text contains no identifying content.

Hash and receipt checks establish integrity relative to the prepared bundle. They
do not prove that a person saw the page, that the platform enforced stage locking,
that the pseudonym was salted, or that consent was valid. The production handoff
must demonstrate those controls before collection. Preparation and test receipts
remain E2, with collection and empirical-release authority disabled.
