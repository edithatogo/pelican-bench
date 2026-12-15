# Supplementary source mutation qualification

The T17 source campaign qualifies a bounded set of fault hypotheses while preserving
the original class decorators, function signatures and public API. Canonical package
source and selected tests are copied into isolated temporary directories. The
repository copies are never edited by the runner.

The native `mutmut` campaign remains separate. Its retained historical result is
5,103 tested mutations: 3,577 killed and 1,526 survived. The pinned native engine
omitted decorated classes, including every `CanvasEnvironment` method. Source replays
of selected native survivors do not revise those historical counts. A new native run
is required to measure the effect of the added tests on its complete mutation set.

## The reviewed scope

`benchmark/mutation/source-campaign-v2.json` binds each case to an exact source SHA-256,
target body, original expression, replacement, selected tests and expected outcome.
It retains every case from `source-campaign-v1.json` unchanged and adds 20 receipt,
provenance and eligibility fault hypotheses. The 54 cases are:

| Group | Cases | Purpose |
| --- | ---: | --- |
| Consequential native-survivor source rechecks | 5 | Outside-support guard, lower plateau endpoint, plateau bound, rising-ramp division and nonzero origin |
| Equivalent native-survivor source rechecks | 3 | Retain equivalent behavior under strictly ordered finite cutoffs |
| Original decorated-method hypotheses | 26 | Canvas state isolation and escaping, calibration ordering and receipts, response validity, outcome invariants and corpus resource bounds |
| Additional decorated-method hypotheses | 20 | Source and artifact identity, entity spans, blind-stage receipt links, failed eligibility gates, unready cell counts, metadata-only export state and simulation failure retention |

The source inventory covers the same 14 modules configured for native mutation testing.
It finds 29 decorated classes and 36 declared method bodies. V2 selects all 36 bodies
in the 24 classes that declare methods; five classes have no declared method bodies.
V1 selected 16 bodies and explicitly retained its 20 unselected bodies. That original
plan, its recorded inventory and its evidence remain unchanged. No mutation is invented
for dataclass-generated methods. Reaching each declared body with one or more selected
faults does not establish exhaustive mutation coverage, branch coverage or every
decorator behavior. Modules outside the fixed inventory remain outside this lane.

The new tests construct only public synthetic records. They check that failed gates
remain failed, technical success does not become empirical qualification, metadata
input changes do not rewrite retained provenance, and receipts keep the actual
artifact, response chain, action and error. They do not access sealed tasks, participant
records or copied commentary content.

The analytical scorer tests use a nonzero origin, unequal ramp widths, support edges,
plateau edges and interior points, both ramp quarter points, and translation/scale
checks. They test a public mathematical contract without inspecting sealed tasks or
changing the scorer. Mutants 2 and 3 still return zero at their changed support edges;
mutant 7 still enters the preceding inclusive plateau branch at the changed endpoint.
Their surviving classification is retained. This equivalence explanation applies to
strictly ordered finite cutoffs, not arbitrary malformed parameter sets.

## What counts as a kill

The runner replaces exactly one expression inside the selected function body. It
rejects missing or ambiguous sites, invalid Python, signature changes and changes
outside that body. An AST comparison masks only the selected body; all surrounding
code, including decorators, must remain structurally identical. The replacement also
preserves the original bytes outside the body.

Each distinct source, target and test selection receives an unchanged baseline. The
baseline and each mutation execute the same source/test snapshot in a fresh process.
Test configuration and plugin discovery are isolated from the repository's normal
pytest configuration. The witness plugin records the imported module path, actual
source SHA-256, collected tests, call-phase results, and calls to the selected method
body during the actual test call. Setup, teardown and import activity cannot supply
that method-body witness.

