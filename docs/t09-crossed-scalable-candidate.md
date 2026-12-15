# T09 grouped covariance and REML candidates

These are advisory engineering candidates. They make the declared 3,456-observation
allocation computationally feasible and explicitly refit variance components when
forming candidate uncertainty intervals. They do not qualify the benchmark's
confirmatory analysis or establish statistical coverage on human or model data.
Every empirical, confirmatory, and uncertainty-qualification flag remains false.

The original dense candidate, statistical analysis, CLI, frozen protocols, and
320-draw verification receipt are unchanged. The two new implementations have
separate version identifiers and preserve their unsuccessful results.

| Implementation | Variance estimation | Uncertainty calculation | Status |
| --- | --- | --- | --- |
| `crossed_candidate.py`, v1 | Projected nonnegative covariance moments | Conditional GLS intervals | Original advisory result retained |
| `crossed_scalable.py`, v2 | Same projected moments using grouped sums | Studentized parametric bootstrap with variance refitting | Fast grouped computation; residual-boundary failures retained |
| `crossed_reml.py`, v3 | Constrained, profiled Gaussian REML | Same studentized bootstrap, refitting REML on every draw | Separate likelihood candidate with analytical, reference, scale, and diagnostic checks |

The plans were written before the corresponding experiments:

- [Grouped moments plan](../benchmark/qualification/t09-crossed-scalable-plan.json).
- [Profile REML plan](../benchmark/qualification/t09-crossed-reml-plan.json).
- [Isolated numerical reference pins](../benchmark/qualification/t09-reml-reference-requirements.txt).

## The computational change

The covariance model retains the original random-intercept structure. In matrix
notation it is

\[
V=\sigma_e^2 I+\sigma_s^2 Z_sZ_s^T+\sigma_a^2 Z_aZ_a^T
  +\sigma_j^2 Z_jZ_j^T,
\]

with an additional evaluator-by-artifact component when the observation design
contains the required repeats. An artifact belongs to one scenario, and a repeated
evaluator-artifact pair belongs to one artifact. Evaluators are crossed with those
groups. The fixed effects, level coding, selected interactions, and identifiability
checks are inherited from the original candidate.

The implementation stores group codes and thin fixed-effect matrices. It applies
nested rank-one covariance updates inside disjoint groups, followed by a Woodbury
update over the evaluator levels. The largest crossed solve is bounded by the
number of evaluators. It does not construct an observation-by-observation covariance
or residual-projection matrix.

For a covariance component \(K_i=Z_iZ_i^T\), the original moments calculation uses
\(P=I-QQ^T\), where \(Q\) is the thin QR basis for the fixed effects. The grouped
implementation evaluates the same trace identity:

\[
\operatorname{tr}(PK_iPK_j)=\operatorname{tr}(K_iK_j)
 -2\operatorname{tr}(Q^TK_iK_jQ)
 +\operatorname{tr}[(Q^TK_iQ)(Q^TK_jQ)].
\]

The first term comes from squared group-intersection counts. The remaining terms
use group sums of the thin basis. Small dense references verify the resulting
moment equations, inverse actions, and GLS coefficients. A separate analytical
case verifies the variance of a mean with a shared random intercept.

The new observation limit is 8,192; the fixed-column and evaluator limits are each
128. Those are explicit resource bounds. They do not relax rank or variance
identifiability requirements. In particular, one evaluator per fixed evaluator
family remains unidentified under the original specification.

## Why v3 uses a different estimator

The v2 computation reproduced the original estimator and its boundary defect.
On the planned scale allocation, the moment estimator assigned zero residual
variance to 24 of 199 generated bootstrap datasets. The declared 95% successful
refit requirement therefore rejected the interval: 175 fits were available and
190 were required. The receipt retains every rejection, the original seed, and
the unavailable intervals. It does not add a residual floor or replace draws.

The v3 candidate addresses that defect through a distinct constrained likelihood.
Write

\[
R=I+\sum_k\lambda_k K_k,\qquad
\lambda_k=\sigma_k^2/\sigma_e^2,\qquad
d=n-\operatorname{rank}(X).
\]

For

\[
P_R=R^{-1}-R^{-1}X(X^TR^{-1}X)^{-1}X^TR^{-1},
\]

