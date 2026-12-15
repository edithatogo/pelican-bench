# T09 crossed estimator: computational candidate v1

## Status and authority

`t09-crossed-gaussian-moments-v1` is an executable, simulation-tested **candidate**.
It supplies a precise computational option for the crossed effects named in the
[frozen V1 analysis plan](v1-pilot-analysis-plan.md). That plan does not select its
Gaussian likelihood, allocation of fixed and random effects, moment estimator,
contrast coding or conditional normal intervals. These are proposed choices here,
not retrospective interpretations of an approved confirmatory method.

The candidate lives in `src/pelicanbench/crossed_candidate.py`, with a separate
entry script. It is not imported by the canonical scorer, qualification runner,
statistics module or CLI. The analysis plan, `statistics.py`, T14 evidence and all
61 files in the r10 protocol lock remain unchanged. The candidate is outside that
lock. It cannot change score eligibility or qualify a model, judge, human panel,
reassessment decision or benchmark release.

Every fitted report states E2, `confirmatory_eligible: false`,
`empirical_release_claim_permitted: false`, `independent_review_complete: false`,
and `uncertainty_coverage_qualified: false`. This work does not complete T09's
prospective empirical validation or hardened performance gates. No model calls or
participant observations were used in its verification.

## Observation contract

The input is a JSON array of `CrossedObservation` records. No joins, scoring,
missing-value deletion, outcome selection, retries, aggregation or imputation are
performed inside the estimator.

| Field | Meaning and constraint |
|---|---|
| `observation_id` | Unique response identity |
| `artifact_id` | Unique generated artifact; shared by every assessment of that artifact |
| `model_id` | Model identity for the generation |
| `animal`, `mobile_object`, `interface_class` | Scenario factors; an object has one interface class in a fit |
| `prompt_formulation` | Shared formulation class, such as minimal/explicit; not an exact task-specific prompt identifier |
| `scenario_id` | Shared semantic scenario with one animal/object/interface assignment |
| `replicate` | Integer 1–100, scoped to model/scenario/formulation; Boolean and numeric-string inputs reject |
| `evaluator_id` | Stable rater or judge identity across all its observations |
| `evaluator_group` | Human panel or automatic judge family; a judge belongs to one family |
| `occasion_id` | Rating occasion; preserves intentional repeated assessments |
| `outcome` | Finite numerical dimension value in the declared units, between −1,000,000 and 1,000,000 |
| `outcome_id` | One named dimension, without mixing invalid-production and conditional-quality estimands |
| `task_panel`, `condition_id`, `wave_id` | One panel, experimental condition and reporting wave per fit |
| `assessment_kind` | Exactly `human` or `automatic`, matching the specification |

Identifiers are 1–128-character ASCII tokens. Extra fields, missing fields,
nonfinite values, Boolean outcomes and numeric strings reject. An existing model
object is revalidated, including objects altered with Pydantic's unchecked
`model_copy` method. Integer-valued numerical outcomes remain legal; declaring a
Gaussian family does not establish that it is appropriate for binary or ordinal
responses.

A generation tuple `(model_id, scenario_id, prompt_formulation, replicate)` must
map to exactly one artifact, and each artifact must map back to exactly one such
tuple. A completed retry cannot masquerade as an additional artifact in the same
generation cell. Every `(artifact, evaluator, group, occasion)` response must be
unique. A second response by the same evaluator to the same artifact requires the
explicit evaluator-by-artifact covariance component, including responses across
panels. Original and repeated ratings retain their shared artifact and evaluator
identities; a repeat is never treated as another generated artifact.

Mixing human and automatic assessments, heritage and confirmatory panels,
conditions, dimensions or initial and achieved-replicate reporting waves rejects.
Preparing those separate inputs and retaining their complete denominators remains
the operator's responsibility. Outcome values alone cannot prove that failed
generations or missing assessments were retained upstream.

## Fixed effects and estimands

The fixed design contains an intercept and sum-to-zero contrasts for model,
animal, interface class, prompt formulation and evaluator group. For each factor,
levels are sorted lexically. A non-final level has code +1 on itself, −1 on the
final reference level, and 0 elsewhere. The reference level's implied coefficient
is the negative sum of the fitted coefficients. Consequently, a two-model
coefficient is half the adjusted A-minus-B contrast, not the whole difference.

Object determines interface in the planned panel, so unrestricted object dummies
plus interface dummies would be rank deficient. This candidate uses object
contrasts that sum to zero **within each interface**, and are zero in other
interfaces. At least two objects per observed interface and two levels of model,
animal, interface and formulation are required. An evaluator group may be a
singleton level. This coding is a proposed separation of interface means from
within-interface object differences; it does not make interface or object effects
population-random estimands.

The explicit `model_interface_interaction` option defaults to true and adds
products of the model and interface contrast columns. The optional
`target_interaction: [animal, object]` adds an indicator for that combination and
its products with model columns. Its coefficient describes an adjusted target-cell
increment under this additive model. It is a candidate representation of a
Pelicanmaxxing contrast; the frozen index is not replaced. An absent target or a
target that renders the complete design rank deficient rejects. No interaction is
selected using an observed effect or significance test.