A mutation is `killed` only when its baseline passes, the mutation imports the expected
isolated source with the expected hash, all selected tests reach the call phase, and
each failing test actually executes the selected body. A successful trial with those
witnesses is `survived`. Baseline failures, import/collection/setup failures, timeouts,
unwitnessed failures and unattempted cases retain separate statuses. An expected kill
that survives makes the command fail; it is never silently relabelled or discarded.

The default limits are 64 declared cases at most, 20 seconds per trial, 600 seconds
per campaign and a retained log limit of 1 MB per trial. Only package Python source
and explicitly selected tests are copied, with a total input bound of 8 MB. Each
temporary directory is removed after its trial. The runner terminates the trial's
process group even when the parent exits first, and retains partial campaign state
after each attempt. Its input hashes describe the actual working snapshot; a local
run against uncommitted files does not establish that those files were already on
`main`.

## Running and receiving evidence

Use the reviewed locked development environment:

```bash
python scripts/run_source_mutation_campaign.py \
  --plan benchmark/mutation/source-campaign-v2.json \
  --output artifacts/source-mutation \
  --workspace-parent /tmp/pelicanbench-source-mutation
```

The output directory must not already exist. `receipt.json` contains every requested
case and its disposition. Baseline and mutation directories contain the pytest log,
call witness and trial receipt; mutation directories also retain the actual mutated
source. The source hashes can be checked independently against these retained files.
Pass `--plan benchmark/mutation/source-campaign-v1.json` to replay the original scope;
the runner's default remains v1 for compatibility, and CI explicitly selects v2.

The mutation workflow uploads this output as `source-mutation-results`, separately
from `mutmut-results`. The native qualification scope now includes the supplementary
plan, runner, witness plugin and focused tests. It compares the whole PR, including
later evidence-only commits, and the actual before-to-head transition on a receiving
`main` push. A later unrelated documentation-only push does not trigger the full
native campaign. Scheduled and manually requested native campaigns retain their
existing behavior.

## Retained v1 result

The retained second local campaign completed all 34 cases in 22.50 seconds on the
locked Python 3.14.11 development environment: 26 decorated-method kills, five
consequential survivor-replay kills and three equivalent survivors. It reported no
timeouts, infrastructure errors, baseline failures or unattempted cases. All five
canonical target files remained unchanged. The receipt also preserves the complete
selected/unselected decorated-class inventory.

Evidence is retained in
`benchmark/evidence/all-tracks-completion-2026-12-15/t17-source-mutation-r2/`.
`execution.zip` contains all logs, witnesses and mutated source, plus the exact runner,
plugin, plan and selected test inputs. `retention.json` binds that archive and the
readable summary receipts by hash. The first execution remains in the neighboring
`t17-source-mutation-r1/` directory as a historical check before the inventory and
environment-isolation refinements.

## V2 local result and its limits

The v2 campaign completed all 54 cases in 44.23 seconds on the locked Python 3.14.11
environment: 46 decorated-method kills, five consequential native-survivor source
recheck kills and the same three equivalent survivors. All 20 additional hypotheses
produced witnessed failures after their unchanged baselines passed. No baseline
failure, infrastructure error, timeout or unattempted case occurred. The canonical
targets, both protocol lock files and the historical native evidence remain byte-for-byte
equal to the `79e2581` main anchor. The v1 plan and receipts also remain unchanged.

The complete v2 evidence is in
`benchmark/evidence/all-tracks-completion-2026-12-15/t17-source-mutation-v2-r1/`.
Its `execution.zip` retains all 92 trial logs and witnesses, all 54 mutated source
files, and every package/test input from the actual execution snapshot. The readable
receipt records all 36 selected declared method bodies and no unselected body within
the fixed inventory. The separate v2 verification receipt records the initial missing-plan
failure, 77 passing focused tests, original-source comparisons and evidence hashes.

These are technical E2 results for public synthetic faults. They do not establish
empirical rendered prompt-injection resistance, independent scorer-challenge success,
complete survivor triage, sustained fuzzing performance or operational red-team
coverage. Those T17 requirements remain separate acceptance work.