the profiled residual estimate is \(\widehat{\sigma_e^2}=y^TP_Ry/d\). The minimized
restricted objective, dropping constants and dividing by \(d\), is

\[
\frac{\log|R|+\log|X^TR^{-1}X|+d\log(y^TP_Ry/d)}{2d}.
\]

Group updates supply the determinant as well as the inverse action. For each
variance ratio the gradient before reparameterization is

\[
\frac{\operatorname{tr}(P_RK_k)-d\,y^TP_RK_kP_Ry/(y^TP_Ry)}{2d}.
\]

The optimizer uses \(\eta_k=\log(1+\lambda_k)\), so that gradient is multiplied by
\(1+\lambda_k\). Independent dense restricted likelihoods and centered numerical
derivatives check both the objective and gradient. The separate agent review also
checked a contrast-space likelihood on imbalanced, repeated, and interaction
designs.

Every fit attempts the same three starting ratios, 0.1, 1, and 10. Each uses the
pinned SciPy L-BFGS-B implementation, at most 250 iterations and 2,000 function
evaluations. Acceptance requires optimizer convergence, a projected gradient no
larger than 1e-6, and no selected ratio at the declared 1e6 ceiling. The smallest
objective among accepted starts is used; this bounded search does not prove a
global optimum for every possible dataset.

Zero random-effect estimates are permitted. At a lower zero boundary, a positive
objective gradient satisfies the one-sided first-order condition; a negative
gradient does not. A perfect fixed mean or unestimable residual variance rejects.
There is no moment-estimator fallback and no numerical residual-variance floor.

## Candidate intervals and failure handling

Each bootstrap dataset is generated from the fitted Gaussian crossed model using
the declared PCG64 seed. The same estimator refits every variance component and
the fixed effects. For coefficient \(b\), the bootstrap root is

\[
t^*=(\widehat b^*-\widehat b)/\widehat{\mathrm{se}}^*.
\]

With root quantiles \(q_l,q_u\), the interval is
\([\widehat b-q_u\widehat{\mathrm{se}},\widehat b-q_l\widehat{\mathrm{se}}]\).
The quantile order reverses during inversion. Tests include asymmetric roots,
which distinguish this operation from the opposite sign or order.

At least 95% of requested bootstrap fits must succeed. Every requested index is
retained; failed fits are never replaced. The candidate reports unavailable
intervals if the threshold is missed. A method-attempt flag is separate from the
flag indicating that variance-estimation uncertainty is included in an available
interval. Neither flag asserts that the interval has calibrated coverage.

Simulation coverage uses all requested outer draws as its primary denominator.
Failed point fits and unavailable intervals therefore count as uncovered.
Coverage conditional on an available interval is reported separately. These
denominators must not be interchanged.

## Retained experiments

### Grouped moments v2

The completed diagnostic used all seven settings, 80 outer draws per setting and
199 bootstrap draws per fitted dataset. The first four settings retained the
original seeds. The additional settings were a zero evaluator-variance boundary,
heavy-tailed residual contamination, and a declared model-dependent residual
variance departure. The altered residual settings preserve the specified means;
they deliberately challenge the fitted common Gaussian residual model.

| Setting | Requested outer draws | Point fits | Available intervals |
| --- | ---: | ---: | ---: |
| Balanced | 80 | 80 | 80 |
| Imbalanced | 80 | 80 | 77 |
| Repeated evaluator-artifact pairs | 80 | 77 | 44 |
| Target interaction | 80 | 80 | 80 |
| Zero evaluator variance | 80 | 80 | 80 |
| Heavy-tailed residual contamination | 80 | 80 | 80 |
| Heteroskedastic residual contamination | 80 | 80 | 80 |

The diagnostic criteria were not met. The repeated design illustrates why reporting
only coverage among available intervals would be misleading: its animal contrast
covered 41 of 44 available intervals, but only 41 of the 80 requested datasets.
The unconditional coverage was 51.25%.

The scale computation finished in 0.702 seconds with 68.63 MiB process peak RSS,
but failed its interval criterion because only 175 of 199 refits succeeded.
The numerical precision-action residual was approximately 1.59e-11.

