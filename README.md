# PelicanBench

**PelicanBench** is a longitudinal, compositional and agentic visual-generation benchmark anchored by the deceptively difficult task of depicting a pelican riding a bicycle.

It turns a memorable model demonstration into a reproducible research programme. The benchmark evaluates not only the selected final picture, but also source integrity, anatomy, mechanics, interaction geometry, editability, repair, tool use, trajectories, calibration, cost, stability and learning. The public pelican-on-a-bike prompt remains the heritage anchor; the scientific benchmark uses dynamic animals, mobile non-living objects and interaction relations to resist prompt-specific optimisation.

> **Status:** `v0.4.0-alpha.1` is the prospective-pilot and quality-engineering alpha. It retains the measurement-validity repair and ecosystem contracts, then adds a committed 113-prompt candidate benchmark, an exact 48-prompt empirical replication bridge, deterministic 2,178-cell multi-model planning, staged human calibration, rights-aware corpus ingestion, eleven independent test classes, branch-aware coverage above 90%, mutation sentinels, Codecov, Renovate, Vale, and strict linting and typing gates. It is E2 fixture-verified, not yet prospectively executed, human-calibrated, remotely published or independently reproduced.

The current execution handoffs are [SVG qualification in GitHub Actions](docs/qualification-actions.md)
and [staged human-study preparation and return validation](docs/human-calibration-preparation.md).
They expose missing runtime and collection controls while retaining actual source,
artifact and response-integrity bindings.

## Why this exists

Simon Willison has repeatedly used “a pelican riding a bicycle” as a compact test of LLM-generated SVG capability. Dylan Mordaunt subsequently explored the same problem through agentic drawing and argued that the attempts, feedback loops and contact sheets reveal more than a single selected image. PelicanBench preserves that history while expanding it into a dynamic benchmark that can ask whether systems:

- recognise and construct the right animal and mobile object;
- create a mechanically and anatomically coherent interaction;
- generate safe, editable artifacts rather than visual shortcuts;
- diagnose and repair defects without damaging correct regions;
- use drawing tools iteratively, recover from mistakes and learn within governed boundaries; and
- remain reproducible as models, judges and benchmarks change.

## V1 MVP

```mermaid
flowchart LR
    G[Typed task grammar] --> T[Versioned BenchmarkTask]
    O[Animal, object and interface ontologies] --> T
    T --> A[Model or archived-output adapter]
    A --> S[SVG security gate]
    S --> R[Canonical render]
    R --> J[Source-independent semantic assessment]
    S --> Q[Artifact-quality diagnostics]
    J --> C[Multidimensional scorecard]
    Q --> C
    C --> M[Content-addressed run manifest]
    C --> E[Explorer / HF dataset]
    T --> P[PelicanCanvas agentic environment]
    P --> X[Trajectory and repair metrics]
    H[Blinded human calibration] -.->|V1 gate| C
```

Run the deterministic fixture benchmark after installing the package and development dependencies:

```bash
python -m pip install uv==0.13.13
uv sync --frozen --extra dev
source .venv/bin/activate
pelicanbench validate-repo
pelicanbench validate-v1-candidate
pelicanbench release-readiness --profile v0.4-alpha
pelicanbench ecosystem-audit --output artifacts/ecosystem-audit.json
pelicanbench model-registry-status
pelicanbench plan-model-qualification --output artifacts/model-qualification-plan.json
pelicanbench plan-judge-qualification --output artifacts/judge-qualification-plan.json
pelicanbench plan-prospective-pilot --output artifacts/prospective-pilot-plan.json
pelicanbench scorer-challenges \
  --source benchmark/fixtures/svg/pelican-bicycle-valid.svg \
  --output artifacts/scorer-challenge-report.json
pelicanbench run-fixture --output runs/fixture
bash scripts/harness.sh
```

The committed `uv.lock` records the reviewed project dependency set. CI installs it with
`uv sync --frozen`; lock changes must pass the renderer and protocol binding checks.
The wheel includes the public fixture and is exercised from an isolated installation outside
the checkout. See [`docs/reproducible-environments.md`](docs/reproducible-environments.md).

The complete local and CI quality contract is documented in [`docs/quality-engineering.md`](docs/quality-engineering.md). Missing local analyzers are recorded as deferred evidence rather than treated as passing.

[Repository maintenance](docs/repository-maintenance.md) combines the shared
Renovate policy, protected dependency auto-merges, scheduled PR/CI diagnosis,
conflict preparation and a bounded coding-agent work queue. Its runbook separates
observed automation from the shared AI lane that still requires a worker.


