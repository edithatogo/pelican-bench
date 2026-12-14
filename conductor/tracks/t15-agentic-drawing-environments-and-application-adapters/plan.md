# Implementation plan

The 15 December 2026 extension selects Penpot's upstream integration for the real
vector-application condition. Historical Canvas milestones remain recorded below;
they do not establish live application qualification. `krita-cli` is import history
only. The existing `T15-P2-W02` remains the real-application owner.

## P0 Contract

**Phase state:** `partial`

- [x] Historical foundation: define bounded Canvas actions, state and consumer contracts.
- [x] Historical evidence: `src/pelicanbench/canvas.py`, `src/pelicanbench/environments.py`, `benchmark/contracts/pelican-canvas-openenv.json`.
- [~] Define `penpot-app` in `benchmark/experiments/four-stage-v1.json` with native construction, feedback, asset, budget and identity policies.
- [~] Reconcile upstream ownership and historical imports in `docs/agentic-drawing.md`, `docs/four-stage-programme.md` and adapter documentation.
- [ ] Verify the expanded contract and generated Conductor views through the harness.

## P1 Prototype

**Phase state:** `partial`

- [x] Historical foundation: Canvas, simulation, consumer contracts and a bounded autonomous reference agent.
- [x] Historical fixture evidence: `tests/dst`, `tests/agent`, `tests/autonomous`, `tests/integration/test_consumer_contracts.py`.
- [~] Prepare native-operation examples for the official Penpot Plugin API; avoid a custom bridge.
- [ ] Exercise those examples against an identified Penpot application/server/plugin/browser runtime.
- [ ] Retain native state, initial/final SVG, observations and the actual action trace.

## P2 Validated

**Phase state:** `partial`

- [x] `T15-P2-W01`: retain deterministic agent/recovery verification at E2.
- [ ] `T15-P2-W02`: qualify native create, inspect, edit, grouping, undo, export and save/reload.
- [ ] Verify stale-reference/tool-error recovery, tab lifecycle and reconnect behaviour.
- [ ] Reproduce the trajectory with bound runtime/tool identities and explicit resource limits.
- [ ] Complete separate semantic calibration before comparative performance claims.
- [ ] Attach actual receipts and run the harness before closing the phase.

**Current limitation:** Penpot and Figma remain unqualified upstream candidates.
Configured examples and Canvas tests do not satisfy application acceptance.

## P3 Hardened

**Phase state:** `planned`

- [ ] Qualify isolated execution, bounded resources and reproducible deployment.
- [ ] Define application upgrade/bridge policy and independent replay evidence.
- [ ] Establish incident handling and sustained operational ownership.
- [ ] Close with actual stable-release evidence; do not infer it from configuration.
