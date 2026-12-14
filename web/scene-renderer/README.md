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

## Cycling contexts and video

The additive experiment `pelican-cycling-context/0.1` has separate commands and
profiles. The original static fixture source, validator and capture profile are
unchanged; the original validator still rejects animated GLBs.

```bash
node web/scene-renderer/cycling-cli.mjs reference --out artifacts/cycling/threejs
blender --background --threads 1 --factory-startup --python-exit-code 1 \
  --python scripts/build_blender_cycling_fixture.py -- \
  --output artifacts/cycling/blender --context-root artifacts/cycling/threejs
node web/scene-renderer/cycling-cli.mjs render --trusted-fixture \
  --input artifacts/cycling/threejs/beach-footpath/scene.glb \
  --animation artifacts/cycling/threejs/beach-footpath/animation.glb \
  --out artifacts/cycling/threejs/beach-footpath
```

Repeat the render command for either producer and each of `beach-footpath`,
`velodrome`, `enduro-world-championships` and `belgian-cobbled-classic`. Both
producer commands accept `--setting ID` for a single reviewed fixture. The
Blender producer constructs native geometry from the public primitive context
recipe retained in each Three.js output. This explicit reuse makes the reference
settings consistent; it supplies no evidence of independent model generation.
The native cycling export is tested on Blender 4.3.2. An early capability check
requires scene animation export with unsplit objects and explicit frame sampling;
the older static worker's supported Blender version is not sufficient evidence
that this animated profile can run. The required exporter options are `SCENE`
animation mode, `export_anim_scene_split_object=False`, forced sampling, a
declared frame range and step, sliding animation time to zero, and a static
current-frame export.

CI preserves the existing static pilot's apt runtime, then installs the official
[Blender 4.3.2 Linux archive](https://download.blender.org/release/Blender4.3/blender-4.3.2-linux-x64.tar.xz)
for the cycling pilot and verifies this archive SHA-256 before extraction:

```text
4da1c956673c0485e63054e563ee69198cc8f80d8157dd7592dffc8a6a5592e6
```

This is a reference fixture runtime pin. Current Blender application and MCP
qualification requirements are a separate decision; this pin supplies no live
application-control evidence. Each run still retains its actual version and
exporter capability metadata.

Each setting retains a native `scene.mjs` or `scene.blend`, `scene.glb` frozen at
two seconds, `animation.glb` starting at zero, `context-geometry.json`, producer
metadata and separate static/animation validator reports. The Blender producer
reopens its native file with script auto-execution disabled and requires both
static and animated exports to retain identical bytes on the same runtime.

`cycling-context-four-views/0.1` captures four 512 × 512 orthographic views at
45, 135, 225 and 315 degrees azimuth, 30 degrees elevation, target `[0, 1.3, 0]`
and half-span 6. Scene units stay fixed; there is no per-setting normalization.
`cycling-context-video/0.1` fixes the camera at 45 degrees and samples the frozen
animation at `t_i = i / 12` for 48 frames: four seconds at 12 fps. Frame 47 is at
47/12 seconds; the clip's four-second endpoint is retained but not duplicated.
Source code is never evaluated by the viewer, and each GLB is loaded once for
its own capture profile.

The rider translates, wheels rotate using their outer radius, and pedal/leg
transforms follow a simple two-segment geometric construction. The velodrome
fixture couples crank angle to wheel angle at a fixed 1:2 ratio. The enduro
fixture coasts down a sloped trail. These are illustrative mechanics, with no
anatomical, contact, terrain or physical calibration. Pixel and transform
changes establish observable motion, not correct cycling or semantic quality.

Rendering writes four `view-*.png` files, `render-metadata.json`,
`frames/frame-0000.png` through `frame-0047.png`, `video.mp4`,
`video-metadata.json` and `ffprobe-report.json`. A locally installed FFmpeg
encodes H.264 from the deterministic PNG sequence; ffprobe checks dimensions,
frame count, frame rate and duration. Both binaries' versions and hashes, the
encoder arguments, frozen scene hashes, exact sample times and every frame
hash are retained. Set `PELICAN_FFMPEG_EXECUTABLE` or
`PELICAN_FFPROBE_EXECUTABLE` to override the executables. Encoding is not claimed
byte-identical across FFmpeg builds. The PNGs are the authoritative samples.

As with the original worker, only reviewed reference fixtures are admitted.
`blender-bpy-video-reference` remains a diagnostic producer, not
`blender-app-video`. Model generation, live Penpot/Blender control and calibrated
video assessment require separate evidence. One clip and its repeated frames
are one attempt. Both scene and cycling submission manifests prevent later
commands from overwriting sealed outputs.
