# T07 offline calibration analysis

This package joins the received collection exchange and statistical code. It
does not issue invitations, collect ratings, change benchmark scores or establish
empirical calibration. P2 remains partial and P3 remains planned until their
actual acceptance evidence is received.

## Ownership and current evidence

This continuation starts from main
06713ef8a630492d5d27075365a7b7fec863acd3. Issues #50 and #171 still require eligible
T07 observations and empirical results. No admitted T07 batch was located in the
inspected current track/issue evidence. The two T14 steward repair-rehearsal
observations are excluded because they belong to a different protocol.

Production hosting/private storage remain with T26/#236. Participant, native
assistive-technology and recruitment acceptance remain with T27/#242 and the
study steward. The received collection service is reused without modification.

## Smallest offline validation

From the locked Python 3.14 development environment:

~~~bash
uv run --locked --extra dev python -m pytest -q \
  tests/integration/test_calibration_analysis.py \
  tests/integration/test_calibration_effects.py \
  tests/integration/test_judge_drift.py \
  tests/integration/test_t07_analysis_runner.py
~~~

These checks reuse existing synthetic exchange/statistical fixtures. They provide
software evidence only. The unchanged full gate remains:

~~~bash
uv run --locked --extra dev bash scripts/harness.sh
~~~

The [verification receipt](evidence/verification-20261220.json) records 73 passing
combined regressions and a separate 73-test agent rerun. The initial local harness
was killed with exit 137. Its retry passed 2,798 tests and 11 subtests with
92.68% coverage and six explicit optional/live skips, then failed the unit
category rerun in the unchanged T15 SVG child-process cleanup test. Ten of eleven
categories passed; the integration category passed all 580 tests. Both full logs
and the category receipt are retained under evidence/. No HARNESS_OK was emitted.
The T15 test owner (#104, edithatogo) and designated integrator must resolve that
shared test race and
complete the unchanged full and hosted gates. Local passes do not establish
remote CI or receiving-main acceptance.

Adjacent draft PRs [T09 #282](https://github.com/edithatogo/pelican-bench/pull/282),
[T26 #281](https://github.com/edithatogo/pelican-bench/pull/281) and
[T27 #279](https://github.com/edithatogo/pelican-bench/pull/279) own statistical,
production and participant qualification respectively. They supply no admitted
T07 observations and have no file overlap with this package.

## Prepare an existing admitted batch

Keep real returns, participant text, pseudonym maps, approval records and
restricted exports in a private local directory. They must not enter this public
repository or public runners.

Retain the original preparation bundle and its manifest unchanged. Keep returned
JSONL in original append order. The existing validator checks response receipts,
rater ownership, stages, same-task blind prerequisites, repeats and pairwise
prerequisites before analysis.

Copy [analysis-plan.json](analysis-plan.json) into the private directory for
steward review and freeze. Material collection-protocol changes retain their
existing governance re-determination requirement. Admission for preliminary
analysis is separate from final empirical promotion.

The input manifest has this shape:

~~~json
{
  "schema_version": "pelicanbench.t07-input.v1",
  "evidence_context": "admitted-existing-observations",
  "decision": {
    "status": "approved-existing-observations-analysis",
    "reviewer": null,
    "reviewed_at": null
  },
  "protocol_sha256": null,
  "governance_sha256": null,
  "files": {}
}
~~~

Null values are deliberately unusable placeholders. The responsible steward
supplies the actual reviewer, timezone-qualified decision time, exact authority
hashes, and file inventory. Independently retain the approved manifest digest;
a newly calculated digest from unreviewed inputs is not admission.

Each file binding uses the existing CalibrationEvidenceFile fields: relative
path, prefixed sha256 digest, and exact bytes. Absolute paths, parent traversal,
symlinks, missing/changed files and files over 64 MB fail.

| File role | Format and purpose |
|---|---|
| preparation_manifest | Required original prepared bundle manifest.json |
| returns | Required original append-ordered exchange JSONL |
| panel | Required exact judge panel JSON |
| canaries | Required exact canary/ordering manifest JSON |
| analysis_plan | Required reviewed separately versioned plan JSON |
| judge_observations | Optional sensitivity-format JSONL with render_hash and question_set_hash |
| baseline_judges | Optional reference batch in the same format; requires current observations |
| atomic_outcomes | Optional explicit adjudicated binary labels |
| atomic_tasks | Optional exact BenchmarkTask JSONL records for those labels |
| artifact_contexts | Optional existing crossed-design metadata JSONL |

When baseline_judges is supplied, the manifest also requires a separate
baseline_protocol_sha256 field from that batch's retained protocol. The runner
compares it with the current protocol; it does not assign current authority to
the baseline. This field is rejected when no baseline batch is supplied.

Run locally with the independently retained approval digest:

~~~bash
uv run --locked --extra dev python scripts/analyse_t07_calibration.py \
  --manifest /private/t07-inputs/analysis-input.json \
  --expected-manifest-hash "$PB_APPROVED_T07_INPUT_HASH" \
  --output /private/t07-results/run-001
~~~

The directory must be new. The output directory uses mode 0700; the existing
atomic writer creates calibration-report.json with mode 0600. Inputs and
historical outputs are not overwritten. Existing-data mode is refused under
GitHub Actions. The complete unchanged repository protocol is verified.
Reports bind input, source, plan, protocol and runtime identities.

The program verifies recorded admission/integrity, not consent comprehension or
the substantive quality of a steward's decision. Existing governance retains
those responsibilities.

## Atomic outcomes and uncertainty

The existing human form supplies three ordinal ratings and defect text, not a
binary response to every atomic question. Neither a high rating nor absence of
defect text is converted into a positive atomic label.

Each atomic label has exactly task_id, artifact_id, question_id, render_hash,
question_set_hash, outcome (integer 0 or 1), and adjudication_id. The question
hash is content_hash of the dataclass dictionaries returned by the existing
questions_for_task on the exact admitted BenchmarkTask. The judge role is
prompt-aware-atomic and dimension is that atomic question_id.

Task, render and question bindings must agree. Duplicate or unknown labels fail.
Unmatched predictions and unused labels are counted. Brier estimates average
within tasks before whole-task resampling. The existing ten-bin ECE remains an
observation-weighted point estimate, with no interval claimed. One task cannot
supply task-resampling uncertainty.

Recognition statistics without adjudicated labels remain unavailable rather
than reporting a misleading zero Brier score.

## Rater, judge-family and task effects

Artifact context rows contain exactly artifact_id, task_id, model_id, animal,
mobile_object, interface_class, prompt_formulation, scenario_id, replicate,
task_panel, condition_id and wave_id. Task/model/scenario must match the prepared
design. Missing allocation metadata is not inferred from prompts.

Human ordinal outcomes come from validated returns; automatic outcomes come
from bound judge observations. Original/repeat occasions remain distinct. The
adapter separates assessment kind, outcome, panel, condition and wave, and calls
the existing CrossedObservation, CrossedSpecification and fit_crossed_scalable.
No new statistical engine or dependency is added.

The existing factor-level, rank, covariance-identifiability and resource limits
remain intact. One judge per family cannot support separate family and judge
effects within a role; those fits remain unavailable. Gaussian models of ordinal
ratings/probabilities are advisory. T09's independent estimator and interval
coverage qualification remain outstanding.

## Pairwise results, drift and privacy

Pairwise A/B orientation comes from the verified restricted map. Repeats do not
inflate primary summaries. Pairwise estimates and agreement remain separate by
panel and criterion. Disconnected comparison graphs have no global ranking.
Bradley-Terry values are regularised point estimates; separate intervals describe
pair preference, conditional on observed raters.

Rater pseudonyms and participant free text are omitted from aggregate output.
Opaque analytic labels do not establish anonymisation. Reports remain private
research material until a separate disclosure review.

Drift uses exact matched task/artifact/render/question/protocol identities.
Individual judges use their matched observations; family/panel contrasts require
complete panels in both batches and equal-family weights. Revisions are retained.
Missing overlap and one-task support remain unavailable.

Mean shifts can hide cancelling artifact changes and rank reversals.
Within-tolerance does not certify stable ordering/distributions, empirical
calibration or sustained operational performance. There is no automatic scorer
update or release promotion.

## Remaining acceptance

| Gate | Required evidence | Owner and next action |
|---|---|---|
| Existing T07 observations | Exact reviewed admission, executed consent/withdrawal and eligible ratings | Study steward; admit an eligible existing batch or use existing governance before collection |
| Atomic outcomes | Rubric-linked adjudicated binary labels on exact questions/renders | Study/adjudication owner |
| Crossed empirical inference | Supported allocation and independently qualified estimator/uncertainty | T07 analyst and T09 statistical owner |
| Production collection | Qualified service, private storage, credential delivery, recovery and erasure | T26/#236 |
| Participant/accessibility acceptance | Actual participant and native assistive-technology evidence | T27/#242 |
| P3 operational acceptance | Bridge/migration, resource/security/supply-chain, ownership and sustained drift evidence | T07/T20 owners |

Integration, branch pruning and archival remain with the designated integrator.