## Measurement validity

The original structural prototype could be gamed by placing semantic words in SVG IDs or invisible elements. `svg-multilayer/0.2.0` treats those labels as diagnostic only. Animal, object and interaction scores require a source-independent assessment of the canonical render. The exploit and its regression tests remain public under [`benchmark/scorer-challenges`](benchmark/scorer-challenges).

Release claims are evaluated against the machine-readable [`benchmark/assurance-case.json`](benchmark/assurance-case.json) and [`conductor/release-blockers.json`](conductor/release-blockers.json).

## Benchmark tracks

The scorecard separates the **Heritage SVG**, **Compositional SVG**, **Direct Image**, **Reference-Grounded**, **Repair**, **Agentic Drawing** and **Human-in-the-Loop** tracks. Direct generators, code-generating models and tool-using agents are not collapsed into one leaderboard.

V1 is deliberately narrow: a prospective, human-calibrated one-shot SVG benchmark. Repair, agentic drawing, accessibility and future media remain separate follow-on tracks. The current alpha establishes fixture-verified contracts but does not claim empirical model rankings. Evidence-backed progress is recorded in [`conductor/status.md`](conductor/status.md).

## Four-stage extension

The experimental [`pelican-four-stage/0.1`](docs/four-stage-programme.md) programme adds
matched 2D and 3D authoring routes alongside the existing SVG study:

| Stage | Authoring route | Evidence currently implemented |
|---|---|---|
| 1 | Direct SVG source | Existing SVG benchmark and fixture path |
| 2 | Penpot official MCP / Plugin API | Native create/inspect/edit helpers and live qualification contract |
| 3 | Three.js source | Reference scenes, GLB export, common four-view capture and artifact intake |
| 4 | Blender official MCP | Application qualification contract; a separately labelled Blender Python reference producer exercises save/export |

The [condition catalogue](benchmark/experiments/four-stage-v1.json) preserves the heritage
prompt and frozen V1 commitments. Krita CLI is historical proof-of-concept evidence;
new application integrations reuse maintained upstream tools. Source authoring, stateful
API control and GUI control remain distinct conditions. Fixtures establish engineering
behaviour, not model rankings or application qualification.

To reproduce the trusted 3D reference pilot, install Blender and a Node.js 22+ runtime:

```bash
uv sync --frozen --extra dev --extra analysis
npm ci --prefix web/scene-renderer
cd web/scene-renderer
npx playwright install chromium
cd ../..
uv run --frozen python scripts/run_scene_reference_pilot.py --output artifacts/scene-pilot
uv run --frozen python -m pelicanbench.scene_cli verify --bundle artifacts/scene-pilot/threejs/initial
```

Use a fresh output directory for each pilot. The pilot retains native sources/projects,
GLB files, validator reports, individual PNG views, runtime records, logs and receipts.
[`web/scene-renderer/README.md`](web/scene-renderer/README.md) explains the capture profile
and the trusted-fixture limitation. The standalone `pelicanbench.scene_cli` module
provides `record` and `verify` without executing submitted source. Its validity result
concerns record integrity, with attempt success or failure recorded separately.
This separate entry point preserves the main CLI bytes bound by the current V1
protocol lock. T15 owns live vector application qualification and T21 owns this scene
extension.

The [15 December reference evidence](benchmark/evidence/advisory/t21/README.md) includes
the native projects, fixed views, replay receipts and a contact sheet. The fixture slice
is E2 verified; live application qualification and calibrated model comparisons remain open.

## Cycling contexts: 2D, 3D and video

The additive [`pelican-cycling-context/0.1`](docs/cycling-context-programme.md)
experiment pairs four settings across the existing authoring routes:

| Setting | Static 2D | Static 3D | Video |
|---|---|---|---|
| Beach footpath beside sand and sea | SVG / Penpot | Three.js / Blender | Three.js / Blender |
| Banked velodrome | SVG / Penpot | Three.js / Blender | Three.js / Blender |
| Mountain-bike enduro world championships | SVG / Penpot | Three.js / Blender | Three.js / Blender |
| Belgian cobbled one-day classic | SVG / Penpot | Three.js / Blender | Three.js / Blender |

The [catalogue](benchmark/experiments/cycling-context-v1.json) defines 24 primary
cells per model and independent replicate. Native application qualification and
model evaluation remain separate from the trusted reference pipeline. Frames,
views and edits are repeated observations; they do not inflate the number of
independent attempts. SVG/Penpot animation is a supplementary planned route.

