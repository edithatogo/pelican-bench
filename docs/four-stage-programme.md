# Four-stage programme: editable visual construction

**Decision date:** 15 December 2026 (Australia/Brisbane).  
**Experiment:** `pelican-four-stage/0.1`.  
**Status:** experimental engineering; no calibrated comparison or application qualification.

The programme compares how the same semantic brief is constructed and edited through
four authoring routes. The condition catalogue is
[`benchmark/experiments/four-stage-v1.json`](../benchmark/experiments/four-stage-v1.json).
Its `v1` names this catalogue version; it does not amend the frozen SVG V1 study.

| Stage and condition | Representation | Authoring route | Current scope |
|---|---|---|---|
| 1: `svg-code` | 2D vector | Direct SVG source | Reuse the existing SVG path; preserve heritage identifiers |
| 2: `penpot-app` | 2D vector | Native operations through Penpot's official MCP/Plugin API | Qualification candidate; no production application claim |
| 3: `threejs-code` | 3D scene | Three.js source and GLB export | Trusted reference fixtures and a common viewer |
| 4: `blender-app` | 3D scene | Stateful tools through Blender Lab's official MCP integration | Qualification candidate; a local Python fixture is not this condition |

This is a conceptual 2D/3D by source/application design. Different applications,
tool bandwidth and rendering pipelines remain part of each model-plus-tool system.
It is not yet a controlled factorial study. Agentic feedback is recorded separately:
source authoring may also inspect renders and revise its output.

## Preserve the existing study

