# T09 weighted-design reuse — 16 December 2026

The advisory REML candidate now reuses the validated weighted design from its GLS
step. This removes one matrix application per uncached objective evaluation while
preserving the public `grouped_gls` three-value return, likelihood, gradients,
optimizer starts and tolerances, seeds, bootstrap construction and quantiles.

The change is bounded computation work at E2. It does not change the failed
finite-sample coverage diagnostic or complete T09's remaining scientific work.

## Implementation

The GLS step already applies the covariance inverse to the joint matrix
`[X, y]` and checks the resulting numerical residual. Its first columns are
therefore the weighted design needed by the REML gradient. A private immutable
result record retains that array view alongside the estimates, covariance and
precision residual. The existing public function still returns its original
three-value tuple.

`ProfileREML.state` consumes the retained view. It continues to calculate the
weighted residual with the original separate operation, preserving its floating
point evaluation order. Each uncached objective now makes two precision
applications: one for the joint design and outcome, and one for the residual.
The earlier implementation made a third application for the design alone.

The changed implementation paths are
[`crossed_scalable.py`](../src/pelicanbench/crossed_scalable.py) and
[`crossed_reml.py`](../src/pelicanbench/crossed_reml.py). The original dense
candidate, normative statistics module, frozen protocol and qualification plans
are unchanged.

## Verification

The [focused tests](../tests/unit/test_crossed_precision_reuse.py) independently
assemble dense covariance matrices and compare the retained weighted design,
GLS estimates and coefficient covariance. They cover positive and zero random
components, verify the existing public return contract and numerical-residual
rejection, and enforce the two-application work bound. Those six cases and the
existing REML, scalable and reporting tests pass: **45 tests** on Python 3.14.4
and NumPy 2.5.2. Ruff checking and formatting also pass for the implementation
and focused tests.

An actual before/after comparison used the two original modules from commit
`8b26bf77dafff0a82c8a5542e305f331d7f83811`, the revised modules and the same
Python 3.14.4 / NumPy 2.5.2 / SciPy 1.17.0 process. The retained cases are:

| Cases | Fixed input selection | Bootstrap draws per implementation |
| --- | --- | ---: |
| Seven diagnostic settings | First existing seed for each of balanced, imbalanced, repeated, target, zero evaluator variance, heavy-tailed residual and heteroskedastic residual | 19 each |
| Three original repeated-design rejection seeds | 20263227, 20263245 and 20263275 | 0; point estimates only |
| Existing scale allocation | Seed 20269999; 1,152 artifacts and 3,456 ratings | 19 |

All **eleven complete report pairs are byte-identical** after canonical
serialization. This includes coefficients, covariance, intervals, variance
components, input hashes, every bootstrap draw record and every optimizer-start
record. Each implementation completed 152 bootstrap refits. The comparison
covered 8,083 numeric fields with a maximum absolute difference of zero.

These 19-draw cases are regression checks. They do not replace the existing
99-draw coverage diagnostic or the 199-draw scale qualification. Per-case elapsed
times are retained as observations from a shared runtime; they do not qualify a
representative performance budget.

The source-only numerical workflow also imports and computes a finite objective
and gradient under Python 3.12.16 / NumPy 2.3.5 without an installed PelicanBench
distribution. That smoke check verifies the source-import boundary following
the version-authority integration. The historical statsmodels comparison was
not rerun.

## Frozen protocol and retained failure

The first combined receipt returned exit status 1 even though every numerical
comparison succeeded. Concurrent integration edits had changed two frozen
workflow files and `src/pelicanbench/cli.py`. That failed receipt is retained
unchanged, with its original report and journal hashes.

After those unrelated files were restored, a fresh audit confirmed that all 61
files match `benchmark/protocol/v1-study-lock.json`, the lock itself is unchanged,
all replay source and input hashes are unchanged, and all 22 retained report
hashes and the case-journal hash still verify. This acceptance audit reuses the
verified numerical execution; it does not claim that the refits were rerun after
the unrelated file restoration. The separate integration agent reviewed the
implementation diff and independent dense tests without finding a defect.

The [acceptance receipt](evidence/t09-weighted-design-reuse-2026-12-16.json) binds
the baseline revision, sources, cases, tests, failed first receipt, fresh frozen
audit and retained artifact bundle. The full before/after reports, baseline
source and execution records are retained in the run artifact identified by
that receipt. The [replay driver](evidence/t09-weighted-design-reuse-2026-12-16-replay.py)
extracts the two baseline files from the pinned Git revision and checks that the
current candidate is imported from the requested editable source tree.

With the documented project environment installed, SciPy 1.17.0 available as an
optional numerical tool and the baseline Git revision present, reproduce the
bounded comparison from the repository root with a new output directory:

```bash
OPENBLAS_NUM_THREADS=1 python docs/evidence/t09-weighted-design-reuse-2026-12-16-replay.py \
  --root . --output artifacts/t09-weighted-design-reuse-replay
```

The full integrated harness remains a separate receiving gate. The
[reviewed qualification summary](../benchmark/evidence/advisory/t09/crossed-reml-reviewed-summary.json)
continues to record the failed coverage floor, including 17/20 coverage for some
coefficients. Prospective allocation, outcome families and links, interval and
power qualification, multi-model and human data, and independent human
statistical reproduction remain open. All confirmatory, uncertainty-coverage and
empirical-release promotion flags remain false.
