# Blinded replicate reassessment

Replicate expansion uses complete model-blinded initial-wave observations and the
smallest permitted replicate option whose worst-case recalculated minimum detectable
effect (MDE) meets the existing target. If none meets the target, the largest permitted
option is reported with `target_met: false`. The original wave and its analysis remain
mandatory. This operation recommends a wave; it does not launch generation, change
task selection or authorize unblinding.

## Required inputs

Each row contains exactly three fields:

```json
{
  "cluster_id": "cluster:0000000000000000000000000000000000000000000000000000000000000001",
  "replicate": 1,
  "outcome": 0
}
```

`cluster_id` is an opaque SHA-256-shaped identifier for a model-task condition, created
by the approved blinding process. It must not encode or reveal a model identity.
`replicate` is a one-based original-wave index. `outcome` must be binary; generation
failures remain zero outcomes. The row reader rejects model aliases, provider names,
comparative estimates, free text and all other fields. Missing observations, duplicate
cluster/replicate pairs, unexpected clusters and non-binary values are rejected.

The execution policy combines the reviewed values from
`benchmark/design/assumptions.json` with an opaque expected roster:

- `replicates` or `current_replicates`: the original count, at least two;
- `core_models`: the number of models in the complete core cohort;
- `expected_cluster_ids`: every model-task condition, without model labels;
- `confidence`, `power`, and `maximum_desired_mde`;
- `blinded_reassessment.enabled: true`, `task_set_change: false`, and the existing
  `permitted_options` including the original replicate count;
- optional `seed` (default `20260803`) and `bootstrap_iterations` (default `2000`).

The roster must contain exactly `core_models * tasks_per_model` distinct opaque IDs.
Every expected condition must contain exactly the original replicates. Counts alone
cannot establish that the roster represents the correct cohort: its origin and the
continued absence of identity access require an independently reviewed blinding process.
No incomplete or summary-only input becomes `decision-ready`.

The old `benchmark/design/replicate-reassessment.json` contains only current and target
counts. Its fixture contains model aliases and two summary variances. They cannot
support this operation and now fail validation. Historical policy and evidence files
remain unchanged; the new output schema is `2.0.0`. A versioned execution policy and
study-freeze review are required before live use.

## Estimator and decision

The implementation pools all complete conditions. It calculates the marginal binary
variance `p * (1-p)` and the balanced one-way ANOVA intraclass correlation:

`ICC = (MS_between - MS_within) / (MS_between + (r-1) * MS_within)`.

This is the one-way ICC formulation documented by the
[psych package](https://personality-project.org/r/psych/help/ICC.html). Negative
estimates are constrained to zero for the design-effect calculation; the upper limit
is one. All-identical outcomes have unidentified variance/correlation and are rejected.

The uncertainty calculation resamples complete task-condition clusters with replacement,
preserving their replicate observations. It uses marginal percentile bootstrap
intervals with a Bonferroni tail allocation for ICC and binary variance. The larger of
the observed estimate and bootstrap upper endpoint is used for each nuisance parameter.
A degenerate bootstrap resample receives the conservative ICC ceiling instead of being
dropped. The general percentile procedure and its limitations are described in the
[SciPy bootstrap documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.bootstrap.html);
this implementation uses NumPy and does not require SciPy.

For each permitted replicate count, existing `design_assurance` functions calculate
effective sample size from the ICC upper bound and the normal-approximation two-group
MDE from the binary-variance upper bound. The target is applied to full-precision values.
The report includes the measured estimates, bounds, option table and residual limitation.
Bootstrap confidence levels are approximate; the tail allocation does not establish
exact finite-sample coverage.

The input commitment binds sorted observations and task count, and a separate commitment
binds the policy. Row order cannot change the estimates or decision. The proposed wave
binds both commitments, the original count, new replicate indices and additional cell
count. No previous replicate is relabelled or replaced. Exact numerical replay requires
the recorded NumPy environment.

The runtime report records `evidence_level: E2` and
`empirical_release_claim_permitted: false`; a computable decision does not promote
the study's empirical evidence or release authority.

## Validation and limitations

The task-condition approximation does not separately model shared semantic scenarios,
paired prompt formulations, model-specific effects or the full final hierarchical
estimator. Pooling heterogeneous model-task conditions can affect the ICC estimate.
These limits must be assessed before a normative study decision; repository checks
provide E2 synthetic evidence and do not establish empirical adequacy.

The implementation bounds the initial data at one million observations and bootstrap
work at 20 million cluster draws. It rejects non-finite settings, truthy strings,
fractional counts, conflicting replicate options and invalid wave denominators.

`tests/integration/test_blinded_reassessment.py` checks a hand-calculated ICC of `7/16`,
independent MDE calculations, different observation-driven decisions, full-dependence
limits, row-order invariance, input/policy binding, incomplete or identifying input
rejection and preservation of the initial wave.
