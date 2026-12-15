# Cycling contexts: static 2D, static 3D and video

**Experiment:** `pelican-cycling-context/0.1`.  
**Status:** experimental engineering; application qualification and empirical comparison remain separate.

The programme places the pelican and bicycle in four settings, then develops each
setting through static 2D, static 3D and video. It reuses the authoring routes from
the [four-stage programme](four-stage-programme.md). Its machine-readable source is
[`benchmark/experiments/cycling-context-v1.json`](../benchmark/experiments/cycling-context-v1.json).
The heritage prompt, frozen SVG V1 study, r5 reference evidence and earlier
`pelican-four-stage/0.1` catalogue retain their existing meanings and bytes.

The receiving branch includes the SVG protocol amendments on main, including
`PB-PROTOCOL-2026.08-r6`. References to r5 below identify the historical static
evidence, not the current protocol revision. Current SVG preparation changes are
recorded prospectively in the amendment ledger; they do not relabel or regenerate
the archived cycling or static-scene receipts.

## Four paired semantic briefs

Each row supplies one medium-independent brief. The condition adds the requested
artifact and tool instructions; it must not silently add helpful scene information
to just one authoring route.

| Scenario ID | Shared brief | Distinctive evidence |
|---|---|---|
| `beach-footpath` | A pelican rides a bicycle along a paved beachfront path beside sand and the sea. | Path, sand and shoreline; a bicycle and riding posture suitable for a leisure scene |
| `velodrome` | A pelican rides a track bicycle in a smooth banked velodrome, following the track. | Track banking and lines, a track bicycle, continuous movement following the track; curve-following and lean apply when a bend is depicted |
| `enduro-world-championships` | A pelican on a full-suspension mountain bike descends a marked rocky enduro special stage in a generic world-championship race setting. | Descending off-road terrain, rocks or roots, marked race corridor and appropriate mountain-bike equipment |
| `belgian-cobbled-classic` | A pelican on a road bicycle races over a cobbled road in a generic Belgian one-day classic, with Flemish rural or village race surroundings. | Cobbles, road-race context and Flemish surroundings; a short cobbled rise is permitted |

These are original generic depictions. The beach path is not a claim about a real
location's cycling rules. The event scenes require no sponsor logos, named riders,
copyrighted photographs, footage or exact race routes. A race's championship tier
or one-day status cannot be verified from scenery alone: assess the specified
visual setting and equipment, not invented evidence of real event participation.

### Sporting basis and modelling choices