The public heritage prompt remains "Generate an SVG of a pelican riding a bicycle."
Its prompt, one-shot condition and existing IDs stay unchanged. The SVG V1 task files,
locks, renderer commitments, rubrics and study identities are not rewritten for this
extension. See [D001, D012 and D013](decision-log.md) and
[Willison's original account](https://simonwillison.net/2024/Oct/25/pelicans-on-a-bicycle/).

Use an explicit semantic pairing record when comparing related 2D and 3D briefs.
Do not replace existing scenario hashes to manufacture identical IDs across viewpoints.
Develop adapters only with public or synthetic tasks, never with sealed challenge items.

## Use upstream tools

Penpot's official integration is the first vector-application candidate. Figma is an
optional comparison. Inkscape remains an independent renderer and export fallback;
its command line alone is not evidence of an interactive drawing agent.
`krita-cli` is historical proof-of-concept work with no ongoing production dependency
or PelicanBench maintenance commitment. PelicanCanvas remains the deterministic
fixture/reference environment, without requiring every upstream tool to imitate it.

Qualify the chosen application, MCP server, plugin, browser and tool definitions
together. A development-branch README establishes intended capability, not a frozen
deployment. Verify Penpot create, inspect, path editing, grouping, undo, export,
save/reload, failure reporting and reconnect behaviour in the selected environment.

For Blender, distinguish a single Python program from an observed, stateful tool loop.
The official MCP candidate needs its supported Blender version and a separate live
qualification. The available Blender 4.3.2 reference generator is diagnostic
`blender-bpy-reference`; it is not a fifth stage, a qualified `blender-app` run, or GUI
control. Its purpose is to exercise native save/export and the common viewer.

Source documents: [Penpot MCP](https://help.penpot.app/mcp/),
[official MCP source](https://github.com/penpot/penpot/blob/develop/mcp/README.md),
[Penpot Plugin API](https://doc.plugins.penpot.app/interfaces/Penpot),
[Figma canvas writing](https://developers.figma.com/docs/figma-mcp-server/write-to-canvas/),
[Inkscape CLI](https://wiki.inkscape.org/wiki/Using_the_Command_Line), and
[Blender Lab MCP](https://www.blender.org/lab/mcp-server/).

## Artifact and assessment boundary

Three.js retains source; Blender retains its native scene. Both export a frozen GLB.
The benchmark-controlled viewer loads that export and renders the same camera,
lighting, material and image policy for both routes. It does not re-execute submitted
authoring code for each assessment view. Native beauty renders are secondary outputs.

The initial common subset is static geometry with simple opaque materials. Preserve
native files because interchange export need not preserve every modifier, shader or
other authoring feature. Use the upstream [Three.js GLTFExporter](https://threejs.org/docs/pages/GLTFExporter.html)
and [Blender glTF exporter](https://docs.blender.org/manual/en/dev/addons/scene_gltf2.html).
[Khronos glTF validation](https://github.com/KhronosGroup/glTF-Validator) checks format
conformance; basic bundle framing and hash checks are a separate, weaker result.

The scene bundle reuses `ArtifactRecord` for paths, media types and hashes. Its
manifest records experiment, condition, attempt identity and outcome, runtime,
native and exchange paths, and any trajectory or validator report. The intake
receipt establishes bounded artifact integrity only. It grants neither semantic
success nor empirical eligibility. A coherent failed attempt can have `valid=true`
with `attempt_status=failed`; preserve it in the denominator. A successful scene
requires both intact evidence and `attempt_status=success`, followed by the
separate rendering and assessment checks.

The implementation uses `src/pelicanbench/scenes.py`, the trusted fixture producers,
and `web/scene-renderer/`. Refer to the renderer's README for its actual commands,
camera profile and replay limits. Reference output is engineering evidence only;
the verifier does not execute untrusted scene programs or qualify a sandbox.

## Conditions to lock before model execution

| Policy | Required decision |
|---|---|
| Starting information | Same semantic brief; blank application or neutral infrastructure without animal/vehicle geometry |
| Assets | Generic primitives allowed; premade task-specific scenes and undisclosed generative delegates excluded |
| Native application construction | Generic application operations with a trace; importing a completed SVG/GLB belongs to a separate transfer condition |
| Feedback | Retain initial output, then use a bounded visual revision policy; preserve one-shot heritage separately |
| Edit | Change the bicycle frame colour and assess preservation of the bird; add pose changes only under a declared protocol |
| Resources | Lock wall time, model usage, actions, retries, observation resolution and worker resources before a model campaign |
| Identity | Bind protocol, model revision, tool definitions, runtime, assets, budget and render profile to the attempt |
| Failures | Retain invalid exports, timeouts, tool errors and incomplete attempts in the denominator |

Application tools that delegate the whole drawing to an undisclosed generative model
change the evaluated system. Whole-scene source execution remains source authoring
even when launched by an application tool. API control does not establish GUI skill.

The catalogue enables no model campaign and supplies no inferred default spending
budget. A subprocess timeout and MCP connection do not establish isolation: generated
code needs a qualified worker with filesystem, network and resource boundaries.
Foundation work on receipts, judge eligibility and calibration remains owned by the
existing tracks, rather than being duplicated in this extension.

## Measure the artifact and its controllability

Report completion, semantic compliance, presentation, spatial consistency,
edit success/preservation, and resource use separately. Render multiple prescribed
views, including the opposite side. Retain individual frames, camera definitions,
before/after artifacts and traces. A contact sheet is a viewing convenience.

Geometry counts and object names are diagnostics, not semantic evidence. A planar
picture or a scene that works from only one viewpoint must be exposed by the view
policy. An adversarial fixture does not prove that an automatic semantic detector
exists. Keep eligibility/firewall checks ahead of any judging; calibrate spatial
questions and multiview aggregation independently of the SVG rubric.

Views, edits and checkpoints from one creation are repeated observations of that
run, not independent replicates. Report within-2D and within-3D comparisons first.
An overall cross-media score requires a separate justification and versioned protocol.
Record time and cost directly; the existing mean-of-step-scores trajectory summary
must not be relabelled as elapsed-time efficiency.

## Implementation and evidence sequence

Scene intake runs through `python -m pelicanbench.scene_cli record` and
`python -m pelicanbench.scene_cli verify`. The standalone entry point preserves
the main CLI bytes bound by the current V1 protocol lock. Scene contracts and
runtime identities remain part of the separate experimental programme.

| Owner | Smallest useful delivery | Remaining qualification |
|---|---|---|
| T15 / existing `T15-P2-W02` | Upstream Penpot qualification contract and native-operation examples | Live create/inspect/edit/export/reload and recovery receipt |
| T21 / `T21-P1-W01` | Delivered: bounded scene-bundle intake and explicit failures, E2 | Execution isolation and semantic assessment remain separate |
| T21 / `T21-P1-W02` | Delivered: native/source fixtures, GLB, common views, colour edit and Blender native reopen, E2 | Live MCP control and cross-runtime replay remain separate |
| T21 / `T21-P2-W01` | Official Blender MCP in a supported, isolated runtime | Observed live tool loop and replay; Python export alone cannot close it |
| T21 / `T21-P2-W02` | Locked public operational pilot, then calibrated comparison | Real model attempts, human/judge calibration and independent reproduction |

T21's earlier completed prototype covered sequence-score helpers. The static reference
slice now has [retained E2 evidence](../benchmark/evidence/advisory/t21/README.md).
No application is qualified by installing a
package or writing a configuration file. Promote each evidence claim only after its
actual checks, preserving the separate E1, E2, E3 and E4 meanings.

Static scenes come first. Animation, rigging, physics, broad application transfer,
new orchestration layers and a second results database are outside this slice.
