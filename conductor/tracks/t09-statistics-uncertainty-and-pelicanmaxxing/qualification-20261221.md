# T09 portable recount and retained native replay — 21 December 2026

## Decision and source

T09 remains **E2 / P2 partial / P3 planned**. The bounded reporting defect is
repaired and the completed native statistical replays are retained. Finite-sample
coverage, prospective power, actual allocation and empirical acceptance remain
open. The [20 December handoff](./qualification-20261220.md) retains the full
scientific findings and missing inputs.

Current main was reconciled at `6700393b234adc7569ee4e89fbe1d5c6ac94e639`. Its
incoming change from the earlier base is the remaining-track planning document;
it does not overlap T09's implementation. [PR #282](https://github.com/edithatogo/pelican-bench/pull/282)
remains the single T09 candidate.

The reviewed code commit is
[`b212a9ae35a5a8984ed6826bc992a1944db476bf`](https://github.com/edithatogo/pelican-bench/commit/b212a9ae35a5a8984ed6826bc992a1944db476bf).
Local execution used commit `25a1762f8dbbd41a015fd7203f3a792751f9ff0f`.
Both commits have exactly the same tree,
`f93daea72fef2e64944ad8e62684b17a7c038a7a`. Git push lacked authentication in
this environment, so the existing GitHub connector stored the reviewed blobs and
verified the complete tree before updating the existing branch. No credential
was created. Native receipts distinguish these commit identities explicitly.

## Portability repair

The previous macOS clean-clone run rejected the retained coverage recount because
the whole coefficient dictionary required binary equality. Its 18/20
`interface_class[occupy]` cell had the same count and acceptance decision, but the
Wilson endpoints differed by one floating-point unit:

| Endpoint | Retained value | macOS reconstruction |
| --- | ---: | ---: |
| Lower | 0.6989663547715128 | 0.6989663547715129 |
| Upper | 0.9721335187862319 | 0.9721335187862318 |

The existing Wilson calculation is reused. Only comparison of its two derived
endpoints permits an absolute reconstruction allowance of `8 * math.ulp(1.0)`
(`1.7763568394002505e-15`), with zero relative tolerance. Shapes and finite
probability values are validated. Every other coefficient field and key remains
exact, including counts, ratios and the recomputed acceptance Boolean.

There is no tolerance in the coverage acceptance inequalities. A controlled
regression proves that even a one-unit change that crosses nominal coverage is
rejected when the acceptance decision differs. The archive, member, manifest and
plan digests, estimator, seeds, thresholds and frozen index remain unchanged.

## Actual verification

| Check | Observed result |
| --- | --- |
| New regressions before repair | One failed, two passed; the one-unit reconstruction reproduced the defect |
| Focused T09 suite after repair | 18 passed in 4.76 seconds |
| Complete unchanged local harness | Exit 0 and `HARNESS_OK` |
| Primary full test phase | 2,769 passed, six skipped, 11 subtests passed; 92.54% code coverage against the unchanged 90% gate |
| Separately executed test categories | All 11 passed |
| Available quality tools | Ruff, Ty and Pyright passed; type completeness 92.5% |
| Retained-coverage CLI | Completed with evidence validation true and statistical coverage false |
| Analysis-qualification CLI | Completed with input validation true and scientific acceptance false |
| Pinned statsmodels 0.14.6 comparison | All seven unchanged cases passed; 50.01 seconds |
| Unchanged scale case | 3,456 ratings, 1,152 artifacts, 199/199 refits; 165.76 seconds and 98.18 MiB peak memory |

The scale result meets its unchanged 300-second and 512-MiB limits. It is the
existing identifiable synthetic allocation with replication within evaluator
families. It does not establish estimability of the actual prospective allocation
with one evaluator per fixed family.

The main local runtime was CPython 3.14.11 with the unchanged project lock and
uv 0.13.15. Reference and scale execution used the already declared CPython 3.12.16
environment and pinned reference requirements, including NumPy 2.3.5 and SciPy
1.17.0. No dependency declaration or project lock changed.

Local skips are retained in the receipt: the live archive-privacy lane, optional
SHACL engine and optional native mutation runtime were unavailable. Vale, Cargo,
Mojo, nightly Rust, free-threaded Python and Entire were unavailable locally.
These skips do not qualify those tools or campaigns. Hosted Rust and ontology
checks have separate successful receipts below.

The recount still contains **65 coefficient-by-setting cells, with 16 failed
cells at 17/20 coverage**. The original 140-dataset acceptance simulation was not
rerun or tuned. Prospective power still lacks six assumptions; the frozen index
negative control and the role-specific nonidentification remain. No human or
model observations were admitted.

## Hosted code-commit evidence

All eight configured required contexts succeeded on the code commit `b212a9a`.
The [Python CI job](https://github.com/edithatogo/pelican-bench/actions/runs/50733028231/job/156551082238)
ran the full unchanged harness and retained its original evidence. The
[Linux clean clone](https://github.com/edithatogo/pelican-bench/actions/runs/50733028214/job/156551081589),
[macOS clean clone](https://github.com/edithatogo/pelican-bench/actions/runs/50733028214/job/156551081387)
and [cross-platform comparison](https://github.com/edithatogo/pelican-bench/actions/runs/50733028214/job/156555450536)
all passed. This closes the observed macOS recount defect on that code commit.

Eight workflows succeeded; the remaining
[native replay job](https://github.com/edithatogo/pelican-bench/actions/runs/50733028227/job/156551081651)
failed at the existing three-discrepancy replay step. This shared work is already
owned by [T17 PR #277](https://github.com/edithatogo/pelican-bench/pull/277), observed
at `4945faccafe66c184d2ee499c4ed296e1f3a01bb`. Its native replay was also unqualified.
The full native mutation campaign was skipped in the successful mutation
workflow; smoke/source-mutation success does not close that campaign.

These observations qualify the named code commit only. The final evidence-only
head needs its own checks, and receiving-main verification remains with the
designated integrator. No merge, pruning, archival or shared runner repair is
included in T09's increment.

## Retained execution package and reproduction

[session-review.json](../../../benchmark/evidence/advisory/t09/qualification-20261221/session-review.json)
records source identities, independent agent review, actual results, unresolved
owners, archive identity and every member digest.
[execution.zip](../../../benchmark/evidence/advisory/t09/qualification-20261221/execution.zip)
contains 22 complete reports, journals and logs, including the standalone outputs
that were missing from the previous session. The earlier interrupted attempts
and original negative simulations are preserved unchanged.

Use the [existing reproduction commands](./qualification-20261220.md#reproduction)
from a checkout of the reviewed code or its evidence-only successor. Every output
path must be new. For an exact interpreter selection, use
`uv sync --locked --extra dev --python 3.14.11`; the separate reference environment
uses `uv venv --python 3.12.16` and
`benchmark/qualification/t09-reml-reference-requirements.txt`. The archive's
`execution-commands.json` records the actual command lines and exit codes.

The coverage and analysis CLIs return zero when evidence verification completes;
their scientific acceptance fields remain false. Agent source review and
independent-library numerical comparisons do not constitute independent human
statistical reproduction.

## Coordinator handoff

| Remaining gate | Responsible owner and next action |
| --- | --- |
| Shared native replay and campaign | T17 qualifies its existing repair; the incumbent integrator verifies the final combined candidate and receiving main |
| Final evidence-only head | Observe the exact head's required checks; keep the draft and failed gate visible |
| Finite-sample inference, power and adjusted index | T09 and steward-appointed statistician agree outcome links, estimands, independent evaluation protocol and compatibility amendment |
| Prospective evaluator allocation | T07 with T09 supplies an identifiable, approved role-specific design |
| Task and model observations | T08/T10 supplies admitted task/allocation commitments, qualified endpoints and reconciled actual model attempts |
| Human observations | T27 with T26 supplies approved collection and admitted blinded responses |
| Independent empirical reproduction | Benchmark steward appoints the qualified independent reviewer or team |

T07 PR #286 and T08 PR #273 remain draft preparation at the inspected heads; they
provide no admitted empirical observations that close these T09 gates. Integration
readiness and scientific acceptance remain false.
