# WP04: crossed-design power simulation — 22 December 2026

## Scope and design

This is a non-normative planning simulator. It deliberately does not fit REML,
estimate variance components, select a confirmatory method, call a provider,
or change the frozen three/five/seven-replicate reassessment rule. The old
independent beta-binomial simulator and its missing assumptions remain intact.
WP01 finite-sample and WP02 compatibility failures are retained.

The CLI uses WP03's load_frozen and assign functions to authenticate the five
existing design-input anchors and exact primary allocation projection. The
whole six-model, 32-scenario, two-prompt, 1,152-artifact design supplies role
workloads. A declared two-model contrast uses only the corresponding rows,
not fabricated outcomes or the other four models as independent replicates.
The initial three-replicate assignments remain unchanged. Four or more
replicates are represented solely by new advisory-extension identities
cycling the initial within-prompt assignment templates; no normative new
generation IDs or approved later-wave allocation are asserted.

Compare rotation, incumbent-preserving one-sixth overlap and the reserve-family
one-sixth overlap for each role separately. Five and seven replicates retain
all initial assignments. Preserve equal artifact weights within cells, equal
prompt, animal and object weights, equal family weights within each artifact
and equal evaluator weights within each artifact/family. Duplicate assignments,
missing factorial cells, mixed evaluator family identities, missing replicate
positions and unequal family sets reject. The optional native row-bound flag
is 8,192 rows per full role, not an assertion that a two-model subset
qualifies the six-model estimator.

The two illustrative contrasts compare the explicitly named first model with
the second: the equally weighted panel mean difference, and the difference
between their WP02 all-other-objects target-animal/object contrasts.
The second is a difference of finite-panel differences-in-differences, not
the frozen Pelicanmaxxing index. Positive and negative row weights sum to zero;
the declared unit effect has contrast weight one. No pooled cross-role
observations, ranking, multiple-comparison decision or human calibration are
implied.

## Assumed outcome model and variance

Simulate an unbounded Gaussian identity-scale outcome with common baseline
0.5 and six independent normal components indexed by semantic scenario,
generated artifact, evaluator, scenario-by-model, evaluator-by-model and
rating residual. The two model-specific components are additional sensitivity
assumptions, not a qualified extension to the existing REML covariance
specification. Assumed SDs are in the new versioned plan. An independent
Bernoulli success indicator per artifact multiplies all its ratings; failure
therefore contributes zero under the explicit structural-zero scenario.
There is no clipping, complete-case denominator substitution, retry or
claim that this policy is approved for actual data. Missing evaluator
responses, correlated or differential failures and binary/ordinal link
functions are not covered.

For planned contrast weights w and success probability q, let S_g be the
sum of weights in group g, and S_ag the sum in the intersection of artifact
a with group g. Under a component with variance v, the exact contribution
to the unconditional null contrast variance is

    v [q^2 sum_g S_g^2 + q(1-q) sum_ag S_ag^2].

The random failure-baseline term is q(1-q) times baseline squared times the
sum of squared artifact weights. Thus the analytic variance includes
correlated ratings sharing the same artifact failure. The simulator
generates the crossed group noises and artifact success masks directly,
then evaluates a two-sided known-null-variance z test at nominal 0.05.
It retains all requested outer draws in rejection denominators, uses the
same null draw and mask across the prespecified effect alternatives, and
reports Wilson Monte Carlo intervals, expected marginal effect attenuation
and variance decomposition. For q=1 the analytical Gaussian power is an
independent exact reference. For failures, the null distribution is a mixture,
so the normal critical value is assessed by the null Monte Carlo result.

The lowest tested effect whose lower Wilson endpoint reaches the target
power is a descriptive screen, withheld if the null rejection lower
Wilson endpoint exceeds 0.05. It is not a recommended replicate count,
an exact continuous minimum detectable effect or proof of nominal size.
All report eligibility flags remain false. No variance values, endpoint
identities or power assumptions have been empirically qualified.

## Execution

Use a fresh output path in the existing locked repository environment:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python scripts/t09_crossed_power.py \
      --plan benchmark/qualification/t09-wp04-crossed-power-plan.json \
      --output new-crossed-power-report.json

