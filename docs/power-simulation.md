# Power simulation

`simulate-design-power` performs a bounded Monte Carlo sensitivity analysis only when
the input specifies a data-generating design. It does not infer design assumptions from
the desired answer or treat simulation results as observed model performance.

## Historical input and compatibility

The retained `benchmark/design/power-simulation.json` contains only replicate options,
a seed and target power. Those fields cannot determine power. The historical snapshot
used a fixed function of replicate count and is retained as a historical artifact, not
as scientific acceptance evidence. Running that input now returns
`status: insufficient-design-assumptions`, `decision_eligible: false`, an empty scenario
list and `recommended_replicates: null`. The output schema is `2.0.0`.

The historical file, snapshot, study lock and amendments are unchanged. A reviewed
design specification and the normal study-freeze process are required before a result
can support a live study decision.

## Explicit simulation input

The following is an executable sensitivity example, not an amendment to the locked
benchmark design:

```json
{
  "replicate_options": [3, 5, 7],
  "seed": 20260803,
  "target_power": 0.8,
  "tasks_per_model": 64,
  "baseline_probability": 0.5,
  "effect_size": 0.15,
  "intraclass_correlation": 0.1,
  "failure_probability": 0.05,
  "simulations": 10000,
  "alpha": 0.05
}
```

The six fields from `tasks_per_model` through `simulations` are required. Probabilities
and effect sizes must be finite; both baseline and alternative success probabilities
must lie strictly between zero and one. Boolean and fractional counts are rejected.
There must be 20–10,000 tasks, 1,000–100,000 simulated studies, one to ten distinct
replicate options, and no option above 100 replicates. The product of simulated studies,
tasks and options cannot exceed 20 million. Sampling uses bounded batches.

## Statistical method

For each replicate option, the implementation simulates a null comparison and an
alternative comparison between two independent groups. Each task has an exchangeable
beta-binomial success process. For a probability `p` and correlation `rho` strictly
between zero and one, the beta parameters are `p * (1/rho - 1)` and
`(1-p) * (1/rho - 1)`. Zero correlation uses independent binomial trials; unit
correlation uses an all-or-none latent task outcome. Sampling uses NumPy's documented
[beta](https://numpy.org/doc/stable/reference/random/generated/numpy.random.Generator.beta.html)
and [binomial](https://numpy.org/doc/stable/reference/random/generated/numpy.random.Generator.binomial.html)
generators.

Generation failures are independent Bernoulli events under this sensitivity model.
They contribute zero outcomes and remain in the planned denominator. The specified
correlation describes the latent success process before failures; independently
retained failures can reduce the observed outcome correlation.

The comparison uses a two-sided normal test of the difference between average task
success fractions. Its standard error is estimated from between-task variation, so
replicates are not treated as independent tasks. Tests with zero estimated variance
are counted as underidentified and as non-rejections. The report gives power, null
rejection, Wilson Monte Carlo intervals, underidentified counts, retained failure counts,
the input commitment, method identifier and NumPy version.

A replicate option is eligible for a planning recommendation only if no simulated test
is underidentified and the lower Monte Carlo confidence bound on null rejection does
not exceed nominal alpha. It meets the target only if the lower power bound reaches
the target. The smallest eligible option is selected; if none qualifies, the
recommendation remains null. A passing null diagnostic does not establish exact test
size, and these Monte Carlo intervals describe simulation error rather than uncertainty
in the supplied design assumptions.

Every report, including a missing-assumptions refusal, records `evidence_level: E2`
and `empirical_release_claim_permitted: false`.

## Reproducibility and limits

The generator is explicitly PCG64; each option and hypothesis has a separate seed
stream. Reordering replicate options does not change simulated cells. Exact replay
requires the same numerical environment, consistent with
[NumPy's compatibility policy](https://numpy.org/doc/stable/reference/random/compatibility.html).

This two-group task-cluster approximation does not reproduce the final cross-classified
model, shared semantic scenarios, paired model effects, judge variation or human-rater
effects. Its conditional failure model is an assumption. All such limitations require
study-specific assessment before promotion. Synthetic validation remains E2 evidence.

`tests/test_power_simulation.py` checks a separately calculated large-sample power
reference, null behaviour, dependence sensitivity, retained failures, deterministic
replay, option-order invariance and input/work bounds. No test accepts the historical
fixed power numbers as a numerical oracle.
