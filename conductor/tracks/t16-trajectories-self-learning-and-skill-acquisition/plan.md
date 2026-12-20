# Implementation plan

## P0 Contract

**Phase state:** `complete`

- [x] Task: Define scope, MoSCoW requirements and acceptance criteria.
- [x] Task: Record architecture, dependencies, risks and score-compatibility class.
- [x] Task: Create remote-ready parent and phase issue definitions.
- [x] Task: Phase verification and checkpoint. Evidence: `src/pelicanbench/trajectory.py`, `src/pelicanbench/self_learning.py`, `conductor/learning-ledger.jsonl`.

## P1 Prototype

**Phase state:** `complete`

- [x] Task: Implement the smallest end-to-end vertical slice.
- [x] Task: Add deterministic fixtures and documented failure cases.
- [x] Task: Integrate schemas, provenance and a CLI or adapter boundary.
- [x] Task: Phase verification and checkpoint. Evidence: `src/pelicanbench/trajectory.py`, `src/pelicanbench/self_learning.py`, `conductor/learning-ledger.jsonl`.

## P2 Validated

**Phase state:** `partial`

- [x] Task: Add independent, adversarial or property-oriented validation.
- [x] Task: Measure uncertainty, repeatability and known limitations.
- [x] Task: Reproduce through the project harness and update evidence. The corrective source passed the complete local harness; `benchmark/evidence/track-completion-2026-12-15/receiving-correction-review.json` binds its tree and log. Empirical and published-release acceptance remain separate.
- [ ] Task: Phase verification and validated checkpoint.

**Current limitation:** Learning governance and trajectory metrics exist; empirical agent transfer studies remain outstanding.

### Qualification package — 20 December 2026

- [x] Task: Qualify bounded action/fault replay and retain historical valid receipt bytes. Final focused simulation checks: 68 passed; historical receipts are byte-identical. See [verification receipt](study/verification.json).
- [x] Task: Replay the fixed public baseline/transfer packet with held-out identity/content checks, matched faults/budgets, complete failed-attempt retention, separate recovery attribution and predeclared calibration. Two identical replays retained all 12 attempts. See [study protocol](study/protocol.md), [fixture packet](study/fixture-packet.json), and [replay evidence](study/fixture-replay.json).
- [x] Task: Complete bounded independent review and corrective retesting. Separate-agent verification passed 94 focused tests, checked all 12 response/artifact/simulation digests and left no scoped blocking finding. This is same-environment E2 evidence, not human or E4 review. See [review receipt](study/independent-review.json).
- [~] Task: Complete the unchanged full harness and hosted checks on the final candidate. Earlier executor interruptions and the local run started before the final correction do not establish this gate. Protected receiving remains with the designated integrator.
- [!] Task: Execute and independently verify an admitted prospective cross-task model study. The T16 study owner needs current T10 model/runtime admission, approved execution scope, a reviewed frozen prospective protocol and actual matched responses/trajectories. Scripted fixtures cannot close this gate.

The current source was reconciled against remote main `06713ef8a630492d5d27075365a7b7fec863acd3`, received in PR #266. The unchanged local baseline passed 70 focused T16 tests in the locked Python 3.14.11 environment. Those results apply to the baseline only. The packet retains E2 authority and does not change phase status, normative scores, frozen benchmark inputs, the shared registry, or the learning ledger.

## P3 Hardened

**Phase state:** `planned`

- [ ] Task: Meet stable performance, fuzzing, security and supply-chain budgets.
- [ ] Task: Complete bridge, migration and deprecation policy.
- [ ] Task: Validate operational ownership, incident response and archival.
- [ ] Task: Phase verification and stable-release checkpoint.