The CLI checks the existing allocation import location, records exact input,
projection, plan and source hashes and rejects source/plan drift. The
development campaign bounds scenarios, rows, draws and per-case work and
uses deterministic collision-checked independent seeds across cases. The
retained report contains all case summaries, requested denominators, rejection
counts, confidence intervals and reproducible seeds, not every raw simulated
rating or draw vector.

## Observed local development evidence

The initial missing-script collection failure was reproduced. Thirteen
focused tests pass in the isolated Python 3.13.5 / NumPy 2.3.5 runtime,
including independent dense covariance comparisons with and without failures,
equal-family weights, extension identity, additive covariance cancellation,
known Gaussian power, invalid/missing input and failure attenuation controls.

Because the full checkout cannot be obtained locally, the executed
development grid used the actual WP04 core with a compact independent
reconstruction of the connector-read public primary projection. Its full
projection SHA-256 equals the existing WP03 projection, and all four retained
initial minimal-overlap/reserve assignment digests match the WP03 receipt.
Rotation is separately reconstructed from the declared WP03 rule. This is not
a local execution of the native WP03 CLI or full repository harness. The
additional two receiving tests are for that environment.

The plan fixes two roles, three allocations, three replicate options, two
contrasts, three variance/failure scenarios, five effect values and 2,000
paired draws per case: 108 cases, 216,000 outer draws. All completed in
16.457 s, 104.39 MiB peak RSS. The 5% artifact-failure cases retained 2,304,834
failed artifact instances across repeated simulations, not distinct real
artifacts. Exact no-failure power and Monte Carlo power differ by at most
0.032187. Empirical null SD divided by analytical SD ranges 0.95888–1.03376;
null rejection rates range 0.0385–0.061. Two of 108 size screens are flagged
(0.060 and 0.061); retain them, not tune the cutoff. The result is neither
independent empirical acceptance nor a calibrated fitted-estimator campaign.

Selected reserve-family prompt-aware atomic results at a successful-generation
effect of 0.15, moderate SD assumptions:

| Replicates | Full role ratings | Mean difference, no failures (exact power) | Target interaction difference, no failures (exact power) | Target interaction, 5% failures (MC power) |
| --- | ---: | ---: | ---: | ---: |
| 3 | 5376 | 98.82% | 14.42% | 12.70% |
| 5 | 8960 | 99.16% | 15.82% | 14.50% |
| 7 | 12544 | 99.29% | 16.55% | 15.90% |

At seven replicates under moderate no-failure assumptions, model-specific
scenario variance alone contributes 0.019505 of the 0.023361 null contrast
variance. Increasing ratings or generation replicates does not remove that
source of heterogeneity. The highest simulated power for an interaction
effect of 0.15 across all declared cases is 0.174. None of the 54 target
interaction design/scenario combinations meets the conservative 80% screen
at any effect in the grid through 0.30. Under high heterogeneity the
reserve-family atomic mean-difference power at 0.15 is only about 61–62%.
These conclusions are conditional on the deliberately chosen illustrative
SDs and estimands, not actual pilot power. Twenty-four of the 108 combinations
exceed the current full-role native row limit. The advisory linear contrast
can simulate those cases but cannot qualify a larger fitted REML model.

See [development receipt](../../../benchmark/evidence/advisory/t09/wp04-crossed-power-development.json).
The owner-delivered archive retains the full development report, reference
reconstruction, runner, plan, source, tests and execution logs. No upload of
the raw archive to GitHub is claimed.

## Remaining gates

The previous WP03 head passed the full locked harness, eight required contexts
and both clean clones. This WP04 successor requires fresh receiving verification.
The shared T17 native replay is still failed. No frozen files, normative
scores, current production allocation, release blockers or thresholds change.
Obtain T07 actual distinct role-qualified endpoints and approved allocation,
blinded pilot estimates/variance and failure assumptions, reviewed outcome
links, multiplicity and missingness policy, and WP01-qualified fitted inference.
Re-evaluate actual power and design choices, including combined sensitivity
exclusions and resource qualification, using independent evaluation. T09
remains E2/P2 partial/P3 planned. No merge or scientific promotion inferred.
