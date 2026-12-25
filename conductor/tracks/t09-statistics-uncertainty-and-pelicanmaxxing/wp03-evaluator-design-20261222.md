# WP03: evaluator design optimisation — 22 December 2026

## Scope and identifiability

The received r10 primary panel contains six models, 32 semantic scenarios
(four animals and eight objects in four interfaces), two prompt formulations
and three replicates: 1,152 planned artifacts. The two automatic-assessment
roles are analysed separately. Blind extraction has two fixed families and
two evaluators; prompt-aware atomic assessment has three fixed families and
three evaluators. One evaluator per family means the evaluator incidence
columns are already in the family fixed-effect span. Repeating the same
endpoint does not identify its random effect.

The new advisory planner reads and checks five exact SHA-256 input anchors,
including the protocol lock, model and judge panels, task list and allocation
snapshot. It joins task/scenario/prompt identities and checks the canonical
primary projection digest
`e857606c63bb0dffd253cb8d1316aed350c3f6ef6af5cd1e55f826f71a40d208`.
It does not change or purport to reverify the entire 61-file lock. It admits
no empirical outcomes and makes no external calls. Pairwise-quality and human
panel design are different estimands and are not included in these workload
counts. Endpoint identities are the frozen registry entries, not claims
about current provider availability.

## Alternatives and decision rule

For each role independently, enumerate the received allocation, one-family
rotation, all-family rotation, additive overlap of one, three or six
assessments per six-artifact model/animal/object stratum, and a reserve-family
design with one extra overlap in every stratum of every family. One or three
additional ratings rotate deterministically over the two prompts and three
replicates. All added slots are hypothetical distinct evaluator identities,
not registrations or executable provider routes. Qualification of a second
endpoint requires a genuinely distinct, reviewed evaluator identity, not
aliases, retries or temperature changes.

An independent projected-incidence calculation uses a treatment-coded
fixed-effect matrix spanning the existing nested object/interface and
model/target interaction design. With P the residual projector, the
cross-incidence of groups i and j after projection is
Z_i' Z_j - (Z_i' Q)(Z_j' Q)', where Q is the thin fixed-design orthonormal
basis. The squared Frobenius norm of this small group-level matrix is
tr(P K_i P K_j). Compare normalized Gram eigenvalues to the existing 1e-10
rank tolerance. Scenario, artifact, evaluator and residual covariance kernels
are assessed; no variance components or outcomes are estimated. The full
checkout CLI also calls the existing grouped prepare_design validator for
the original and pooled-random structures and fails on disagreement.
Fixed-evaluator-only is a reduced, conditional design comparison, not a new
implemented estimator. Pooled-random removes separately fixed family
effects and assumes exchangeability; neither reduced structure is
automatically approved.

The minimum workload objective is conditional on retaining every planned
incumbent rating, having at least two distinct evaluator slots in every
family and one paired same-family extra rating per model/animal/object
stratum. There are 192 strata, so one extra per stratum and family is a
constructive lower bound under those constraints. For the resilient option,
also require the declared minimum family count and estimability after each
single-family exclusion and separately after excluding same-generator-family
ratings. A new reserve family supplies the extra family and is assumed
distinct from the six generator families. The prefix-based generator-family
mapping is a planning assumption requiring T07 review. Simultaneous
exclusions, unplanned missingness, actual endpoint suitability, within-family
dependence and precision are not qualified.

| Design | Blind ratings | Atomic ratings | Total | Rank identified in both |
| --- | ---: | ---: | ---: | --- |
| Frozen | 2304 | 3456 | 5760 | No |
| One-family rotation | 2304 | 3456 | 5760 | Yes |
| All-family rotation | 2304 | 3456 | 5760 | Yes |
| One-sixth additive overlap | 2688 | 4032 | 6720 | Yes |
| Half additive overlap | 3456 | 5184 | 8640 | Yes |
| Full additive overlap | 4608 | 6912 | 11520 | Yes |
| Reserve family, one-sixth overlap | 4032 | 5376 | 9408 | Yes |

Rotation changes incumbent assignments (all-family rotation retains half);
it is not recommended as a silent amendment. Both fixed-evaluator and
pooled-random comparisons pass the independent rank diagnostic at the
original workload, but change inference targets and assumptions.

One-sixth overlap retains every incumbent rating and requires 384 additional
blind and 576 additional atomic ratings (960 total; 16.7 percent). Each
second evaluator slot receives 192 ratings. The design uses four blind and
six atomic evaluator slots, counted separately by role; no number of
distinct real endpoints across roles is assumed. Both roles still fail
minimum family diversity after a family exclusion. The reserve design uses
six blind and eight atomic slots and requires 3,648 additional ratings
(63.3 percent); all single-family-exclusion rank and diversity checks and
same-generator-family exclusion checks pass in the independent reference.
This is the minimum among the declared additive-overlap alternatives under
the stricter constraints, not an unconstrained global optimum. More overlap
may increase precision; WP04 must evaluate power and cost assumptions.
No inference on precision is made from a positive Gram eigenvalue.

## Verification and limitations

The local isolated Python 3.13.5 / NumPy 2.3.5 environment reproduced the
missing-module and missing-recommendation regressions and passed 13 focused
tests. A separate dense residual-kernel construction with a different
reference-level coding agrees with the projected-incidence calculation to
1e-12 absolute tolerance. The exact connector-derived 1,152-artifact
projection was reconstructed from 32 scenario and 64 task identities and
the existing stable-cell seed/identity formula. Its canonical digest
matched the connector calculation on the full frozen snapshot. All 14
role-specific options, exclusion diagnostics and reduced structures
completed in 2.240 s at 135.72 MiB peak RSS. The report and assignment
commitments are retained in the owner-delivered evidence archive. This is
actual independent algebraic design evaluation, not a local execution of the
full repository-native validator. Two additional receiving tests exercise
the frozen inputs and unchanged validator in the repository environment.

Run with the existing locked environment and a fresh output file:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONPATH=src \
      python scripts/t09_evaluator_design.py --output new-design-report.json

The CLI checks exact frozen inputs, independently computes rank and invokes
the existing validator, rejecting disagreement. Zero placeholders passed
only to prepare_design are not ratings or fitted outcomes.

The previous WP02 head passed all eight required contexts and both clean
clones. The shared T17 native replay remains failed. Full locked harness,
independent Conductor/statistical review and receiving-main verification of
WP03 must still be observed. No new endpoint was qualified, contacted or
funded. No task, panel, scorer, registry, historical evidence, promotion flag
or scientific acceptance threshold changes.

T07 must review actual role-qualified endpoint revisions, family identity,
calibration, evaluator independence and assignment policy. The steward and
statistician must approve the selected allocation and effect structure
through the existing amendment process. WP04 must qualify power; WP01
coverage, WP02 compatibility, empirical/independent reproduction and T17
integration remain open. The current frozen allocation is still
nonidentifiable under the existing family-plus-random specification.
T09 remains E2/P2 partial/P3 planned.
