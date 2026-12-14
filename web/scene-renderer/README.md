# Frozen scene reference renderer

This optional worker builds public primitive fixtures and renders **reviewed
reference GLBs only**. It does not execute submitted source and is not an
isolated model worker. A fixture pass is engineering evidence (E2), not model
performance, semantic calibration, or Penpot/Blender application qualification.

## Replay

Use Node.js 22 or newer and the exact npm lock:

```bash
npm ci --prefix web/scene-renderer --ignore-scripts
npm exec --prefix web/scene-renderer -- playwright install chromium
npm test --prefix web/scene-renderer
node web/scene-renderer/cli.mjs smoke --out artifacts/scene-renderer-smoke
```

The smoke command exports a primitive pelican and bicycle, a frame-colour edit,
and an adversarial plane. It uses the official Three.js GLTFExporter and Khronos
glTF Validator, then loads each frozen GLB once and captures four views. It
checks repeat export bytes, repeat capture pixels on the **same runtime**, a
visible colour edit, and the expected flat-fixture diagnostic. The unit check
also verifies that the colour edit preserves all geometry bytes and that
malformed/external-resource inputs fail. These checks do not establish
cross-machine pixel identity or general detection of billboard tricks.

To run the pieces separately:

```bash
node web/scene-renderer/cli.mjs reference --out artifacts/scene-reference
node web/scene-renderer/cli.mjs render --trusted-fixture \
  --input artifacts/scene-reference/initial/scene.glb \
  --out artifacts/scene-reference/initial
node web/scene-renderer/cli.mjs validate \
  --input artifacts/scene-reference/initial/scene.glb \
  --out artifacts/scene-reference/initial
blender --background --factory-startup --python-exit-code 1 \
  --python scripts/build_blender_scene_fixture.py -- \
  --output artifacts/blender-reference
```

The Blender script creates `initial` and `colour-edit`, each containing
`scene.blend`, `scene.glb` and `fixture-metadata.json`. It reopens both native
files with script auto-execution disabled, exports `reloaded.glb`, and requires
the object counts and GLB bytes to match on that runtime. The per-variant
`native-reopen-receipt.json` records those comparisons and actual file hashes.
Pass the original GLBs through the same render command. The script uses native `bpy` and Blender's bundled
glTF exporter; it deliberately reports `blender-bpy-reference`, not
`blender-app`. Blender 4.3.2 fixture execution does not qualify the official
Blender MCP bridge, whose current documentation requires Blender 5.1 or newer.

Use a fresh output directory for each attempt. Reference creation, rendering
and validation refuse an output containing `scene-submission.json`, including
a symlink at that path. Sealing and admission belong to the Python scene
contract, after capture has finished.

## Common capture profile

Both producers deliver glTF 2.0 with Y up. The Blender fixture explicitly maps
the reference coordinates to native Z up and exports with `export_yup=True`.
The viewer loads each GLB once, ignores embedded cameras/lights, centres its
bounds and applies one uniform scale. Four orthographic views use azimuths
45, 135, 225 and 315 degrees, at 20 degrees elevation. Captures are 512 × 512,
with the same neutral background, lights, output colour space, no shadows,
no animation and no antialiasing. The source is never rerun for a new camera.

The initial profile is deliberately narrow: static untextured meshes with
embedded buffers, a 16 MiB file limit, bounded nodes/accessors and a small
material-extension allowlist. It excludes textures, skins, animation and
compression. The axis-extent diagnostic is not an all-purpose proof of 3D;
semantic recognition and multi-view coherence remain unassessed.

Each rendered directory gains `validator-report.json`, `render-metadata.json`
and four `view-*.png` files. The validator report binds the complete official
report to `scene_sha256`. Render metadata records the frozen scene hash,
per-view hashes and camera matrices, actual browser/graphics/library versions,
renderer/fixture source hashes and npm lock hash. Reported validator results
are observations, not signed attestations.

## Runtime boundary

The browser runs without an OS sandbox in this reference worker. The
`--trusted-fixture` flag acknowledges that restriction; it does not make an
unreviewed asset safe. Browser requests are restricted to the local static
viewer and embedded scene, and external GLB resources are rejected, but these
measures do not substitute for an isolated execution environment. Arbitrary
model source execution remains out of scope and unqualified.

By default, use the Chromium revision installed by the pinned Playwright
package. An explicitly supplied `PELICAN_CHROMIUM_EXECUTABLE` can select an
existing runtime; set `PELICAN_CHROMIUM_SOURCE` to its exact distribution and
version. The actual browser version, binary hash and override path are recorded.
Changing the browser or graphics stack requires a fresh capture receipt. A
temporary runtime workaround belongs outside the product's dependencies.
