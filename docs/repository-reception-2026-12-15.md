# Repository standards reception: 15 December 2026

[PR #249](https://github.com/edithatogo/pelican-bench/pull/249) was received through
the active branch protections at
`bee3e1cce466e16a0f79fbb9bc6a0d598b0758c5`. Its tree,
`1880a25c539d274db0f8edc4c3caebec77befd23`, exactly matches the independently
reviewed PR head `6a7cfcf449f6fe29207fc9b9cfd506683913c816`.
All eight required PR checks passed and the release retry review was resolved
after the received fix passed its tests. No protection bypass was used.

The final [native harness](evidence/assurance-depth-2026-12-15/release-retry/full-harness.json)
passed 2,154 tests and 58 subtests, with eight explicit test skips. Combined
line-and-branch coverage was 92.42%; branch-only coverage was 86.21%. The receipt
identifies unavailable local tool lanes separately. The received default branch
then passed its [CI](https://github.com/edithatogo/pelican-bench/actions/runs/49570382012),
[quality](https://github.com/edithatogo/pelican-bench/actions/runs/49570381983),
[privacy](https://github.com/edithatogo/pelican-bench/actions/runs/49570382045),
[health](https://github.com/edithatogo/pelican-bench/actions/runs/49570381808)
and [extended assurance](https://github.com/edithatogo/pelican-bench/actions/runs/49570381965)
workflows. The Security audit and dedicated profiler were qualified on the exact
PR head; those workflows do not run on every main-branch push.

The [integration receipt](evidence/repository-reception-2026-12-15/protected-integration.json),
[completed check observations](evidence/repository-reception-2026-12-15/receiving-checks.json),
[public Scorecard result](evidence/repository-reception-2026-12-15/scorecard-public.json)
and [independent FAIR reconciliation](evidence/repository-reception-2026-12-15/fair-reconciliation.json)
retain the supporting values. This reception update changes documentation and
observations; the earlier harness receipts continue to identify their tested
source bytes.

## Community and health results

| Observation | Received result | Interpretation |
| --- | --- | --- |
| GitHub community profile | 100%; Apache-2.0 now recognised; local conduct policy detected | The percentage was already 100% before the work. Complete licence text and substantive guidance are the improvements. |
| Complete bootstrap profile | 15 passed, two not applicable | This broader local inspection is distinct from the seven-control hosted native gate. |
| Hosted native community gate | Seven passed | All seven reports identify local project files. |
| ALint 0.24.0 | 18 passing rules, zero violations or analysis failures | All expected rule identities are present. |
| RepoHealth 0.5.3 | 89/100, all 36 check identities retained | DEP-05 remains skipped/unknown. The score uses file heuristics, not measured safety or scientific validity. |

RepoHealth does not recognise the existing pytest configuration in
`pyproject.toml`, although the actual suite executes. Its branch-protection
indicator also relies on CODEOWNERS presence; the separately inspected active
ruleset establishes the real merge requirements. The original reports are
retained without changing their scores.

## OpenSSF Scorecard

The [Scorecard run](https://github.com/edithatogo/pelican-bench/actions/runs/49570381834)
succeeded, published its public service result, retained SARIF and uploaded the
code-scanning result. The public API identifies the exact received commit above,
engine v5.7.0 and **6.6/10**. This is an observed security-practice score; it is
not OpenSSF Best Practices certification.

| Check group | Published scores | Evidence interpretation |
| --- | --- | --- |
| Maintenance, dependency updater, dangerous workflows, security policy, token permissions, binary artifacts, licence and CI tests | 10 each | The checker found the corresponding controls within its documented scope. |
| Contributors | 6 | A repository-history heuristic. |
| Pinned dependencies | 5 | All 106 detected GitHub Actions are pinned. The report identifies one image without a digest and 26 detected pip commands without hash enforcement; version pins and lockfiles do not erase those observations. |
| Branch protection | 4 | The active ruleset requires an up-to-date PR, eight checks and resolved conversations. The remaining points reflect optional human-approval controls that this single-maintainer profile does not require. |
| Code review | 0 | The checker counted no GitHub approving reviews in its sampled changesets. Recorded independent agent review does not become a GitHub approving review. |
| SAST | 0 | The checker did not recognise SAST on its sampled history. Current CodeQL analyses and Bandit execution have separate actual receipts. |
| Fuzzing | 0 | No recognised fuzzer integration was detected. The repository's executed seeded and Python line-guided campaigns remain separate evidence. |
| Best Practices | 0 | No enrolled passing badge is claimed. |
| Vulnerabilities | 6 | Four orjson advisory IDs require package- and runtime-specific interpretation; see the [received advisory review](#dependency-advisory-review). |
| Packaging and signed releases | -1 each | Unavailable/not detected, not passing results. No release was created during this work. |

The report also flags possibly incomplete shell parsing in
`.github/workflows/openenv-transport.yml:207`. The receiving evidence retains the
public result and this coverage limit. Follow-up
pinning should use verified hashes for bootstrap installers and the remaining
runtime image, with platform qualification. A higher aggregate score cannot
substitute for the existing release and research gates.

## Dependency advisory review

The [independent applicability review](evidence/repository-reception-2026-12-15/orjson-applicability.json)
examined PYSEC-2026-4403, 4404, 4405 and 4406. A bounded, requirements-only OSV
scan reproduced the four IDs in each of three retained historical requirements
snapshots: one records orjson 3.12.0 and two record 3.13.0. Scorecard omits source
locations, so this establishes reproducible historical matches without claiming
to identify its unique internal attribution path.

The current root, OpenEnv and human-reference locks contain no orjson
distribution. The optional runtimes already exclude it and pin the documented
MeteorJSON replacement. Actual hosted root/OpenEnv closure audits passed without
ignored advisories. The shared startup guard checks distribution absence,
replacement versions, import identity, the collision regression and a maintenance
deadline. The retained human-reference qualification's 22 recorded hashes match
the received source and evidence. This review retains the existing mitigation;
it does not claim a new package fix or suppress the historical findings.

The [supported OpenEnv runtime](../hf/openenv/README.md) and
[human-reference runtime](../hf/human-calibration/reference-v2-runtime/README.md)
define the qualified installation paths. Generic dependency-resolving pip
installation and the original, unguarded `hf/human-calibration/app.py` are outside
that safe-runtime claim. The replacement guard rejects startup after 31 May
2027; renewal requires fresh dependency and runtime evidence before that deadline.

## FAIR observations

The [FAIR run](https://github.com/edithatogo/pelican-bench/actions/runs/49570382173)
successfully built and executed howfairis 0.14.2. It reported repository, licence
and citation checks as met, with registry and checklist evidence not detected. It then
exited 1 because the README had no FAIR badge. The separate observation job
succeeded and retained that unsuccessful scan outcome.

| Component | Console result | Limit |
| --- | --- | --- |
| Repository | Met | A public-source check, not a preservation guarantee. |
| Licence | Met | Separate rights still apply to third-party sources and generated artifacts. |
| Registry | Not detected | Detection mainly searches README badge patterns; no verified registry listing is asserted from this result. |
| Citation | Met | CFF and CodeMeta URLs were detected. Their schema and semantic review are separate evidence. |
| Checklist | Not detected | The checker looks for a legacy Core Infrastructure Best Practices badge; it does not inspect every project quality control. |

The action reads the moving public default branch and exposes no exact analysed
commit. Its recent-README warning is a caching heuristic, not proof that stale
content was served. The original machine receipt intentionally leaves component
fields unknown; the independent reconciliation records the console observations
without rewriting that receipt. No badge was added to change the exit status.
The ARDC/FAIR4RS assessment remains provisional and central enrollment remains
requested, with no owner-acceptance transition.

## Deeper assurance and remaining work

The final-head hosted extended suite passed 13 property tests, including ten
generated properties and 9,064 passing generated cases, plus all six fuzz
campaigns covering 1,140 cases. Passing generated cases are not a count of unique
serialized inputs. The dedicated profiler passed all five guard tests and its
fixture workload. Standard and free-threaded runtime qualification preserves all
14 output files across eight passes per runtime. These observations are recorded
alongside their source hashes and independent failure controls.

The retained full mutation campaign remains 3,577 killed of 5,103 tested, with
1,526 survivors. New tests do not establish a new full-campaign score. The
decorated-class generation gap, survivor triage, native-edge fuzz instrumentation,
corpus reduction and representative performance budgets remain explicit work in
the [quality contract](quality-engineering.md).

An HTTP 403 interrupted the final-head Blender download. One failed-job rerun
used the same source URL and official archive checksum, then passed the static
and cycling reference production. Both attempts are retained. This recovery does
not establish the upstream cause or eliminate future service failures.

The [standards adoption matrix](repository-standards.md) continues to track version
authority, F05 release evidence, dependency-writer ownership, preservation,
structured logging and sustained maintenance observations. Scientific calibration,
rights admission and release acceptance were not advanced by repository-health
results.