These results remain in
[the v2 simulation receipt](../benchmark/evidence/advisory/t09/crossed-scalable-simulation.json)
and [the v2 scale receipt](../benchmark/evidence/advisory/t09/crossed-scalable-scale.json).

### Profile REML v3

The pinned independent comparator is statsmodels 0.14.6 `MixedLM` using the same
explicit fixed-effect matrix, sparse crossed variance components, a single
top-level group, and REML degrees of freedom. Comparisons use fixed-effect
estimates, component estimates, and the evaluated restricted objective. The
reference's fixed-effect standard errors come from its asymptotic full Hessian;
they are not a reference for bootstrap coverage.

All seven declared numerical comparisons passed: the first seed of each original
setting, plus all three original rejected repeated-design seeds. The largest
fixed-effect difference was about 4.28e-8, below the declared 1e-5 limit. Both
implementations retained their convergence information and boundary warnings.

The reviewed scale execution used 3,456 observations from 1,152 artifacts and
completed all 199 bootstrap refits. It finished in 109.77 seconds with 97.53 MiB
process peak RSS, within the prospective limits of 300 seconds and 512 MiB.
This repairs the specific v2 computational and residual-boundary failure on the
same scale dataset and seeds. It does not establish coverage for new designs.
The synthetic allocation has six models, four animals, six objects nested in three
interfaces, two prompt forms, and four artifact replicates. Each artifact receives
three ratings selected across six evaluators, with two evaluators in each of three
families. That replication makes the family contrasts identifiable. The experiment
matches the planned observation and artifact counts; it does not qualify an
allocation containing only one evaluator per fixed family.
The retained 597 fixed-start records include two rejected starts inside successful
refits. Its numerical draw and solver-record hashes exactly match the earlier
source-stable run.

Evidence:
[reviewed reference comparisons](../benchmark/evidence/advisory/t09/crossed-reml-reference-reviewed.json)
and [reviewed scale result](../benchmark/evidence/advisory/t09/crossed-reml-scale-reviewed.json).

The fixed-seed diagnostic comprises the first 20 unchanged seeds from each of the
seven settings, with 99 refits per outer draw. The source-stable run completed all
140 point fits and all 140 intervals. Its coverage diagnostic failed: at least one
coefficient in each setting covered only 17 of 20 requested datasets, or 85%, below
the predeclared 90% diagnostic floor. The reviewed replay completed in 748.24
seconds with 106.52 MiB process peak RSS, within the unchanged 1,800-second and
512-MiB limits. It reproduced every earlier input hash, coefficient, interval,
variance estimate, and numerical draw hash.

All 13,860 bootstrap refits succeeded. Their 41,580 optimizer-start records include
190 rejected starts inside otherwise successful refits. The 140 point fits retain
another 420 start records, including one rejected start. These failures remain
visible even though another fixed start supplied an accepted optimum.

| Setting | Available intervals | Coverage range across declared coefficients | Diagnostic result |
| --- | ---: | --- | --- |
| Balanced | 20/20 | 85–100% | Failed |
| Imbalanced | 20/20 | 85–100% | Failed |
| Repeated evaluator-artifact pairs | 20/20 | 85–100% | Failed |
| Target interaction | 20/20 | 85–100% | Failed |
| Zero evaluator variance | 20/20 | 85–100% | Failed |
| Heavy-tailed residual contamination | 20/20 | 85–100% | Failed |
| Heteroskedastic residual contamination | 20/20 | 85–95% | Failed |

[The readable reviewed summary](../benchmark/evidence/advisory/t09/crossed-reml-reviewed-summary.json)
contains every coefficient's coverage count, denominator, and Wilson interval.
The exact full simulation receipt and journal are retained in
[the execution archive](../benchmark/evidence/advisory/t09/crossed-reml-reviewed-execution.zip),
with [member sizes and digests](../benchmark/evidence/advisory/t09/crossed-reml-reviewed-retention.json).
Both original byte streams were recovered and hashed after compression, and two
deterministic archive builds matched. The archive reduces 63.25 MB of raw JSON to
5.80 MB without dropping numerical results or attempts.

## Review corrections and provenance

Separate engineering review checked the restricted-likelihood algebra, derivative,
KKT direction, and asymmetric studentized-root inversion. It also identified
reporting and retention defects:

