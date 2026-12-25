# T09-WP01: finite-sample inference alternatives — 21 December 2026

**Advisory candidate only.** T09 remains E2 / P2 partial / P3 planned. No
method is selected, no coverage qualification is claimed, and none of the
61 frozen inputs, original acceptance results or promotion flags change.

## Candidate and scope

Parent `8c3f17fbd49ee977bc899e50f38bca0e42c5bdc7` is the existing reviewed draft #282.
Observed main `b5460a87cfdc63ae0df83a93be85f017f528c150` differs from
the last T09 baseline only by the T22 plan change. This successor is prepared
without moving the PR branch: the full checkout and locked toolchain were
unavailable locally. The incumbent integrator retains branch reception and review.

The advisory scripts compare normal, residual-df t, expected-information
Satterthwaite, percentile, basic, equal-tailed bootstrap-t, absolute bootstrap-t,
and BC intervals from common refits. BC is not BCa; Kenward–Roger is not implemented.
Satterthwaite is bounded to 256 rows and interior estimable variance components;
ill-conditioned information or normal matrices reject. The actual grouped
REML path reuses the existing design and estimator; that path is not yet
executed. No new project dependencies or optimizer settings are introduced.

## Observed local evidence

The isolated Python 3.13.5 / NumPy 2.3.5 / SciPy 1.17.0 environment passed 17
focused tests, including an independently constructed contrast-space
information and finite-difference gradient comparison. The repository's locked
Python 3.14 harness, Ruff and independent agent review were not observed.
The initial test-first missing-module failure and final 17-pass log are retained
in the separately delivered local execution package.

Two analytic Gaussian controls each used 2,000 outer draws and 399 bootstrap
refits (4,000 datasets, 1,596,000 refits). Revision 1 had overlapping reference
setting seed ranges; its evidence remains retained. Revision 2 uses disjoint
ranges; revision 3 reserves the inherited auxiliary generator noise streams and
adds journal source/seed binding. Revision 3 repeats the corrected reference
seeds solely to verify reproducibility, not as independent evaluation.

| Method | 12 independent units | Six independent group means |
| --- | ---: | ---: |
| Normal | 92.15% | 88.90% |
| Exact t | 94.80% | 94.75% |
| Percentile | 91.30% | 88.75% |
| Basic | 91.30% | 88.30% |
| Bootstrap-t | 93.95% | 93.85% |
| Absolute bootstrap-t | 94.00% | 94.40% |
| Bias-corrected | 91.35% | 88.25% |

The Gaussian controls do not evaluate fitted Satterthwaite coverage.
Its mathematical controls pass; the coverage experiment is not a qualification
of the crossed estimator. The final reference execution took 10.345 seconds
and 143.66 MiB peak RSS. Journal SHA-256:
`b8f41e725cee5801f9b61af7b349bb62539e82ee2893023eb2073addc45fcbc4`.

A separate independent statsmodels 0.14.6 crossed mixed-model smoke used
48 ratings per dataset, balanced and heteroskedastic cases, four outer datasets
per setting, 39 requested refits each. Eight point fits converged; 280 of
312 refits succeeded. Only one dataset supplied at least 38 of 39 successful
refits, the unchanged 95% minimum. All seven other datasets have unavailable
bootstrap intervals. Satterthwaite was available in the eight point fits;
this tiny development smoke cannot establish nominal coverage. It used the
revision-2 interval/verification sources and retained all optimizer warnings
and failures. Elapsed 9.564 seconds. Journal SHA-256:
`98f8a17da433c9f327b7519c6a721b8372d6cd25758d09a7123b57aa112efca9`.

## Exact tested candidate

| Path | SHA-256 |
| --- | --- |
| scripts/t09_interval_alternatives.py | c8b30296784f3ad9d909247bb96d77999cdf140f73d155d56aa6db02f1ed9a06 |
| scripts/verify_t09_inference_alternatives.py | 921c6308454237c76ef99ee2da30c5586d572060a5b776575552c0681ab91d0b |
| benchmark/qualification/t09-wp01-inference-alternatives-plan.json | ef847355be85c9a291951164b8db34281ed810a525a9c0697e9fdab914186ff2 |
| tests/unit/test_t09_interval_alternatives.py | f14db6271a41db9b1b2fe964e1c996bd995b038caa0e6529f134b45d0476443d |

Complete raw journals, initial and corrected source versions, plans, logs,
portable patch and manifest are retained in the local execution ZIP delivered
to the owner in the chat. The ZIP is not claimed uploaded to GitHub.
Its SHA-256 is
`6c0383f75b90a2f79b74ef53d7c607457f9b15acd846a6a5ab03f0614996555f`.

## Remaining acceptance and reproduction

In the existing pinned reference runtime, with `PYTHONPATH=src` and one BLAS
thread, run the new focused tests, then the seven predeclared smoke shards and
development shards using
`scripts/verify_t09_inference_alternatives.py --stage smoke --setting balanced --output artifacts/t09-wp01/smoke-balanced`
and corresponding new directories and stage/setting combinations. Do not
re-use output directories or select favourable draws. Preserve all failures.
Run the unchanged locked native harness and obtain independent Conductor review
before attaching a reviewed successor to #282. No source/branch update or
receiving-main CI is inferred from this prepared candidate.

Independent statistical qualification remains a separate stage: agree estimands,
boundary treatment, precision and resource budget; lock an independently reviewed
method and previously unexamined evaluation seeds. The proposed 2,000 outer
draws per setting with 1,999 refits is not a completed or approved computational
campaign. Preserve the old 16/65 failed coverage cells and original thresholds.
This preparation does not close WP01 scientific acceptance or any other T09
empirical, integration or operational gate.
