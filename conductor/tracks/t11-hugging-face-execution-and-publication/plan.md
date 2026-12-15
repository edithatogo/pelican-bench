# Implementation plan

## P0 Contract

**Phase state:** `complete`

- [x] Task: Define scope, MoSCoW requirements and acceptance criteria.
- [x] Task: Record architecture, dependencies, risks and score-compatibility class.
- [x] Task: Create remote-ready parent and phase issue definitions.
- [x] Task: Phase verification and checkpoint. Evidence: `hf`, `scripts/setup_huggingface.py`, `.github/workflows/publish-hf.yml`.

## P1 Prototype

**Phase state:** `complete`

- [x] Task: Implement the smallest end-to-end vertical slice.
- [x] Task: Add deterministic fixtures and documented failure cases.
- [x] Task: Integrate schemas, provenance and a CLI or adapter boundary.
- [x] Task: Phase verification and checkpoint. Evidence: `hf`, `scripts/setup_huggingface.py`, `.github/workflows/publish-hf.yml`.

## P2 Validated

**Phase state:** `partial`
**Evidence level:** `E2` fixture-verified for local contracts

- [x] Task: Add independent, adversarial or property-oriented validation.
- [x] Task: Inventory the current first-party model namespace and record explicit inclusion or exclusion decisions.
- [x] Task: Add qualification-gated MLX and PEFT Qwen3 Hermes entries plus a versioned runtime prompt profile.
- [x] Task: Keep the strict-tool-call dataset as provenance only and firewall it from benchmark task/scorer data.
- [x] Task: Measure uncertainty, repeatability and known limitations.
- [x] Task: Reproduce through the project harness and update evidence.
- [x] Task: Phase verification and validated checkpoint.

**Current limitation:** The development dataset and static explorer now exist and their immutable remote files are verified. The environment surface in T11-P2-W02 and the production participant service remain open; this reopens P2 explicitly despite the completed local publisher contracts. First-party candidate adapters still require immutable revisions and valid-SVG canaries before pilot eligibility.

## P3 Hardened

**Phase state:** `planned`

- [ ] Task: Meet stable performance, fuzzing, security and supply-chain budgets.
- [ ] Task: Complete bridge, migration and deprecation policy.
- [ ] Task: Validate operational ownership, incident response and archival.
- [ ] Task: Phase verification and stable-release checkpoint.

## Remaining-work completion — 15 December 2026

The explorer is a static saved-results viewer. Canonical SVG scoring remains local.
Its Gradio/orjson runtime was removed and the publisher validates the selected
surface and locked Hub closure. The later OpenEnv work adds a separately locked
official transport and an actual hosted container qualification. Compute publication
remains held pending eligible account runtime and live endpoint verification. The
development dataset and repaired explorer publication are evidenced below.

Implementation and validation receipts are recorded in
[the consolidated completion plan](../../../docs/remaining-work-completion-2026-12-15.md).

## T00–T20 completion and review — 15 December 2026

- [x] Implement the bounded engineering changes described in `docs/tracks-t00-t20-review-2026-12-15.md`. Evidence: `src/pelicanbench/hub_publication.py`, `tests/test_hub_publication.py`, `tests/integration/test_hub_publication_preflight.py`.
- [~] Complete receiving validation and retain actual remote receipts in the consolidated review.

The initial public development dataset and static explorer publication from source
`53efee37` verified all 13 files at immutable Hub revisions. The repaired explorer
was subsequently published from `f86eec47` at
`38870c9bbbc083b9d4fe5641b5e7ec88b603ba23`, with all five files verified and live
delivery checked. The official OpenEnv transport and isolated default-server
container passed the hosted qualification recorded below. Live public environment
publication and the governed participant runtime/private store remain outstanding.

- [x] Publish and verify the development dataset at `bae6bd8cbb1f87894e4e17860f5c8109c672fbb7` (eight files) and static explorer at `29ee79665330ca4c96755f9592d8213d7cd1d6ab` (five files), both bound to source `53efee37`. This does not deploy the participant service.
- [x] Publish and verify the repaired static explorer at `38870c9bbbc083b9d4fe5641b5e7ec88b603ba23` (five files), bound to source `f86eec47`. Evidence: `benchmark/evidence/track-completion-2026-12-15/hf-explorer-38870c9bbbc083b9d4fe5641b5e7ec88b603ba23-receipt.json` and `benchmark/evidence/track-completion-2026-12-15/hf-explorer-repaired-live-delivery.json`.

- [x] Implement the official OpenEnv 1.0.0 typed transport in its own locked leaf and verify two concurrent sessions, bounded actions/messages, restricted routes and real idle/absolute expiry with empty-state recovery. Eighteen SDK/export tests, seventeen core tests and seventeen actual client/server checks passed.
- [x] Preserve the original four-advisory dependency audit and qualify the documented MeteorJSON replacement: 107 exact third-party distributions, no ignored or skipped findings. The core runner and static explorer dependency closure is unchanged.
- [x] Prepare a 27-file explicit Docker source export with immutable Python/uv pins and an actual default-server replay command. The Actions lane performs the real image build and isolated replay; local Docker execution is not claimed.
- [~] Complete public environment publication and live endpoint receiving checks. Actual hosted container qualification passed as recorded below. The current account is not PRO and no existing usable target Space is available; current Hugging Face policy requires a qualifying plan to create a Docker Space. No billing or hardware upgrade was activated. The guarded publisher remains closed for this target.

Evidence: `hf/openenv/evidence/2026-12-15/receipt.json`,
`benchmark/evidence/track-completion-2026-12-15/hf-openenv-deployment-preflight.json`.

## Actual hosted container qualification

- [x] Build and qualify the pinned deployment export under the actual default server.
  Actions run `49479664380`, source `9d68ddf4`, passed 18 SDK/source tests,
  17 official-client checks and all 17 checks inside the isolated image.
- [x] Retain the bounded container receipt and remove the test container. The
  downloaded 38-file artifact and all 27 deployment members verify; all 107
  installed third-party packages match the clean audited closure. The actual
  container runs as UID 1000 with no network, a read-only root, no capabilities,
  no new privileges, 128 PIDs, two CPUs and 2 GiB memory.
- [!] Live personal Docker-Space entitlement and production participant-service
  qualification remain open. No billing/hardware upgrade or public deployment
  was performed; this technical E2 result does not close the whole track.

Evidence: `benchmark/evidence/track-completion-2026-12-15/t11-openenv-hosted-9d68ddf-receipt.json`.
The earlier failed receipt-export observation remains separate.

## Requested-track follow-up review — 15 December 2026

- [x] Reconcile the successful hosted container and repaired explorer receipts; retain live deployment and participant-service gates. Evidence: `docs/requested-tracks-review-2026-12-15.md` and `benchmark/evidence/requested-track-review-2026-12-15/review.json`; complete implementation harness `HARNESS_OK` (1,857 passed, two optional skips).