With the same dependencies as the scene pilot, plus FFmpeg and ffprobe:

```bash
uv run --frozen python scripts/run_cycling_reference_pilot.py --output artifacts/cycling-pilot
uv run --frozen python -m pelicanbench.cycling_cli verify \
  --bundle artifacts/cycling-pilot/threejs/beach-footpath
```

The pilot creates 12 reference bundles: four SVG scenes and eight Three.js/Blender
video bundles retaining their linked static views. Each video uses 48 frames over
four seconds at 12 fps, with a frozen animated GLB, native source/project, encoded
MP4, exact frame inventory and ffprobe evidence. The Blender producer uses native
Python for diagnostic fixtures; it is not a live Blender MCP attempt. These
artifacts demonstrate the engineering path, not calibrated scene recognition,
physical correctness or model performance. Existing SVG V1 and four-stage
protocols remain intact.

The [reference evidence](benchmark/evidence/advisory/t21/cycling-context/README.md)
includes a contact sheet, playable clips, all 12 complete bundles and observed
verification results. T21's contextual static/video prototype is E2 verified;
T15's live application and supplementary animation work remains partial.

## Conductor and agent workflow

The repository pins the upstream Conductor plugin as a Git submodule at [`.agents/plugins/conductor`](.agents/plugins/conductor), keeps PelicanBench-specific callable adapters at [`.agents/skills`](.agents/skills), and stores the project context, specifications and plans under [`conductor/`](conductor/). Initialize the plugin with `git submodule update --init --recursive`. Every programme track is specified as one parent GitHub issue and four phase issues, with five cross-track release blockers. The deterministic manifest defines 145 parent, phase and release-blocker work items (28 tracks, 112 phases and five blockers), with executable work packages nested separately. Authenticated synchronization creates and updates that hierarchy idempotently. Archived engineering scopes retain linked active acceptance tracks; their closure does not complete the original scientific, operational or production requirements.

The development contract is:

1. Context and decision record.
2. Specification with MoSCoW requirements and Mermaid design.
3. Test-first phased plan.
4. Small implementation commits with evidence.
5. Review, threat-model and reproducibility checks.
6. Governed learning proposals, never automatic benchmark mutation.

## Provenance

Entire is configured from the first repository revision through [`.entire/settings.json`](.entire/settings.json). Entire captures development-session provenance on its checkpoint branch; benchmark execution separately emits immutable run manifests, W3C PROV JSON-LD, RO-Crate metadata and reproduction commands. These are complementary, not interchangeable.

## Ecosystem

PelicanBench is designed to interoperate with Dylan Mordaunt’s repositories rather than duplicate them. The typed registry currently records 40 GitHub and Hugging Face assets, including direct contracts for repository standards, Conductor, Entire, SourceRight, Authentext, human-rating exchange, OSF, Substack, scholarly publication, local-model runtimes and Hugging Face publication. It also records formal ontology patterns from UOGTO, agent-engineering patterns from Codev and Ralph-Codex, archival patterns from FYI tooling, a planned w3id namespace and an approval-gated Postiz dissemination hand-off. Pattern-only, candidate, watch and excluded assets are explicit, so “not imported” is distinguishable from “not considered”.

Dylan’s two Qwen3 Hermes adapters are included as first-party **candidates**, not presumed eligible systems. The pilot planner retains their cells as `qualification-required` until immutable revisions, licence review, runtime conditions and valid-SVG canaries are recorded. See [`docs/ecosystem-integration.md`](docs/ecosystem-integration.md).

## Publication and release hand-offs

`pelicanbench publication-bundle` creates a deterministic, rights-aware hand-off for SourceRight, Authentext, scholarly review, Substack, Postiz, OSF and the arXiv template without performing an authenticated write. The Postiz payload is a placeholder-bearing template and cannot be executed without explicit account, time, link, media-rights and content approval. `scripts/package_release.py` produces source and full-history archives, a Git bundle, SBOM, release manifest, verification receipt, publication archive, QA receipt and top-level checksums after a clean tagged verification.

## Governance and citation

See [`GOVERNANCE.md`](GOVERNANCE.md), [`SECURITY.md`](SECURITY.md), the benchmark/data/scorer cards under [`docs/`](docs/), and [`CITATION.cff`](CITATION.cff). Historical text and images are not redistributed merely because they are publicly visible; the rights ledger determines what can be mirrored, transformed or linked.

Licensed under Apache-2.0. Third-party source materials retain their own rights.