## Covariance model and computation

For one dimension and analysis context, the candidate is the Gaussian identity
model

\[
y=X\beta+Z_su_s+Z_au_a+Z_eu_e+[Z_{ea}u_{ea}]+\epsilon.
\]

The independent zero-mean random intercepts have variances for semantic scenario
(`s`), generated artifact (`a`), rater or judge (`e`), and optionally the shared
evaluator/artifact pair (`ea`). Residual variance is common to individual
responses. The artifact component is the within-generation replicate component;
the number `1` in different generation cells never creates a shared random effect.
Human panel and judge-family differences enter the fixed design, while individual
evaluator identity supplies covariance. Humans who rate in more than one panel
retain a shared rater effect.

Let \(K_0=I\) and \(K_k=Z_kZ_k^T\) for the random intercepts. With the OLS
residual projector \(P=I-X(X^TX)^{-1}X^T\), define

\[
r=Py,\qquad C_k=PK_kP,\qquad
A_{ij}=\operatorname{tr}(C_iC_j),\qquad b_i=r^TK_ir.
\]

The implementation obtains `P` by QR, without explicitly inverting `XᵀX`.
The variance estimate minimizes

\[
\left\|rr^T-\sum_k\theta_k C_k\right\|_F^2
\quad\text{over }\theta_k\geq0,
\]

equivalently \(\theta^TA\theta-2b^T\theta\) plus a constant. Positive diagonal
scaling of `A` controls numerical units. With at most five components, every
nonnegative active face is enumerated, at most 32 faces. Each feasible face is
solved directly; the minimum must satisfy the nonnegative optimality conditions.
A component estimated at zero causes the remaining components to be refitted,
not merely clipped from an unconstrained solution.

