# T21: Video, animation, 3D and cross-application transfer

## Overview

Implement the static Three.js and Blender scene routes for the four-stage programme, using one GLB assessment path before expanding to animation, rigs or cross-application transfer.

## Intended inference and scope

The experiment `pelican-four-stage/0.1` adds `threejs-code` and `blender-app`.
Both construct the same intended scene independently and retain native artifacts.
The Blender application condition requires observed stateful tool use; trusted
`blender-bpy-reference` exports are engineering fixtures and do not qualify it.

The previous completed prototype supplied frame-score aggregation in
`media_contracts.py`. It did not implement a 3D renderer, native application control
or calibrated spatial assessment. The expanded prototype is therefore partial.
Frozen SVG V1 tasks, scores, locks and heritage identities remain unchanged.

## MoSCoW requirements

### Must

- Retain source/native artifacts and a frozen self-contained GLB export.
- Use upstream Three.js/Blender export and a single benchmark-controlled viewer.
- Render a declared multiview profile without re-running submitted scene code.
- Bound scene-bundle intake, check artifact hashes and retain explicit failure outcomes.
- Distinguish basic integrity from full glTF validation, semantic quality and application qualification.
- Retain initial and colour-edited scenes with visible preservation evidence.
- Use official Blender Lab MCP for live application qualification; require its supported runtime.
- Bind condition, model, tool, feedback, asset, budget and runtime identities before a campaign.
- Keep engineering fixtures at E1/E2 and application/calibration/reproduction claims separately evidenced.

### Should

- Start with static geometry and simple opaque materials supported by both exports.
- Include planar, malformed, missing-artifact and identity-drift counterexamples.
- Reuse existing `ArtifactRecord`, provenance, failure accounting and calibrated scoring boundaries.
- Keep exported scenes inspectable when native materials or modifiers cannot transfer faithfully.

### Could

- Add pose edits and a procedural Blender control to isolate backend/interaction effects.
- Add independent render environments with prespecified tolerance rather than assumed byte identity.

### Won't in this slice

- Require animation, rigging, watertight topology, physics or photorealism.
- Maintain a custom Blender bridge, universal graphics framework or second results database.
- Treat object names, polygon counts or a single beauty render as semantic success.
- Claim GUI ability, live application control or empirical validity from a Python fixture.

## Architecture

```mermaid
flowchart TD
    S[Three.js source] --> G[Frozen GLB]
    B[Blender native scene] --> G
    G --> V[Trusted common viewer]
    G --> R[Views and integrity receipt]
    V --> R
```

## Acceptance evidence

- `T21-P1-W01`: typed bundle intake rejects malformed framing, unsafe paths, missing
  or mismatched artifacts and invalid identities; failed attempts remain explicit.
- `T21-P1-W02`: actual Three.js and Blender-Python exports reopen in the common
  viewer; reference/native files, fixed views and the colour edit are retained.
- `T21-P2-W01`: a supported official Blender MCP runtime produces a stateful
  create/observe/edit/export/reload trace with bounded recovery and isolation evidence.
- `T21-P2-W02`: prespecified attempts, calibrated semantic/spatial assessment and
  independent reproduction support any subsequent empirical comparison.

Bundle intake alone supplies no semantic score. Multiview negative fixtures expose
failure modes for future assessment; they do not prove an automatic semantic detector.
Views and edits are repeated observations of one creation attempt.

## Dependencies, risks and compatibility

Reuse T02/T10 identities and provenance, T07/T09 calibration and analysis, T14/T16
edit/trajectory evidence, T17 isolation/firewall controls and T20 reproducibility.
Existing foundation remediation remains with those owners. Compatibility is an
additive experimental lane with no amendment to SVG V1.

Generated source is executable and needs a qualified worker. Export feature loss,
renderer/hardware drift, scene-specific camera adaptation and application/tool
bandwidth are explicit risks. The trusted fixture pathway does not qualify
untrusted execution or eliminate those confounders.
