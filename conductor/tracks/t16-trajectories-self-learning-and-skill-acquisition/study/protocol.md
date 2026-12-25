# T16 replay and prospective transfer protocol

## Authority and source

This package qualifies public scripted fixtures at E2. It provides no observed
model learning, independent human calibration, empirical transfer, or permission
to change a normative task, rubric, scorer, model panel, or learning policy.
P2 remains partial and P3 remains planned.

The receiving baseline is `06713ef8a630492d5d27075365a7b7fec863acd3`
([PR #266](https://github.com/edithatogo/pelican-bench/pull/266)). The track's
open acceptance issues are [#107](https://github.com/edithatogo/pelican-bench/issues/107),
[#108](https://github.com/edithatogo/pelican-bench/issues/108), and parent
[#109](https://github.com/edithatogo/pelican-bench/issues/109). Inspection on
20 December 2026 found no open T16 PR, registered work package, or acceptance
transfer. This cannot rule out unpublished work.

The existing [learning ledger](https://github.com/edithatogo/pelican-bench/blob/06713ef8a630492d5d27075365a7b7fec863acd3/conductor/learning-ledger.jsonl)
is referenced at that immutable source. The replay neither rewrites it nor
promotes a proposal. The existing `LearningRecord` and `can_auto_promote` boundary
remains authoritative. The proposal confidence of 0.5 is a fixture governance
field; it is not an observed model probability or calibration result.

## Fixed inputs and comparisons

`fixture-packet.json` pins the existing autonomous reference source and selects
its existing drawing actions. No sealed or retired challenge is opened. The
acquisition fixture contains the rear wheel. The two primary held-out fixture
scenarios contain the frame and pelican respectively. Scenario identity,
canonical goal-state content, and constituent action overlap are checked before
comparison. The public scenarios are manually authored engineering fixtures;
this split does not demonstrate independence of a real training and test set.

Each pair fixes scenario, target, scripted model and revision, runtime source
hashes, seed, action budget, and injected fault. Exactly one baseline and one
transfer arm are required. Conditions differ only through the predeclared action
sequence. A corrective sequence is scripted in advance, not learned during this
run. Both arms have equal allowed budgets, although their executed lengths can
differ. The common fault must replace the same requested action in both arms.
Faults outside either actual budget are rejected.

| Comparison | Role | Expected engineering distinction |
| --- | --- | --- |
| Frame recovery | Primary fixture | Retry the omitted frame action and reach the fixed goal. |
| Pelican recovery | Primary fixture | Retry the omitted body action, preserve subsequent actions, and reach the fixed goal. |
| Checkpoint after error | Attribution control | Error clearance can occur while the drawing goal remains unmet. |
| Budget exhaustion | Attribution control | A matching final state does not establish valid termination. |
| Terminal error | Attribution control | A retained earlier high score does not erase a later failure. |
| No fault | Attribution control | Ordinary goal attainment is not fault recovery. |

Additional regression controls replace a checkpoint with a fault before normal
drawing reaches the goal, truncate one comparison arm, relabel duplicate input
content, omit/duplicate an arm, and change the reference binding. Checkpoint
failure followed by ordinary drawing must not be attributed to learned recovery.

## Metrics and attribution

All deltas are **transfer minus baseline**, with one primary observation per
distinct held-out scenario. Attribution controls are reported separately and do
not increase the primary sample size. The primary mean is descriptive. No
confidence interval or empirical significance is estimated from these scripts.

The canonical goal-state oracle is binary and fixture-specific. It is not the
normative visual score. An initial empty-state observation has score zero;
subsequent successful observations receive one only for an exact goal-state
match. A failed action has an unobserved score, preserving the existing
`TrajectoryEvent` and `evaluate_trajectory` semantics.

| Output | Meaning and limitation |
| --- | --- |
| Final score and improvement | Existing last-scored-observation and final-minus-initial definitions. They do not imply terminal success. |
| Area under curve | The existing mean of scored observations; no new integration or weighting rule is introduced. |
| Steps, repeated-state fraction, error rate | Existing trajectory metrics include the initial observation in their denominator. The error rate is therefore not an action-only rate. |
| Executed actions | Actual bounded actions, excluding the initial observation. |
| State-preserving actions | Successful actions whose state equals the previous state. Checkpoints can legitimately preserve state; this and repeated-state fraction are redundancy proxies, not judgements that an action was unnecessary. |
| Error-clearance count | The existing failed-action to successful-action transition count, preserved unchanged. |
| Goal success | Exact final target state, policy completion within budget, and no terminal tool error. |
| Verified goal recovery | Goal success plus an actually failed injected target action and a subsequent successful, state-changing replay of each such requested action. A failed checkpoint is ineligible. This deliberately does not credit an alternative corrective strategy. |
| Brier score | Squared error between the predeclared success probability and binary goal success. Lower is better. |

Baseline and transfer probabilities are fixed at 0.25 and 0.75 in the packet.
They are illustrative fixture inputs, not fitted or elicited estimates. All
12 attempts, including failed and exhausted attempts, enter the overall fixture
Brier calculation. The primary two-pair Brier contrast is also reported. These
constructed cases can improve goal attainment without improving Brier score.

The existing `TrialRecord` distinguishes successful invocation from generation
failure. A completed invocation with an incorrect drawing remains an invocation
success and a failed task outcome. Budget exhaustion and terminal action errors
remain separate failed attempts. Original actions, fault replacements, errors,
trajectories, the canonical scripted response and final SVG are retained and
bound to hashes. No success-only filtering or retry replacement is performed.

## Replay

Use the repository's locked environment and a new output path for every run:

```bash
uv run --locked --extra dev python scripts/replay_t16_transfer.py \
  --output artifacts/t16-fixture-replay.json
uv run --locked --extra dev python -m pytest -q \
  tests/agent/test_t16_transfer_replay.py \
  tests/dst/test_deterministic_simulation.py \
  tests/edge/test_trajectory_integrity.py \
  tests/contract/test_learning_existing_boundaries.py
uv run --locked --extra dev bash scripts/harness.sh
```

The CLI refuses to overwrite an existing report. It accepts only the scripted
fixture evidence kind and bounded public reference actions. The packet is capped
at 1 MiB; there are at most 64 comparisons, two arms per comparison, and 64 actions
per arm. The reused general simulation APIs enforce the existing 10,000-event
ceiling. This is an action/resource bound, not a claim of a measured stable
latency or memory budget.

Compatibility is deliberately narrow: valid historical simulation receipt hashes
must remain unchanged. Previously ignored out-of-range faults and unbounded
streams now fail closed. Normative score functions, frozen benchmark inputs,
historical evidence, shared registry files and the existing learning ledger are
unchanged. A future change to the pinned reference actions requires a separately
reviewed packet version, preserving this one and its results.

## Empirical acceptance still required

Historical NIM entries marked eligible in `hf/model-eligibility.json` concern
heritage/compositional candidates and do not admit a T16 transfer cohort. The
Hermes candidates retain unresolved pins. The existing local CPU canary has
separate bounded authorization and does not authorize this transfer study.
T10's retained r8/r10 failures are not converted into passes by this package.

Before an empirical run, the T16 study owner and T10 model-admission owner must
provide a current immutable model/runtime/adapter admission, an explicitly
approved execution and data-rights scope, and a reviewed frozen prospective
protocol. That protocol must fix acquisition and genuinely disjoint held-out
scenario families, all training/prompt/memory exposure, skill artifact and ledger
proposal hashes, baseline versus transfer conditions, matched budgets and
seeds, ordering, attempt retention, scoring/calibration versions, and the primary
contrast before outcomes are inspected. Matched task content must be comparable
across arms; a renamed task is not a new independent unit.

Primary empirical contrasts should be paired at the independent scenario level.
Repeated seeds and trajectories are nested repetitions, not new tasks. Retain
all assigned attempts and reasons for missing output; separately report failure
and termination rates. Fix the handling of missing scores, calibration
probabilities collected before outcome access, uncertainty calculations, and
task/seed sensitivity comparisons before unblinding. If a defensible empirical
sample size or estimator is not supported, retain the blocker instead of fitting
to these illustrative fixtures. The existing statistical and scorer libraries
should supply qualified methods when that prospective design is ready.

The T16 owner must then retain matched baseline/transfer responses, artifacts,
trajectories, failure and cost records, independent numerical verification, and
cross-environment reproduction. The benchmark owner must make any explicit
human promotion decision after contamination and regression review, with scope,
expiry and rollback conditions. This script cannot make that decision.

P3 additionally needs measured track-applicable performance/resource acceptance,
compatibility and migration evidence, the shared native security/supply-chain
gates, named operational ownership and incident/rollback rehearsal, and actual
stable-release/receiving evidence. The designated integrator owns protected
integration, receiving verification, pruning and archival. Engineering review
of this package cannot close those empirical or operational gates.
