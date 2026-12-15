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

**Phase state:** `complete`

- [x] Task: Add independent, adversarial or property-oriented validation.
- [x] Task: Measure uncertainty, repeatability and known limitations.
- [x] Task: Reproduce through the project harness and update evidence. Hosted run `49459846172`, step `Qualify static explorer interactions in the locked browser`, passed at source tree `828e048b`.
- [x] Task: Phase verification and validated checkpoint. E2 technical scope: source contracts, browser interactions, immutable Hub read-back and HTTP delivery.

**Current limitation:** The static development viewer is deployed and technically verified. Human usability validation, richer comparisons/voting and production operational acceptance remain outstanding.

**2026-12-15 engineering update:** Replace the hosted Gradio callback with bounded
static artifact inspection, preserving the existing local SVG evaluator. Native
contract checks exercise canonical scorecards, failures, filtering and invalid
inputs. Browser interaction qualification reuses the locked Playwright installation
in the scene-fixtures workflow. Its receipt is technical E2 evidence only and must
pass in CI; no hosted publication or human usability observation is inferred.

## P3 Hardened

**Phase state:** `complete`

- [x] Task: Meet the bounded static component's performance, malformed-input and supply-chain budgets. The iterative JSON guard rejects excessive depth/node counts before replacing a view. Canonical contracts pass; the actual Chromium replay passes 13 check groups, 256 seeded mutations and predeclared maximum-input timing budgets. The deployed static surface has no Python/npm runtime dependency. Evidence: `tests/contract/static_explorer_contract.mjs`, `web/scene-renderer/explorer-smoke.mjs`, `benchmark/evidence/track-completion-2026-12-15/t13-static-operations.json`.
- [x] Task: Complete bridge, migration and deprecation policy. The existing local scorer remains unchanged; 32 valid bounded inputs have identical parsed representations against the prior parser. `docs/static-explorer-operations.md` applies the existing release policy and records the intentional rejection of pathological trees, the Gradio migration and the separate contracts required for future capabilities.
- [x] Task: Validate operational ownership, incident response and archival for the static component. The existing steward/incident process is applied without inventing a backup. A local drill detected a changed script and missing stylesheet, restored all four application hashes, and passed the actual browser replay on the recovered payload. Evidence: `docs/static-explorer-operations.md`, `benchmark/evidence/track-completion-2026-12-15/t13-static-operations.json`. No remote rollback or sustained E5 operation is claimed.
- [x] Task: Phase verification and scoped E2 checkpoint. Source `f86eec474d9a7972c40dbd4143b70095a252b590` passed the complete harness. Repaired Hub revision `38870c9bbbc083b9d4fe5641b5e7ec88b603ba23` passed exact immutable read-back and live HTTP verification. Evidence: `benchmark/evidence/track-completion-2026-12-15/t13-scoped-closeout.json`. Protected PR checks remain reception gates. The initial source `53efee37` publication is historical and is not the repaired recovery baseline.

## T00–T20 completion and review — 15 December 2026

- [x] Implement the bounded engineering changes described in `docs/tracks-t00-t20-review-2026-12-15.md`. Evidence: `src/pelicanbench/hub_publication.py`.
- [x] Complete the scoped component validation and retain the repaired immutable publication, live delivery and full-harness receipts. Protected integration is recorded by PR #211.

Static explorer contracts and locked-browser interaction checks passed in hosted CI. The development Space is RUNNING, all five repository files match immutable publication bytes, and delivered JavaScript/CSS match source. Human usability studies, richer comparison/voting capabilities and sustained operational ownership remain outstanding.

The initial loopback-browser receipt and actual hosted HTTP delivery are separate
observations. The Space serves its unchanged application JavaScript and CSS;
Hugging Face adds platform metadata to the HTML. No human usability result is inferred.

## Scoped technical closeout — 15 December 2026

The current specification expressly bounds this track's implemented component to
static local-artifact inspection; richer comparisons and voting remain prospective.
The P3 work above hardens that existing component without redefining the human
calibration, accessibility or empirical-release requirements in other tracks.

Review reproduced an accepted 30,105-byte JSON document whose deep metadata caused
Inspect to overflow the serializer. The depth/node guard now rejects it at import,
preserving accepted rows and original JSON. The real browser also preserved state
after a node-heavy input and rendered hostile-looking identifiers as literal text.
The local runtime was cached Chromium `158.0.8127.0` with Playwright `1.66.0`;
the receipt distinguishes this from the hosted browser installation.

After the final harness and new immutable publication receipt pass, P3 and the
whole bounded engineering track may close at E2. Archival must retain that scope
and the unfulfilled human-usability, richer-interface and sustained-operation
limitations; it must not promote any empirical release blocker or evidence level.

## Archived technical checkpoint

The final local harness passed 1,692 tests with two explicit optional skips and
92.16% combined coverage. All five managed Hub files at revision
`38870c9bbbc083b9d4fe5641b5e7ec88b603ba23` match the committed source. The live
Space is RUNNING; HTTP delivery preserves the exact application JavaScript/CSS.
Use this repaired revision as the recovery baseline. The original operations
receipt and its hash-bound document retain their then-pending fields as historical
observations; `t13-scoped-closeout.json` records the later fulfilled gates.

The track closes at E2 for its existing static-inspector scope. This does not
close human-study, empirical-release or independent-operation requirements in
other tracks. Final protected reception is required by PR #211.