UCI describes track cycling in banked velodromes and track bicycles with fixed
gearing and no brakes. This supports a distinct equipment and crank-motion
expectation. The benchmark chooses a short track segment rather than requiring
an entire lap or a bend. [Track context](https://www.uci.org/article/what-is-track-cycling/6yFQsdYGiuw1bIWiLS6Hxq);
[track equipment](https://www.uci.org/article/seven-steps-in-the-pursuit-of-speed/3LsvJAfePeRu6M9qJieNah).

Here, enduro means pedal-powered mountain-bike enduro. UCI describes mostly downhill
timed special stages linked by liaisons, using full-suspension bikes for technical
terrain. The benchmark depicts a short special-stage descent; coasting or standing
on the pedals is acceptable. Constant pedalling, jumps and a suspension simulation
are not prerequisites for this first clip. [UCI enduro explainer](https://www.uci.org/article/uci-mountain-bike-enduro-and-e-enduro-world-championships-a-brief-history-and-explainer/1XgUcMekwE2XYfypon9yze).

The Belgian setting draws on the cobbles, short climbs, valleys and villages
described by UCI for Flanders. It depicts a generic Belgian road race, without
reconstructing a named event or claiming a specific venue. [UCI Flanders account](https://www.uci.org/article/the-cobbled-climbs-of-the-tour-of-flanders-ronde-s-epic-soul/5AbNl6K790vT5yQaj93Rkb).

## Primary matrix: 24 cells

| Media stage | Source authoring | Application authoring | Cells across four settings |
|---|---|---|---:|
| Static 2D | `svg-code` | `penpot-app` | 8 |
| Static 3D | `threejs-code` | `blender-app` | 8 |
| Video from 3D | `threejs-video` | `blender-app-video` | 8 |
| **Total per model and independent replicate** | | | **24** |

The matrix is a planned experiment, not 24 executed model runs. Source authoring
may also use bounded visual feedback. Native application conditions require an
observed upstream tool loop and retained native state; a generated Blender Python
script remains a separately labelled reference producer.

### Supplementary 2D animation

`svg-video` and `penpot-app-video` are explicit supplementary conditions, excluded
from the primary 24. SVG source can supply a separately evidenced animated 2D
sequence. A Penpot temporal route first needs a supported authoring/export path;
if it uses an external animation engine, identify that hybrid system. A static
Penpot export alone does not establish application animation capability.

Both supplementary routes use the same four semantic briefs and retain source,
native state where applicable, ordered frames and timing evidence. Their profiles
and qualification must be recorded before their results are pooled or compared.

## Pair scenarios without confusing attempts

Use the catalogue's versioned `pair_id` to relate the same brief across media.
Each primary cell starts from a fresh document or neutral tool infrastructure,
with its own model, condition, prompt, runtime, budget, replicate and attempt
identity. Completed pelican assets from another primary cell are not supplied as
inputs. Keep feedback, reference information and allowable assets explicit.

Implementation progresses from 2D to 3D to video. A separate transfer experiment
may instead animate a previously generated static artifact or reconstruct 3D
from a 2D output. Such an attempt records its parent artifact and attempt hashes;
it is not pooled with independently created primary outputs.

Engineering fixtures may reuse a hand-authored scene to test several exporters
and outputs. For example, four SVG bundles plus four Three.js video bundles and
four Blender-Python video bundles provide 12 reference creation bundles. Static
GLBs and four-view images retained inside a video bundle are linked derivatives,
not extra independent attempts and not an executed 24-cell model campaign.

## Separate static and temporal profiles

The new profiles do not enable animation inside the previous static renderer
contract. The first reference clips use short, bounded settings to keep replay
cost predictable. They require their own temporal calibration before scientific
performance claims.

| Profile | Fixed reference settings |
|---|---|
| `cycling-context-four-views/0.1` | 512 × 512; four orthographic azimuths 45°, 135°, 225°, 315°; elevation 30°; target `[0, 1.3, 0]`; half-span 6; Y up |
| `cycling-context-video/0.1` | 4 seconds at 12 frames/second; 48 frames of 512 × 512; one continuous shot; fixed 45° azimuth and the same elevation, target and span; no audio |

Sample frame `i` at `t = i / 12` for `i = 0 … 47`. Do not add a duplicate frame
at `t = 4`. Keep the world-to-camera mapping fixed for the clip and do not normalise
each frame's bounds. Apparent motion caused only by moving the camera must not
stand in for the requested progression along the course.

Freeze the animated asset before assessment, then sample its timeline. Do not
re-execute submitted authoring code in response to every assessment time or view.
Retain the native source or project, the static/animated export, ordered frames,
timestamps, final video, encoder command/version, media probe and hashes linking
the outputs. Static views and video frames are observations of the same creation.

Format checks establish frame order, dimensions, timing and artifact identity.
They do not establish a convincing pelican, correct motion or application control.
A media probe bound to the video is not independently authenticated execution
evidence. A coherent failed attempt may have `valid=true` as an integrity record;
its `attempt_status=failed` still excludes it from successful-output counts.

## Assessment contract

Keep semantic, structural and temporal findings separate. The following criteria
are a protocol proposal until supported by calibration; the reference generators
do not supply a validated judge.

| Layer | Assess | Evidence and limits |
|---|---|---|
| Shared semantics | Pelican identity, bicycle structure, riding relation, setting, equipment context and presentation | Visible artifact evidence; object names and labels do not prove success |
| Static 3D | Form and relation consistency across prescribed views | Retain the views; a valid GLB or a favourable single angle is insufficient |
| Temporal | Identity/structure continuity, progression through the setting, contextual wheel/crank motion, rider/terrain relation and camera continuity | Review the sequence, not only its best frame |
| Integrity | Native artifacts, hashes, frame sequence, profile compliance, failures and runtime provenance | Passing integrity alone confers no semantic or empirical eligibility |

For each criterion, use `satisfied`, `violated`, `not-assessable` or
`not-applicable`, with an artifact, view, frame or time reference and a reason.
An unassessed dimension is neither a zero nor a pass. Preserve criteria separately
instead of importing SVG weights into a cross-media composite.

Motion expectations depend on the setting. Track crank motion remains coupled
to the wheels; a descending enduro rider may coast. Judge continuity and terrain
relations in context. Low-frame-rate wheel aliasing, a legitimate hold or a brief
occlusion must not automatically be called corruption. Missing or duplicate frame
records violate sequence integrity; repeated pixel content is a separate temporal
observation. Source motion diagnostics do not establish calibrated biomechanics or
tyre-contact physics.

Calibrate temporal questions and sampling separately from static SVG/3D judging.
Record local or worst-interval failures alongside any sequence summary so that
strong frames cannot conceal an identity change, broken bicycle or jump in time.
Frames, views, checkpoints and revisions remain dependent observations within a
creation attempt. Report by scenario and condition, retain all failure denominators,
and avoid generalising these four purposively chosen settings to all cycling scenes.

## Ownership and delivery

| Owner | Work | Acceptance boundary |
|---|---|---|
| T15 / `T15-P1-W01` | Contextual SVG/Penpot reference briefs and vector artifacts; supplementary animated 2D route | Fixture evidence is separate from live Penpot qualification under existing `T15-P2-W02` |
| T21 / `T21-P1-W03` | Contextual static 3D scenes and new four-view profile | Preserve old r5 receipts and the earlier experiment; qualify new outputs separately |
| T21 / `T21-P1-W04` | Native/source animation, frozen timeline capture and bound video evidence | Ordered frames and replay checks; no model-performance or physics claim |
| Existing T21 P2 owners | Supported Blender control, operational model pilot and calibrated comparison | Real application traces, locked study profiles and independent reproduction remain required |

Use upstream drawing, modelling, export and encoding capabilities. Keep the owned
code at the scenario, profile, evidence and assessment boundaries. No new custom
editor, application bridge, physics engine or results database is needed for this
reference slice. Promote completion or E2 only after actual receipts and the
repository harness; configuration and file presence do not complete a condition.

## Implemented reference slice and commands

The [15 December evidence](../benchmark/evidence/advisory/t21/cycling-context/README.md)
records the complete 12-bundle pilot, eight videos, native Blender reopen and two
same-runtime capture/encoding replays. All four SVG contexts are verified; the
Penpot helper creates native contextual objects but awaits live qualification.
T21's static/video reference packages are E2, with empirical gates unchanged.

```bash
uv sync --frozen --extra dev --extra analysis
npm ci --prefix web/scene-renderer
uv run --frozen python scripts/run_cycling_reference_pilot.py --output artifacts/cycling-pilot
uv run --frozen python -m pelicanbench.cycling_cli verify \
  --bundle artifacts/cycling-pilot/threejs/beach-footpath
```

Install Chromium for the pinned Playwright package and an appropriate reference
Blender, FFmpeg and ffprobe as described in the
[renderer instructions](../web/scene-renderer/README.md). Use a new directory for
every run. The pilot writes declarations and sealed `cycling-submission.json`
files, preserving all attempts when a producer or capture fails.

Existing artifact directories can be sealed without executing their contents:

```bash
uv run --frozen python -m pelicanbench.cycling_cli record \
  --bundle artifacts/my-attempt \
  --declaration artifacts/my-attempt-declaration.json \
  --receipt artifacts/my-attempt-receipt.json
```

The declaration follows
[`cycling-submission.schema.json`](../benchmark/schemas/cycling-submission.schema.json),
omitting `artifacts`, which the recorder computes. A video failure still declares
`"video": {}` to retain the intended fixed profile even when no frames exist.
Keep receipts outside sealed directories. Intake checks artifact identities and
declared profile consistency; it does not launch model-authored code or authenticate
the execution behind an attached report.
