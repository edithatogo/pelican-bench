# Contributing to PelicanBench

Evidence-backed bug reports, scorer challenges, documentation fixes and research
proposals are welcome. PelicanBench is a research alpha maintained by one
accountable developer with automated checks and independent agent review for
material changes. Participation follows [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

## Choose a contribution

Use the [issue chooser](https://github.com/edithatogo/pelican-bench/issues/new/choose)
for bugs, features, documentation or scorer challenges. Search existing issues
and [Conductor tracks](conductor/tracks.md) first. For a substantial change,
identify the problem, scope and acceptance evidence before implementation.
Usage questions belong in [Discussions](https://github.com/edithatogo/pelican-bench/discussions/categories/q-a).
GitHub currently restricts issue and PR creation to collaborators. If your
account cannot open either, start a Q&A discussion where available, describing
the problem or proposed contribution so the maintainer can arrange the next
step. Follow the access options GitHub displays for your account.

Good first contributions include clarifying setup, supplying a minimal public
regression case and identifying broken documentation links.
See [SUPPORT.md](SUPPORT.md) for help and private reporting routes.

## Set up a development branch

Follow the [README quick start](README.md#quick-start), including the pinned
submodule and locked development dependencies. Then create a focused branch:

```bash
git switch -c fix/short-description
```

Read [AGENTS.md](AGENTS.md), [conductor/index.md](conductor/index.md), the
[workflow](conductor/workflow.md) and the affected track specification/plan.
Keep one writer per overlapping path when multiple agents are involved.

`BOOTSTRAP_LOCAL.sh` is an optional repository-administration helper. It installs
the reviewed uv wheel with hash enforcement, syncs the locked Python 3.14
environment and runs verification. It preserves the current branch and `origin`
by default. Git pushes and adding a missing `origin` require
`PELICANBENCH_APPLY_REMOTE=1`, with the current branch and any existing `origin`
matching the requested configuration. Use the explicit setup above for ordinary
contributions.

## Testing and verification

Keep one coherent purpose per change. Add a regression test for changed
behaviour, use synthetic or rights-cleared fixtures, and update affected
instructions. Run focused tests and then the repository gate:

```bash
uv run --locked --extra dev bash scripts/harness.sh
```

Record the commands, commit and outcomes. Missing optional analyzers remain
visible in the log; a local pass does not substitute for required hosted checks.
See [quality engineering](docs/quality-engineering.md) and
[reproducible environments](docs/reproducible-environments.md) for coverage,
typing, renderer and dependency requirements.

When authoritative Conductor metadata changes, regenerate and check its views:

```bash
uv run --locked --extra dev python scripts/generate_issue_manifest.py
uv run --locked --extra dev python scripts/generate_conductor_docs.py
uv run --locked --extra dev python scripts/generate_issue_manifest.py --check
uv run --locked --extra dev python scripts/generate_conductor_docs.py --check
uv run --locked --extra dev python scripts/sync_github_issues.py --summary-only
```

The final command previews the issue graph. An authorized maintainer performs
remote synchronization after reviewing the intended changes; routine setup does
not write to GitHub or publish artifacts.

## Preserve research contracts

Scorer changes need before/after results on the public regression set and a
score-comparability declaration. Task, ontology, rubric, eligibility and
benchmark-promotion changes follow [GOVERNANCE.md](GOVERNANCE.md), including the
applicable decision record, contamination assessment and human promotion decision.
Engineering completion does not establish human calibration, prospective
acceptance or independent reproduction.

Keep sealed tasks, credentials, private participant records and rights-restricted
media out of issues, PRs and CI artifacts. Public availability is not a licence;
consult the [rights ledger](data/sources/rights-ledger.json) and preserve
third-party notices. Report vulnerabilities through [SECURITY.md](SECURITY.md).

Renovate is the sole dependency updater. Review lockfile changes and preserve
renderer/protocol bindings; do not add a competing update bot or weaken a test,
threshold or protection to obtain a pass.

## Submitting pull requests

Use conventional commits and the PR template. Explain the problem, resulting
behaviour, affected track, verification evidence and remaining limitations.
Inspect the diff and push only the intended branch. If agents helped, identify
their role and the independent review performed; the submitted change still
needs accountable review and observed verification.

Link related issues and use a closing keyword only when the issue's acceptance
criteria are satisfied. A completed engineering work package must not close a
linked empirical or release-acceptance requirement without its own evidence.

Before integration, refresh the base and final PR head, resolve material review
findings, and inspect required hosted checks, coverage and relevant dependency
results. After a permitted merge, verify receiving-main results and reconcile
the track evidence. The [maintenance runbook](docs/repository-maintenance.md)
defines bounded repair and source-binding rules.

Ordinary engineering changes do not require a second human maintainer. Existing
scientific, rights, publication and sealed-data authorization requirements still
apply. Tests on an earlier head do not qualify later changes.
