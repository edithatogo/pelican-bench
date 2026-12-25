# T09 statistical qualification — 20 December 2026

## Decision and scope

T09 remains **E2, P2 partial, P3 planned**. This package makes the remaining
statistical failures reproducible. It does not qualify confirmatory inference,
change the frozen Pelicanmaxxing statistic, or supply missing model or human
observations.

The implementation starts from remote main
06713ef8a630492d5d27075365a7b7fec863acd3. The grouped REML work in
[PR #248](https://github.com/edithatogo/pelican-bench/pull/248) and weighted-design
reuse in [PR #257](https://github.com/edithatogo/pelican-bench/pull/257) are received.
No open T09 PR or T09 work-package claim was found in the initial reconciliation.
The designated integrator retains merge, pruning and archival.

Two small entry points reuse existing code:

- [Coverage diagnosis](../../../scripts/diagnose_t09_coverage.py) authenticates the
  retained manifest, archive and members; reconciles the journal; checks the exact
  plan, seeds, bootstrap indices and requested denominators; and recounts all
  coefficient diagnoses.
- [Analysis qualification](../../../scripts/qualify_t09_analysis.py) checks the
  61-file r10 lock, separately anchored task/power/qualification inputs, actual
  prospective allocation, frozen index controls and existing power software.

Both bind imported source locations, actual helper bytes and runtime.
Successful diagnostic execution is explicitly separate from scientific acceptance.
The original dense candidate, negative simulations, normative code, plans,
optimizer settings, seeds and acceptance thresholds remain unchanged.

## What the retained coverage failure establishes

The retained campaign has 140/140 point fits and available intervals, with
13,860/13,860 successful bootstrap refits. Of 65 setting/coefficient cells,
**16 fail**, each at **17/20 coverage**, with at least one failure in every setting.
There are 420 point-optimizer starts, including one rejected start, and 41,580
bootstrap starts, including 190 rejected starts inside successful refits.

For 17/20, the Wilson interval is approximately **0.6396–0.9476**. It fails both
the unchanged 0.90 coverage floor and the requirement to include nominal 0.95.
Numerical convergence does not repair that failure.

The received bootstrap inversion has the correct sign and reversed quantile
order. Omitted fits, discarded refits and changed denominators do not explain
these failures. Exact-zero components occur in 11 point fits: ten in the
zero-evaluator setting and one in the heavy-tail setting. None occur in the
balanced, imbalanced, repeated or target settings, which together have nine
failed coefficient cells. A general boundary-only explanation is unsupported.

At nominal 0.95 coverage, 20 outer draws have Monte Carlo standard error
approximately **0.04873**. A 99-draw bootstrap has an expected **2.475 draws per
nominal 2.5% tail**. These are limitations, not reasons to change the failed gate.
The old records do not retain studentized roots; endpoints cannot quantify
bootstrap-tail Monte Carlo error.

No finite-sample remedy is selected by repeatedly checking the acceptance seeds.
The next method must be prospectively reviewed against explicit outcome links,
estimands, development cases, independent evaluation seeds and adequate precision.
The seven retained statsmodels comparisons support numerical agreement only.

See [Morris, White and Crowther (2019)](https://pmc.ncbi.nlm.nih.gov/articles/PMC6492164/)
for simulation performance and Monte Carlo uncertainty, and the
[statsmodels crossed-components example](https://www.statsmodels.org/stable/examples/notebooks/generated/variance_components.html)
for the existing single-group reference construction.

## Exact allocation and estimability

The existing planner reproduces the received allocation snapshot exactly:
2,178 total planned generations, including 1,152 primary artifacts from six
models, 64 prompt tasks, **32 semantic scenarios** and three replicates.

The role-specific design checks use planned identities with explicitly labelled
zero placeholders only to call the existing design validator. No outcome is
simulated or fitted. Both the blind-open-set and prompt-aware-atomic inventories
have one evaluator per fixed family. With fixed family effects and a random
evaluator effect, the evaluator covariance is absorbed by the fixed-effect
design. The existing validator correctly rejects this allocation.

| Allocation feature | Received scale fixture | Frozen primary plan |
| --- | ---: | ---: |
| Models | 6 | 6 |
| Animals | 4 avian animals | Pelican, heron, dog, octopus |
| Objects | 6 | 8 |
| Interfaces | 3 | 4 |
| Prompt formulations | 2 | 2 |
| Replicates | 4 | 3 |
| Artifacts | 1,152 | 1,152 |
| Evaluators per fixed family | 2 | 1 for each checked role |

The previous 3,456-row execution qualifies row count, not the prospective
allocation. T07 and T09 must resolve replication or an approved alternative
effect structure. Different assessment roles must not be pooled to manufacture
within-family replication.

## Pelicanmaxxing and power controls

The frozen index is a marginal residual, not the crossed target-interaction
coefficient. A deterministic negative control has two animals, four objects
and three identical replicates per cell. Bicycle/unicycle score 0.8 and
kayak/canoe score 0.4. There is no animal or animal–object effect. Because
relation is determined by object, overlapping margins are counted twice and the
frozen statistic returns **−0.2**, with a degenerate interval.

The balanced additive control returns zero. A singleton-cell control exposes
zero-width uncertainty. These findings preserve the frozen statistic and require
a reviewed estimand, compatibility determination and uncertainty procedure before
any replacement or promotion.

The power package reuses the received independent two-group software control:
128 tasks per group, three replicates, probabilities 0.4 and 0.5, zero correlation,
no failures, seed 712 and 8,000 repetitions. The normal-reference tolerance is
the existing 0.025 test threshold. These are software controls, not accepted
pilot assumptions or qualification of the paired/crossed estimator.

The actual prospective power specification still lacks tasks per model, baseline
probability, effect size, intraclass correlation, failure probability and simulation
count. The existing simulator correctly withholds a recommendation.

## Reproduction

Use this PR's exact commit, a fresh output directory and the existing environment:

~~~bash
git submodule update --init --recursive
uv sync --locked --extra dev
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run --locked --extra dev \
  python scripts/diagnose_t09_coverage.py --output artifacts/t09-replay/coverage.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run --locked --extra dev \
  python scripts/qualify_t09_analysis.py --output artifacts/t09-replay/analysis.json
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run --locked --extra dev \
  python -m pytest -q tests/unit/test_t09_coverage_diagnostics.py \
  tests/unit/test_t09_analysis_qualification.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run --locked --extra dev \
  bash scripts/harness.sh
~~~

A zero diagnostic exit means evidence verification completed. The report's
coverage_gate_passed and scientific_acceptance_passed remain false.

Fresh reference and scale runs use the already declared CPython 3.12 runtime and
benchmark/qualification/t09-reml-reference-requirements.txt. Run the unchanged
scripts/verify_crossed_reml.py with --mode reference or --mode scale, PYTHONPATH=src,
one BLAS thread and a fresh output path. Retain failures and interrupted journals.
Do not install optional reference dependencies into the core project lock.

## Missing inputs and responsible owners

| Unmet gate | Evidence and next action | Owner |
| --- | --- | --- |
| Finite-sample intervals and prospective power | Freeze outcome families/links, contrasts, multiplicity, failure/missingness rules and independent evaluation protocol; qualify inference and power with sufficient precision | T09 and steward-appointed independent statistician |
| Adjusted Pelicanmaxxing | Reviewed contrast, controls, uncertainty and compatibility amendment | T09 / benchmark steward |
| Estimable evaluator allocation | Qualified role-specific identities and identifiable fixed/random structure | T07 with T09 |
| Frozen task and canary identities | Receive verified inventory and exact allocation commitments | T08 |
| Actual multi-model observations | Qualified endpoints/revisions, artifacts, all attempts/failures/quarantines and reconciled denominators | T10 |
| Actual human observations | Approved collection, blinded responses, panel/rater/occasion IDs, repeats, missingness and withdrawal status | T27 with T26 production-service dependencies |
| Independent empirical reproduction | Reproduce frozen methods and admitted inputs in an independently qualified environment | T09; steward appoints reviewer/team |
| P3 release | Full native/hosted checks, performance, supply-chain, migration and operational ownership evidence | T09 and designated integrator |

Dylan Mordaunt is the repository's benchmark steward; the inspected records do
not name an independent human statistician. Agent review is not human statistical
reproduction, and synthetic observations are not participant or model evidence.

## Session execution boundary

Round-one source passed 12 focused tests under CPython 3.14.11, independently
rerun by a separate agent. That review found the imported-source binding gap
addressed in the follow-up. Earlier passes remain tied to their recorded source
hashes. Final receipts identify the exact subsequent code and test results.

The executor repeatedly disconnected and the shared filesystem exhausted space.
One fresh reference attempt failed while writing its journal; interrupted attempts
without observed completion remain unverified. The accepted historical reference,
scale and negative simulation evidence is intact. Full native and exact-head
hosted gates must be observed before integration readiness is claimed.

Execution evidence: [session-review.json](../../../benchmark/evidence/advisory/t09/qualification-20261220/session-review.json). The final standalone output JSON files were lost when the temporary runtime reset; their successful command completions were observed, but those files are not claimed as retained artifacts. The scripts regenerate them from the committed inputs.

The persistent [failed reference journal](../../../benchmark/evidence/advisory/t09/qualification-20261220/attempts/reference-resource-failure.partial-journal.txt), [error log](../../../benchmark/evidence/advisory/t09/qualification-20261220/attempts/reference-resource-failure.log) and [interrupted scale header](../../../benchmark/evidence/advisory/t09/qualification-20261220/attempts/scale-interrupted.partial-journal.txt) are retained byte-for-byte with digests in the session receipt. Partial journals use a text extension because the reference journal was truncated during the storage failure.
