# Static scene reference evidence — 15 December 2026

This is **E2 engineering evidence** for `pelican-four-stage/0.1`. It contains trusted,
project-authored reference scenes. It does not contain model benchmark results or a
qualified Penpot/Blender MCP run.

- [`verification.json`](verification.json): check totals, actual runtime, native reopen
  receipts and archive hashes.
- [`reference-pilot.json`](reference-pilot.json): integrity receipts for all five bundles.
- [`four-stage-reference-20261215.zip`](four-stage-reference-20261215.zip): native source
  and Blender projects, GLB exports, 20 primary PNG views, four repeat views, full Khronos
  reports, runtime records, logs, coverage and quality evidence.
- [`contact-sheet.png`](contact-sheet.png): an initial, edited and opposite-side view from
  each producer. Each panel is an unmodified canonical capture.

![Trusted reference captures](contact-sheet.png)

## Observed results

Five complete bundles passed intake: Three.js initial, colour edit and planar negative;
Blender Python initial and colour edit. All five GLBs had zero Khronos format errors.
Three.js export was byte-repeatable on the recorded runtime, and re-rendering the same
initial GLB produced identical pixels. The frame edit changed pixels while the Node
contract test verified unchanged geometry and unrelated material data.

Both saved Blender projects were reopened with embedded scripts disabled. Each retained
60 objects and 60 meshes, left the native file unchanged and re-exported an identical
GLB on Blender 4.3.2. These are native-reference replay checks, not an agentic tool loop.

The required repository harness finished with `HARNESS_OK`: 738 Python tests passed,
one optional SHACL test was skipped, combined statement/branch coverage was 90.65%, and
Pyright public API completeness was 94.4%. Five Node contract tests passed separately.
The harness recorded unavailable Vale, Rust, Mojo, nightly Rust, free-threaded Python
and Entire runtime lanes as skipped; it did not report them as passing.

The managed Playwright browser download was unavailable in this environment. Capture
used the explicitly recorded temporary `@sparticuz/chromium@158.0.1` distribution
(Chromium 158.0.8127.0), with its executable hash and graphics backend in every runtime
record. That workaround is not a product dependency. The browser operated in the
documented trusted-fixture mode without an OS sandbox.

## Reproduce and inspect

Follow [`web/scene-renderer/README.md`](../../../../web/scene-renderer/README.md) and run
`scripts/run_scene_reference_pilot.py` with a fresh output directory. To inspect the
saved evidence without executing its native source, extract the ZIP and run:

```bash
uv run --frozen python -m pelicanbench.scene_cli verify --bundle <extracted-root>/threejs/initial
uv run --frozen python -m pelicanbench.scene_cli verify --bundle <extracted-root>/blender/initial
```

Exact pixel and native-file hashes are observations on the recorded runtime, not a
promise of cross-platform equality. Human semantic/spatial calibration, operational
model attempts, live application qualification and independent reproduction remain open.
