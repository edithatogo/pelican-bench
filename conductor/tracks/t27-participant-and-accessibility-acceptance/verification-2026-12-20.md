# T27 engineering verification — 20 December 2026

## Source and scope

Base: `06713ef8a630492d5d27075365a7b7fec863acd3`, fresh remote-main clone and
isolated worktree `fix/t27-accessibility-acceptance-20261220`. The live T27 issues
[#244](https://github.com/edithatogo/pelican-bench/issues/244),
[#243](https://github.com/edithatogo/pelican-bench/issues/243) and
[#242](https://github.com/edithatogo/pelican-bench/issues/242) agree with P0–P2
complete, P3 partial and E2. There was no open PR at initial reconciliation;
subsequent #268 (dispatch plan) and #269 (T21) do not own these paths.

The repository-local Conductor implement/review skills and Ponytail full govern
this change. Reuse the existing Chromium checker, synthetic loopback launcher,
consent/assignment/response/recovery/withdrawal service and the current hosted
OpenEnv qualification lane. No dependency, consent mechanism, production adapter,
normative scorer or new orchestration is added. Shared registry, generated views,
metadata phase/evidence states and inherited originals remain unchanged.

## Execution record

This draft is not a passing qualification receipt. Preserve each attempt separately.

| Check / attempt | Actual outcome |
| --- | --- |
| Repository-local Conductor submodule | Initialized at pinned `6e8f9a860bcdd6a2c423473c12e745200688c633`. |
| Initial checker lint/format | Ruff format and Ruff check passed before the later receipt-strengthening changes. These results do not qualify the later source. |
| Preparation packet | Separate author verified 13 local links and whitespace. No human review occurred. |
| Local browser attempt 01 | Failed at `BrowserType.launch` with `TargetClosedError`, before any browser check. Receipt reported `passed: false`, empty checks, and no participant execution. Do not classify this as an accessibility failure or pass. |
| Local focused pytest attempt | Started, but the executor disconnected before any completed result was retrieved. No pass or test count is claimed. |
| Local environment | Repeated exec-server disconnections/502 responses prevented dependable continuation. The existing free public GitHub workflow is the fallback; only generated fictional data may run there. |
| Entire | CLI unavailable locally; no Entire checkpoint is claimed. |
| Final source, browser, full harness and protected checks | Pending actual execution. Results must bind the exact source revision. |

The later source explicitly records all three response-stage names, requires a
fully visible focused control and checks that clipboard permission is denied
before exercising the native copy fallback. These additions still need execution.

## Independent review and acceptance boundary

An independent agent reviewed the initial patch and preparation packet without
editing them and reported no material static finding. That review remains
engineering-only and does not establish native execution, human-study approval,
participant co-design or assistive-technology usability. Final-source review and
actual test receipts remain required before the implementation handoff.

Only sanitized technical receipts belong here. The generated private demonstration
store, handoff capabilities, preparation mappings and response files must not be
copied into this directory or public workflow artifacts. Historical evidence remains
unaltered. CSS zoom/text enlargement is distinct from native browser zoom. DOM
accessible names and live-region attributes do not prove screen-reader speech,
whole-site WCAG conformance or human usability.

The [acceptance materials](acceptance-materials.md#acceptance-handoff-and-open-gates)
name the remaining evidence, accountable roles and next actions. T27 P3, recruitment,
production collection, independent human review and stable release remain open.
Merge, receiving-main checks, branch pruning and archival belong to the designated
integrator.

## Subsequent verified engineering results

Implementation commit: [`19eb7a2485e053737916b05f028e0e1814759f47`](https://github.com/edithatogo/pelican-bench/commit/19eb7a2485e053737916b05f028e0e1814759f47),
tree `a9321bb407d8b56efbbe2915bca302376c0df933`, in
[PR #279](https://github.com/edithatogo/pelican-bench/pull/279).
The local candidate was staged on the original base; its five candidate file
blobs were independently compared with this published commit and all matched.
Do not interpret a local base-HEAD identifier as a clean-clone execution of the
published commit.

| Check / later attempt | Actual result |
| --- | --- |
| Final checker Ruff check and format | Passed; formatter left the published checker unchanged. |
| Generated issue manifest | Passed: 28 tracks, 112 phases and five release blockers. |
| Generated Conductor views | Passed: registry and status views are current. |
| Focused attempt 03 | 15 passed and 11 subtests passed; exit 0, 0.09 seconds. |
| Broader focused attempt 04 | **153 passed, 11 subtests passed**, no failures/skips; exit 0, 78.30 seconds. |
| Full unchanged harness attempt 01 | **Incomplete/failed, exit 137**: pytest was killed, with no completed-suite result or `HARNESS_OK`. |
| Full unchanged harness attempt 02 | **Incomplete/failed, exit 137**: pytest was again killed, with no completed-suite result or `HARNESS_OK`. Thread limits did not resolve the full-harness gate. |
| Local browser diagnostic | The system wrapper cannot execute `/usr/lib/chromium/chromium` because the binary is absent; native launch exits 127. |
| Existing Playwright browser installer | Failed with HTTP 403 from its download endpoint; no local browser execution is claimed. |

The small and broader focused retries used Python 3.14.11 from the locked
project development environment, with `OPENBLAS_NUM_THREADS=1` and
`OMP_NUM_THREADS=1`. The second full harness used those same limits without
changing any selector, assertion, threshold or required gate. Neither killed
harness is a pass, and no cause for the termination is inferred here. The earlier
focused attempts with interrupted tool sessions have no completed result and are
not counted.

The exact broader focused command was:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m pytest -q \
  tests/unit/test_human_reference.py \
  tests/unit/test_human_reference_runtime.py \
  tests/integration/test_human_collection_v2.py \
  tests/integration/test_human_collection_http_v2.py \
  tests/integration/test_human_collection_operations_v2.py \
  tests/contract/test_qualification_checks.py
```

Retain the original [failed browser receipt](evidence/browser-local-attempt-01.json)
separately. It binds the earlier checker variant; no browser check ran before that
launch failure. The current checker is bound by SHA-256
`cdfead5d2ff4a2b41cab80efe6c93ce507b47acff6b073a76918cf2d21a5fd2a`.

### Exact-source independent agent review

The independent Conductor reviewer verified the published commit, parent, tree,
all five Git blob identities, Python AST syntax and staged whitespace. It found
no material static issue. The final checker includes actual Tab/Shift+Tab before
focus assertions, full viewport intersection, explicitly denied clipboard access,
and named checks for all three response stages. The preparation packet SHA-256 is
`b77ba206823182173a6fa3381cd93ca77f65c4fa5c0923e39623d4a912cc308e`.

The reviewer performed no browser/full-harness execution and no human-study review.
There was no corrective code change after this final static review. The forget
control check runs after withdrawal; it proves keyboard activation and focus
return, not an additional populated-session retention experiment.

### Concurrent dependency reconciliation

[T26 PR #281](https://github.com/edithatogo/pelican-bench/pull/281), inspected at
`79d84d6c4a418b4c8a18313949f827b02c86b8e1`, changes one operations/HTTP integration
test and T26-owned records. It does not change the collection UI, this checker or
T27 records, and is not received by this PR. Its production qualification remains
open. T27 reuses that ownership boundary rather than duplicating its work. T07
analysis and the T14 exact-hash rating gate remain as stated in the materials.

### Integration gate

The existing [OpenEnv/browser workflow](https://github.com/edithatogo/pelican-bench/actions/runs/50621129124)
and [full CI workflow](https://github.com/edithatogo/pelican-bench/actions/runs/50621129158)
were queued for the implementation commit at the last inspected checkpoint.
Queued or configured jobs are not results. A later record-only commit requires
its own applicable hosted checks; current PR head and run source must be read
before acceptance. The checker source itself is unchanged by this evidence update.

**Not ready for independent integration yet.** The T27 implementation owner must
receive a passing current-source native browser receipt, the complete unchanged
harness and required protected checks, and address any actual failure. Only then
should the designated integrator consider merging. The participant, native AT,
production and stable P3 criteria remain separate and open even after engineering
checks pass. No issue is closed and no phase/evidence status is promoted.