Quadratic covariance-component estimation has a primary statistical foundation
in [Rao's MINQUE paper](https://doi.org/10.1016/0047-259X(71)90001-7). The exact
unweighted residual-projection objective and nonnegativity constraint above define
this implementation. It is **not REML**, and it does not inherit an unbiasedness
or minimum-variance claim from MINQUE: the constraint can introduce boundary bias.

For \(\widehat V=\sum_k\widehat\theta_k K_k\), the candidate computes

\[
\widehat\beta=(X^T\widehat V^{-1}X)^{-1}X^T\widehat V^{-1}y,
\qquad
\operatorname{Cov}(\widehat\beta\mid\widehat V)
=(X^T\widehat V^{-1}X)^{-1}.
\]

Cholesky whitening followed by QR implements these expressions. The supplied
covariance interpretation is also documented in the official
[GLS reference](https://www.statsmodels.org/stable/generated/statsmodels.regression.linear_model.GLS.html).
Statsmodels is not a runtime dependency. The output includes the entire
conditional coefficient covariance in the stated column order, normal intervals,
and plug-in random-effect predictions
\(\widehat\theta_k Z_k^T\widehat V^{-1}(y-X\widehat\beta)\).
It does not assign intervals to those predictions.

These intervals **omit uncertainty from estimating the variance components**.
They are not calibrated frequentist confidence intervals or Bayesian credible
intervals for the full fitted model. The simulation below directly demonstrates
undercoverage for several effects.

## Rejection and resource bounds

The fixed design and the projected covariance Gram matrix must each have full
numerical rank: the smallest singular value must exceed `1e-10` times the largest.
An absorbed component, identical scenario/artifact kernels, unidentifiable
artifact/residual effects, perfect fixed-factor confounding or too few residual
degrees of freedom rejects. The fit does not silently remove a factor, substitute
a pseudoinverse, change its model or return placeholder coefficients.

In particular, one judge per family cannot identify both unrestricted fixed
family effects and individual judge variance. Such an automatic-judge panel
rejects under this specification. Within-family replication or a prospectively
approved reduced effect structure is necessary; a different numerical optimizer
alone cannot recover the missing information.

Zero residual variation, a fitted residual variance of zero, a non-positive
definite covariance or failure of the variance optimum checks also rejects. There
is no variance floor to make such a result look estimable. Non-residual boundary
estimates are retained explicitly in `boundary_components`.

The dense prototype admits at most 1,024 observations, 128 fixed columns and five
variance components. It bounds a generator before materializing matrices. The
entry script reads at most 8 MiB plus one detection byte from each input, and
creates a new output exclusively. It retains a rejection receipt and exits 1 on
invalid input or an unidentified fit; an existing output is never overwritten.
Input byte hashes, canonical validated-input hashes and source hashes identify
what was fitted.

**The complete planned study does not fit within this prototype's size bound.**
For example, 1,152 confirmatory generations each assessed by three judges produce
3,456 observations. Splitting those correlated rows merely to evade the bound
would change the analysis and is not supported. A reviewed full-scale solver and
performance qualification remain prerequisites for operational use.

## Verification and observed limits

`tests/unit/test_crossed_candidate.py` includes independently calculable references:
one-way balanced ANOVA variance moments, a nonnegative boundary refit,
inverse-variance weighted GLS with rational answers, and the exact variance of a
mean with shared group intercepts. Further tests cover known target increments,
unit and row-order invariance, repeated-response identity, rank failures and
rejection receipts. They are not frozen snapshots of arbitrary fitted numbers.

`scripts/verify_crossed_candidate.py` independently generates responses by explicit
scientific units, rather than multiplying the estimator's own design matrix by a
coefficient vector. Four predeclared settings use 80 PCG64 draws each, base seed
20261215: complete crossed ratings; deterministic outcome-independent incomplete
allocation; repeated ratings with a shared evaluator/artifact effect; and a known
target-cell increment with a model interaction. The small design uses 64 artifacts,
eight scenarios, four evaluators and two evaluator groups. Each setting has 256,
176, 320 or 256 observations respectively. It is a computational stress example,
not the six-model prospective study or an empirically fitted design assumption.
The repeated setting repeats one of four evaluators on every artifact, adding
25% to the original rating count; it does not qualify the planned 10% repeat
allocation.

The retained [simulation receipt](../benchmark/evidence/advisory/t09/crossed-candidate-verification.json)
contains all requested/fitted counts, rejected seeds, every fixed-effect bias and
its Monte Carlo standard error, actual conditional interval coverage with Wilson
intervals, variance truths and mean estimates, boundary counts, source hashes and
runtime identity. With Python 3.14.11, NumPy 2.5.2 and `OPENBLAS_NUM_THREADS=1` on
the recorded Linux x86_64 runtime, the observed results were:

| Setting | Estimated / requested | Model coefficient coverage | Other material observation |
|---|---:|---:|---|
| Complete allocation | 80 / 80 | 76/80 (95.0%) | Bicycle contrast 62/80 (77.5%); panel contrast 64/80 (80.0%) |
| Incomplete allocation | 80 / 80 | 77/80 (96.25%) | Interface contrast 67/80 (83.75%); four boundary fits |
| Repeated ratings | 77 / 80 | 73/77 (94.8%) | Three zero-residual boundary rejections; panel contrast 61/77 (79.2%) |
| Known target increment | 80 / 80 | 79/80 (98.75%) | Target increment 63/80 (78.75%); three boundary fits |

Coverage denominators above are the successful fits; rejected draws are retained
separately, not removed from the requested denominator. The repeated-rating
rejections occurred at seeds 20263227, 20263245 and 20263275. The verification
command therefore exits **1** and records `completed-with-rejections`, despite
successfully completing the simulation experiment. The report does not treat
good model-contrast coverage as evidence that all effects have calibrated
uncertainty. A single small Gaussian design cannot establish distributional
robustness, real-study power or adequate coverage at the intended sample size.

Run the bounded verification with the existing locked development environment:

```sh
OPENBLAS_NUM_THREADS=1 PYTHONPATH=src python scripts/verify_crossed_candidate.py \
  --simulations 80 --seed 20261215 --output artifacts/t09-candidate-new.json
```

For a prepared candidate dataset, a minimal explicit specification is:

```json
{
  "candidate_version": "t09-crossed-gaussian-moments-v1",
  "outcome_id": "synthetic-continuous-dimension",
  "assessment_kind": "human",
  "family": "gaussian-identity",
  "model_interface_interaction": true,
  "evaluator_artifact_interaction": true,
  "target_interaction": ["pelican", "bicycle"],
  "confidence": 0.95
}
```

```sh
OPENBLAS_NUM_THREADS=1 PYTHONPATH=src python scripts/fit_crossed_candidate.py \
  --specification candidate-spec.json --observations prepared-observations.json \
  --output artifacts/t09-fit-new.json
```

Enabling the pair component requires an identifiable repeated-assessment design;
it will reject if its kernel duplicates residual covariance. The examples are
offline computational interfaces, not collection authorization or an endorsed
analysis of real study ratings.

## Promotion gates

Independent statistical review and an explicit prospective method decision must
resolve the family/link for each outcome, fixed/random allocation, estimands and
contrasts, panel/family structure, missingness and invalid-output handling,
correlations and heteroskedasticity, initial/achieved wave reporting, and
multiplicity. The full confirmatory estimator also needs properly qualified
uncertainty, sensitivity to distributional departures, larger planned-design
simulation, external implementation checks and full-scale runtime evidence.

The next computational increment is an independently reviewed uncertainty
candidate that refits all variance components within each parametric bootstrap
draw, compared against an established REML implementation with an appropriate
finite-sample inference option. Before running that comparison, fix the simulation
designs, rejection handling, Monte Carlo budget and coverage/precision criteria.
Measure interval coverage, bias and failed-fit frequency for every planned
contrast across balanced, incomplete and repeated designs, including variance
boundaries and distributional departures. No bootstrap procedure is presumed to
repair the observed undercoverage without that evidence. Its adoption and any
change of estimator require a separate prospective decision. Obtaining empirical
data or a review signature alone would not close this computational gap.

This candidate does not implement temporal change, conjunctive binary models,
ordinal likelihoods, rank intervals, superiority probabilities, cost/latency
models or the complete confirmatory inferential package. Prospective human and
model data remain separate empirical gates. Adoption would require the project's
review and amendment process; creating this candidate supplies no such approval.