- Successful bootstrap fits could contain rejected optimizer starts whose full
  records were omitted from the compact receipt. Final receipts retain the
  indexed attempts, including rejected starts inside successful fits.
- Simulation receipts needed to measure and enforce the already-declared memory
  limit, in addition to their wall-clock budget and diagnostic criteria.
- The statsmodels standard-error label needed to identify the full-Hessian
  asymptotic calculation.
- The uncertainty-inclusion flag needed to require an available interval, for
  both v2 and v3, while separately recording that refitting was attempted.

Focused failure-injection regressions were run against the original reporting
code before these corrections. The numerical objectives, optimizers, seed rules,
draw counts, and acceptance thresholds were not changed. The final deterministic
replay compares its retained numerical draw hashes with the earlier run.

[The pre-review source archive](../benchmark/evidence/advisory/t09/crossed-candidates-pre-review-source.zip)
preserves the eight source and plan inputs for the stable earlier receipts. Earlier
receipts and partial journals are retained with their limitations rather than
rewritten as if the reporting fixes had always existed.

[The executed reviewed source archive](../benchmark/evidence/advisory/t09/crossed-reml-executed-source.zip)
binds the exact bytes used for the final numerical experiments. The only subsequent
implementation change removed two redundant `typing.cast` calls to satisfy the
configured core type checker. AST comparison confirms no behavior change, and all
80 focused tests passed again in the locked core environment without SciPy. The
reviewed summary records both executed and current source hashes. No numerical
campaign was repeated for that type-only correction.

## Reproduction and remaining acceptance

The project runtime is unchanged. Analytical and reporting tests run with the
ordinary frozen development lock. REML numerical qualification uses a separate
Python 3.12 environment with the exact versions in the reference requirements
file. The script verifies those installed versions before starting. The reference
pins do not modify `uv.lock` or silently install SciPy into the benchmark runtime.
The recorded numerical runtime was Python 3.12.16 with NumPy 2.3.5; the ordinary
analytical and reporting regressions also passed on the project's locked Python
3.14.11/NumPy 2.5.2 runtime. The scale measurements belong to the isolated numerical
runtime, not every supported platform or Python build.

Create the separate environment with a Python 3.12 interpreter:

```bash
python3.12 -m venv /tmp/pelicanbench-t09-reference-env
/tmp/pelicanbench-t09-reference-env/bin/python -m pip install \
  --requirement benchmark/qualification/t09-reml-reference-requirements.txt
```

Activate that isolated environment, then run these commands with the repository
as the current directory:

```bash
OPENBLAS_NUM_THREADS=1 PYTHONPATH=src python scripts/verify_crossed_reml.py \
  --mode reference --output artifacts/t09-reference.json
OPENBLAS_NUM_THREADS=1 PYTHONPATH=src python scripts/verify_crossed_reml.py \
  --mode scale --output artifacts/t09-scale.json
OPENBLAS_NUM_THREADS=1 PYTHONPATH=src python scripts/verify_crossed_reml.py \
  --mode simulation --output artifacts/t09-simulation.json
```

Outputs must be new. Each execution binds its source and plan hashes, installed
package versions, and append-only draw journal. Changed source during execution
prevents success. Fixed-start failures, rejected draws, and any resource failure
remain part of the result.

The remaining statistical acceptance includes a fully qualified analysis matching
the final sampling and evaluator allocation, appropriately precise coverage
studies, power and interval precision at that allocation, independent statistical
review, and the actual study data and study
governance required by the track. Twenty outer datasets per setting are a bounded
diagnostic, not a precise coverage estimate. Agreement with statsmodels does not
validate a data-generating model or calibrate finite-sample uncertainty. Gaussian
parametric refitting also does not by itself protect against model misspecification.

### Primary implementation references

- [statsmodels variance-components example](https://www.statsmodels.org/stable/examples/notebooks/generated/variance_components.html)
  describes the single-group construction for crossed variance components.
- [statsmodels mixed linear models](https://www.statsmodels.org/stable/mixed_linear.html)
  describes the model and covariance-component interface.
- [MixedLM implementation](https://www.statsmodels.org/stable/_modules/statsmodels/regression/mixed_linear_model.html)
  documents the REML fit and full-Hessian covariance used by the reference.
