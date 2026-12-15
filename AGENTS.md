# Agent operating instructions

Read `conductor/index.md` before modifying the repository. Follow the active track specification and plan, preserve benchmark comparability, and never infer completion from file presence alone.

## Project structure

- `src/pelicanbench/` contains the Python implementation; `crates/` contains the Rust components.
- `benchmark/` contains versioned tasks, schemas, protocols and evidence; `data/` contains source inventories and the operative rights ledger.
- `tests/` contains deterministic, adversarial and integration tests; `scripts/` provides validation and release commands.
- `conductor/` records active specifications, plans, acceptance criteria and derived status views.
- `docs/` explains methods and operations; `.github/` contains community files and automated checks.

## Setup and verification

Follow `docs/getting-started.md` for native prerequisites and the locked Python
environment. Initialize the pinned Conductor submodule before validation. Run
focused tests for the changed behaviour, then `bash scripts/harness.sh` before
claiming implementation completion. Record skipped or unavailable tools explicitly.
Never weaken a gate to turn missing evidence into a pass.

After changing track metadata, check the generated views with
`python scripts/generate_issue_manifest.py --check` and
`python scripts/generate_conductor_docs.py --check`. Review `.github/workflows/`
for actual hosted results; a local pass does not establish receiving-main status.

## Non-negotiable rules

- Keep the canonical benchmark contracts deterministic and content-addressed.
- Treat the public heritage prompt separately from the sealed dynamic challenge set.
- Do not use hidden or retired challenge tasks to learn scoring heuristics.
- Do not redistribute historical images or substantial commentary without rights clearance recorded in `data/sources/rights-ledger.json`.
- Run `scripts/harness.sh` before marking implementation tasks complete.
- Record architectural decisions in `docs/decision-log.md` and empirical process improvements in `conductor/learning-ledger.jsonl`.
- Benchmark-affecting learning proposals require evidence, contamination review and an explicit human promotion decision.
- Make external mutations idempotent and dry-run by default.
- Prefer Dylan Mordaunt’s existing repositories where capability overlaps; document adapters and future extraction rather than silently duplicating them.

## Commit discipline

Use conventional commits. Conductor setup, tracks and phase completion should be separately reviewable. Entire should be enabled locally so development-session provenance is checkpointed independently of benchmark run manifests.

## Repository maintenance

Use [the maintenance runbook](docs/repository-maintenance.md) and
[repository-maintenance skill](.agents/skills/repository-maintenance/SKILL.md)
for dependency PRs, CI diagnosis and agent work queues. The shared source is
locked in `.github/repository-maintenance.json`. Refresh every queued PR's head,
base, checks and holds before acting. Keep one writer per overlapping path,
independent agent review for material changes, and at most two repair iterations.
Existing authorization applies; ordinary engineering work does not require a
second human maintainer. Benchmark promotion retains its explicit human decision.
