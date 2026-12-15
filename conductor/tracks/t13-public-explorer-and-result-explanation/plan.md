# Implementation plan

## P0 Contract

**Phase state:** `complete`

- [x] Task: Define scope, MoSCoW requirements and acceptance criteria.
- [x] Task: Record architecture, dependencies, risks and score-compatibility class.
- [x] Task: Create remote-ready parent and phase issue definitions.
- [x] Task: Phase verification and checkpoint. Evidence: `hf/space/README.md`, `src/pelicanbench/explorer.py`, `web/pelican-canvas`.

## P1 Prototype

**Phase state:** `complete`

- [x] Task: Implement the smallest end-to-end vertical slice.
- [x] Task: Add deterministic fixtures and documented failure cases.
- [x] Task: Integrate schemas, provenance and a CLI or adapter boundary.
- [x] Task: Phase verification and checkpoint. Evidence: `hf/space/index.html`, `hf/space/explorer.mjs`, `src/pelicanbench/explorer.py`, `web/pelican-canvas`.

## P2 Validated

**Phase state:** `partial`

- [x] Task: Add independent, adversarial or property-oriented validation.
- [x] Task: Measure uncertainty, repeatability and known limitations.
- [ ] Task: Reproduce through the project harness and update evidence.
- [ ] Task: Phase verification and validated checkpoint.

**Current limitation:** Static artifact inspection and local scoring have technical checks; hosted deployment and human usability validation remain outstanding.

**2026-12-15 engineering update:** Replace the hosted Gradio callback with bounded
static artifact inspection, preserving the existing local SVG evaluator. Native
contract checks exercise canonical scorecards, failures, filtering and invalid
inputs. Browser interaction qualification reuses the locked Playwright installation
in the scene-fixtures workflow. Its receipt is technical E2 evidence only and must
pass in CI; no hosted publication or human usability observation is inferred.

## P3 Hardened

**Phase state:** `planned`

- [ ] Task: Meet stable performance, fuzzing, security and supply-chain budgets.
- [ ] Task: Complete bridge, migration and deprecation policy.
- [ ] Task: Validate operational ownership, incident response and archival.
- [ ] Task: Phase verification and stable-release checkpoint.

## T00–T20 completion and review — 15 December 2026

- [x] Implement the bounded engineering changes described in `docs/tracks-t00-t20-review-2026-12-15.md`. Evidence: `src/pelicanbench/hub_publication.py`.
- [~] Complete receiving validation and retain actual remote receipts in the consolidated review.

Static explorer parsing, filtering and browser contracts are E2 verified; remote development deployment read-back is pending. Human usability studies and sustained operational ownership remain outstanding.
