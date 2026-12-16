# Repository maintenance

PelicanBench consumes the shared repository standards for dependency PRs,
deterministic PR diagnosis, conflict preparation and coding-agent handoffs.
T20 owns this integration. Its installation does not establish sustained
operational maturity or change a benchmark release criterion.

## Installed responsibilities

| Responsibility | Owner and behaviour |
| --- | --- |
| Dependency discovery, updates and rebasing | The existing Renovate App, using `github>edithatogo/renovate-config` with the local restrictions below. |
| Eligible dependency merges | GitHub native PR auto-merge, requested by Renovate and subject to the existing strict required checks. |
| Current PR assessment | The pinned `repository-standards/scripts/pr_integration_plan.py` policy, called by `scripts/repository_maintenance.py`. |
| CI failure diagnosis | The pinned `repository-standards/scripts/public_ci_failure_intake.py` collector. It reads metadata without downloading logs or executing PR content. |
| Conflict preparation | The pinned reusable conflict workflow. It prepares at most two isolated proposals and has read permissions only. |
| Coding-agent work | A bounded, source-bound work queue and the local `repository-maintenance` skill. An authorized agent performs implementation and an independent agent reviews material changes. |

The source lock is [`.github/repository-maintenance.json`](../.github/repository-maintenance.json).
The current reviewed maintenance source is
[`9459504b611beb7d1b6f35a0e36955ec6bf13131`](https://github.com/edithatogo/repository-standards/tree/9459504b611beb7d1b6f35a0e36955ec6bf13131).
The 16 December 2026 refresh selects the first received revision containing
[the reusable workflow identity guard](https://github.com/edithatogo/repository-standards/pull/496).
The guard binds `standards_revision` to the executing job's `workflow_sha` and
checks its workflow repository, path and ref. The consumed planner and intake
entrypoints retain their reviewed bytes, and the observer retains read-only
permissions and its existing work limits.

The initial integration used
[`6b9674be130517fcad26ee6225bb2f9c1c6fe5af`](https://github.com/edithatogo/repository-standards/tree/6b9674be130517fcad26ee6225bb2f9c1c6fe5af).
Its dated receipts retain that historical source and scope. This refresh requires
its own exact-source qualification and receiving observations.

The central [agentic development contract](https://github.com/edithatogo/repository-standards/blob/9459504b611beb7d1b6f35a0e36955ec6bf13131/docs/agentic-development.md)
and [solo-maintainer profile](https://github.com/edithatogo/repository-standards/blob/9459504b611beb7d1b6f35a0e36955ec6bf13131/profiles/agentic-solo.json)
define one writer per overlapping path, independent agent review, bounded repair,
verification of the reviewed commit and receiving-main verification. They require
zero additional human approving reviews for ordinary engineering work.

## Automatic operation

The repository-maintenance workflow runs at minutes 11 and 41 of each hour,
after pushes to `main`, and after the named native CI workflows complete.
GitHub may delay scheduled jobs. Manual **Run workflow** also performs the same
read-only assessment. PR events validate the integration; they do not execute
the observer with PR-supplied code.

The observer reads the current default branch and live provider metadata. Its
artifact records source revisions, enumeration completeness, PR dispositions,
CI observations and up to two agent work items. Drafts, forks, nondefault bases,
hold labels and requested changes remain held. Missing, changed or incomplete
provider observations cannot become a clean bill of health. Unknown mergeability
waits for a later observation. Failed tests are diagnosed; a successful retry is
not fabricated from the earlier run.

The intake has a fixed request budget, so a separate advisory cursor rotates
attention through eligible PR numbers across observations. Each cycle fixes its
highest PR number so a stream of new PRs cannot indefinitely postpone the next
turn for older PRs. The observer restores only that scheduling position and cycle
limit from its own previous successful main-run artifact, with bounded provider
lookups and archive validation. It obtains fresh inventory
and uses at most two central intake calls, each limited to 32 requests. The chosen
PR receives priority in the bounded handoff queue. No earlier CI result is restored
as current evidence, and the scheduling hint is not a collector publication or a
proof of diagnostic completeness. Missing or invalid cursor data starts a fresh
rotation and is recorded explicitly.

The conflict observer runs daily at 03:23 UTC and after the same named CI
workflows and main pushes. Both observers exclude each other from their event
lists, preventing a workflow-completion loop. They have no inherited secrets,
write token or model endpoint. They execute the reviewed central tooling and
default-branch adapter, not files from a PR head.

The previous `pull_request_target` trigger failed before starting a job because
of GitHub's public-repository event policy. The
[observed failure](https://github.com/edithatogo/pelican-bench/actions/runs/49524929108)
is addressed by using supported push, completed-CI, schedule and dispatch events.
No event-policy exception is needed.

## Dependency PR policy

Renovate is the intended owner of dependency-update PRs. Browser inspection on
15 December 2026 also found GitHub's Dependabot security updates and grouped
security updates enabled. There is no Dependabot version-update configuration,
but that does not disable the hosted security-update writer. This overlap must
be reconciled after Renovate's actual vulnerability intake is verified; alerts
and protection remain enabled meanwhile. Track the acceptance requirement in
[repository standards](repository-standards.md#further-standards-that-apply).

The existing read-only reusable configuration validator remains in place.
The shared preset adds behind-base
rebasing, vulnerability discovery and platform auto-merge support. Local policy
retains immutable action pins, a seven-day release age and the weekly schedule.
The scheduling timezone is Australia/Brisbane.

Automatic merge eligibility is limited to patch and pin updates for the named
Python quality tools in `renovate.json`: coverage, Hypothesis, basedpyright,
mutmut, pytest and its listed plugins, Ruff and ty. A blanket local rule disables
the broader inherited auto-merge policy before that explicit allowlist is applied.
The allowlist applies only to the root `pyproject.toml` optional dependencies.
Major updates, runtime libraries, renderers, workflow actions, Conductor and
other submodules, and lockfile-only maintenance require review. These changes
can affect benchmark comparability or workflow authority even when their version
increment is small.

GitHub ruleset
[`29489015`](https://github.com/edithatogo/pelican-bench/rules/29489015)
requires an up-to-date PR and these GitHub Actions checks: `python (3.14)`,
`python-quality`, `installed-wheel`, `privacy-and-secrets`, `renderer-bridge`,
`rust`, `audit` and `ontology-shacl`. It has zero required approving reviews,
requires conversation resolution, has no bypass actors, and blocks deletion and force pushes. It remains the merge
authority. A maintenance artifact or model recommendation is not a substitute
for these checks.

Hold labels govern the observer and agent queue. They are not GitHub native
merge blockers. To hold an eligible dependency PR, first disable its native
auto-merge and convert it to a draft, then add the hold label. Keep the PR in
draft until the hold is explicitly lifted; verify that it remains a draft after
any Renovate update. Conversation resolution was enabled and verified in the
ruleset on 15 December 2026, so unresolved inline review conversations also block
native merging. This does not make a label alone a native merge blocker.

## Coding-agent operation

Use [the repository-maintenance skill](../.agents/skills/repository-maintenance/SKILL.md)
with the latest successful maintenance artifact. The agent refreshes current
main, PR identity, checks, reviews and holds before acting. An artifact is a
starting point; its age does not create permission to apply it to a different
head or base. Existing authorization to work on the repository continues to
apply.

The worker selects one coherent work package, declares owned paths, uses an
isolated branch and performs at most two repair iterations before recording a
specific remaining blocker. It uses the existing Conductor implement/review
protocols, reproduces the relevant failure, runs the harness, receives independent
agent review and verifies required checks on the final reviewed commit. The
receiving main branch is checked after a permitted merge. A second human
maintainer is not introduced.

Agents must preserve held and sealed evidence, rights decisions, scientific
promotion decisions, normative tasks, rubrics, scorers and frozen protocols.
They may prepare a separately reviewed proposal where needed; a maintenance
classification cannot promote that proposal or weaken a failed test.

The current shared
[local AI review lane](https://github.com/edithatogo/repository-standards/blob/9459504b611beb7d1b6f35a0e36955ec6bf13131/docs/local-ai-pr-review-standard.md)
is shadow-only and has no admitted background worker. The installed queue marks
agent execution as `not_executed`. It does not start inference, create an API
subscription, repair arbitrary PRs or grant a model merge authority. Its review
and remediation protocol is usable by an authorized interactive coding agent.
Unattended inference needs a separately implemented and qualified worker.

The central branch-updater workflow and central startup-retry workflow also have
their own commissioning and repository restrictions. This installation does not
copy them into a new writer, provision their credentials or claim estate-wide
write activation. Renovate handles its own branches; other branches are handled
by the authorized agent through the normal PR process.

## Updating and verifying the integration

### Conductor skill updates

Renovate already tracks `.agents/plugins/conductor` as a Git submodule. Its
update PR is a candidate: the upstream snapshot and the six repository-owned
skill adaptations must be reconciled together. The existing harness rejects a
gitlink-only update or a change that merely stamps new metadata over stale or
unreviewed adapter bytes.

Use `bash scripts/refresh_conductor.sh --proposal` on the candidate branch.
The existing helper initializes the indexed Git dependency and prints a read-only
comparison against `.conductor/vendor/UPSTREAM.lock.json`. It does not refresh a
moving branch, overwrite adaptations or accept its own proposal. Compare the
upstream diff, preserve local requirements, reconcile the six adapters, and
obtain independent agent review under the existing authorization. Record the
exact source and adapter hashes and the actual review in one PR. Follow
[Conductor provenance](../.conductor/vendor/UPSTREAM.md) for the lock and receipt
contract. No additional human approval is introduced for this engineering work.

Run `python scripts/sync_conductor_install.py --check`, the focused installation
tests and the full harness. The accepted source, adapters and review receipt
must agree before merging. A pending review remains a failing guard. Repository
verification does not establish the version of any separate global or
marketplace-installed skill.

### Resolver bootstrap updates

The `pip_requirements` manager is limited to the current uv bootstrap requirement;
historical requirements evidence remains outside its update scope. Related PyPI
and resolver-container candidates are grouped with automatic merge disabled.
Use [the bootstrap proposal procedure](bootstrap-updates.md) to prepare coherent
wheel hashes, image identities, the deployment guard and provenance. The helper
does not write to the checkout or authenticate the origin of supplied metadata.
Actual source retrieval, independent review, hosted qualification and current
dependency-writer commissioning remain separate requirements.

### Shared maintenance source

Update the standards commit in the lock, the conflict workflow's `uses` and
`standards_revision`, both central checkouts in the maintenance workflow, and
the pinned central-source test fixture as one reviewed change. Contract tests
reject a mismatched source. Renovate is
disabled only for the coupled standards reference in these two workflow files,
so it cannot update one half of that binding. Other dependency discovery remains
enabled.

Run the focused maintenance contract tests, the pinned central planner/intake
and conflict contracts, the reusable workflow identity-guard tests, and the
complete `bash scripts/harness.sh`. The maintenance PR-validation
job exercises the central source alongside the consumer adapter. Check hosted
results and the receiving observer artifact before describing the scheduled
installation as observed. Verify the actual consumer conflict run's source guard
against the pinned workflow SHA and identity, and the maintenance receipt's
current source and standards revisions. Operational history and an actual eligible future
Renovate merge require their own evidence.

To stop observations, disable the two observer workflows in GitHub Actions.
To stop eligible dependency auto-merges, set the final quality-tool allowlist's
`automerge` value to `false` through a reviewed PR. This does not remove the
repository's CI or branch rules.
