# Agentic drawing strategy

The [four-stage programme](four-stage-programme.md) adds native application
conditions beside source authoring. T15 owns `penpot-app`; T21 owns `blender-app`.
Neither is qualified by the existing deterministic agent fixtures.

## Reuse an upstream application interface

| Application | Role | Qualification still required |
|---|---|---|
| Penpot official MCP and Plugin API | First native vector-application candidate | Pinned runtime, native paths, observations, edits, export, save/reload and recovery |
| Figma official MCP | Optional commercial comparison | Account/service identity, capability availability, cost and the same artifact/trace evidence |
| Inkscape | Independent SVG renderer and export fallback | A separate control contract before any interactive-agent claim |
| Krita / `krita-cli` | Historical proof-of-concept artifacts and trajectory import | No production dependency or ongoing controller maintenance |
| Blender Lab MCP | Native 3D application candidate under T21 | Supported isolated runtime and an actual stateful observed tool loop |

Use official generic shape, path, transform, style and inspection operations.
Do not maintain a replacement controller or a task-specific "draw pelican" tool.
A completed SVG imported in one operation is an import/repair condition, not native
construction. A hidden generative delegate must be declared as a different system.

Sources: [Penpot MCP](https://help.penpot.app/mcp/),
[Penpot Plugin API](https://doc.plugins.penpot.app/interfaces/Penpot),
[Figma canvas writing](https://developers.figma.com/docs/figma-mcp-server/write-to-canvas/),
[Inkscape CLI](https://wiki.inkscape.org/wiki/Using_the_Command_Line), and
[Blender Lab MCP](https://www.blender.org/lab/mcp-server/).

## Retain PelicanCanvas as the deterministic reference

PelicanCanvas supplies the current bounded action/state contract, checkpoints,
undo and event traces for fixture verification. Preserve those tests and the
OpenEnv consumer contract. Upstream application capability and error behaviour
remain visible; the benchmark does not need to recreate every app behind a
single least-common-denominator drawing API.

## Application qualification

The existing `T15-P2-W02` work package owns real vector-application validation.
Record the exact app, plugin, server, browser and tool definitions. Exercise
create, inspect, native edit, grouping, undo, export, save/reload and reconnect
against a public fixture. Retain native files, SVG, before/after renders, actions,
observations, failures and measured usage. Browser/tab lifecycle support must be
measured in that deployment before claiming unattended operation.

## Trajectory outcomes

Retain initial/final outputs, regressions, recovery, repeated state, tool errors,
local preservation, elapsed time and model usage. The current trajectory
`area_under_curve` is a mean of observed step scores; it is not time-normalised
efficiency. Lock feedback and budget policies before comparing conditions, and
count revisions as observations within a run rather than new independent trials.
