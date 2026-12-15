# Penpot application condition

Penpot's **official MCP server and Plugin API** are the preferred Stage 2 integration.
PelicanBench maintains the benchmark protocol and qualification evidence, not a second
application bridge. The condition ID is `penpot-app`; record API control separately from
GUI-only control. Krita CLI remains historical proof-of-concept evidence.

## Native qualification helpers

[`qualification/reference.mjs`](qualification/reference.mjs) contains three small trusted
reference functions: `createReference`, `inspectReference`, and `editReference`. They use
Penpot's documented API to create an editable pelican and bicycle, inspect the same
objects, export SVG markup, and recolour the bicycle frame while retaining its object ID.
The helper is not an agent policy or a model submission. Syntax checks are E1 evidence;
no live Penpot qualification is claimed by its presence.

Use the upstream [`execute_code` tool](https://help.penpot.app/mcp/) in a disposable file.
Copy the function definitions into its code argument, removing the ES module `export`
keywords, and explicitly invoke the desired function. Keep each returned result outside
the application as a checkpoint. Do not rely on a persistent JavaScript variable between
tool calls. The initial invocation is:

```javascript
return await createReference(penpot, "qualification-001");
```

Pass the complete saved JSON checkpoint to later calls:

```javascript
return inspectReference(penpot, checkpoint);
// A separate recorded tool call:
return await editReference(penpot, checkpoint);
```

The snippets operate on the currently selected file/page and refuse a duplicate attempt
name. `inspectReference` rejects a different file/page and missing objects. A failed call
may leave partial work; keep its error and inspect the document rather than silently
retrying creation. History blocks group edits for the application's undo UI; they do not
claim to provide a programmatic undo or rollback API.

Inspection also checks the supported checkpoint version and condition, a unique
inventory of at most 1,024 shapes, the named attempt board and bicycle frame, and
board ancestry before export or mutation. It permits intermediate groups and rejects
cycles or ancestry exceeding 64 visited shapes. These checks establish containment
and reference consistency; they do not authenticate a checkpoint or qualify Penpot.
The mock boundary suite is `tests/contract/penpot_reference_contract.mjs`.

The [disposable native qualification](qualification/README.md) now supplies a pinned
GitHub Actions implementation of this sequence using Penpot 2.20.0's official integrated
MCP/plugin. It retains separate actual application evidence if run successfully. Its
non-live boundary tests and configured workflow do not qualify Penpot on their own.

## Qualification sequence and retained evidence

1. Pin the Penpot release or container digest, official MCP revision, plugin/API version,
   browser build, observation method, control method, and model/runtime when applicable.
2. In an empty disposable document, run creation and retain tool requests, responses,
   errors, object state JSON, SVG, screenshot, and a native Penpot project export.
3. Close and reopen that project, inspect the saved IDs, then run the colour edit as a
   separate tool call. Retain the second state, SVG, screenshot, and native export.
4. Compare the states: frame ID and geometry persist; its stroke changes; unrelated object
   IDs and geometry persist. Test native undo through the supported application surface
   and retain the restored state. A scripted recolour is only one editability fixture.
5. Repeat at least one interruption/reconnect and failed-call case. Preserve failed attempts
   and tool timeouts in the denominator. Record whether a visible tab/plugin session is
   required; current upstream documentation differs between hosted and local deployments.

Only captured application evidence may advance T15's application work package. The
existing PelicanCanvas fixtures validate the benchmark's own environment and do not
qualify Penpot. The standalone `python -m pelicanbench.scene_cli` module handles 3D scene bundles; 2D Penpot exports
continue through the existing SVG/state artifact path.

## Upstream references

- [Official MCP setup and tools](https://help.penpot.app/mcp/)
- [Official server source and deployment instructions](https://github.com/penpot/penpot/tree/develop/mcp)
- [Plugin API and SVG markup export](https://doc.plugins.penpot.app/interfaces/Penpot)
- [Paths](https://doc.plugins.penpot.app/interfaces/Path) and [fill properties](https://doc.plugins.penpot.app/interfaces/Fill)
- [History blocks](https://doc.plugins.penpot.app/interfaces/HistoryContext)

Reviewed 15 December 2026. No live account, deployment, or application session is assumed.

## Cycling settings

The optional third argument to `createReference` adds an editable context using native
paths and ellipses. Use `beach-footpath`, `velodrome`, `enduro-world-championships`, or
`belgian-cobbled-classic`:

```javascript
return await createReference(penpot, "cycling-beach-001", "beach-footpath");
```

The returned checkpoint includes the scenario and `pelican-cycling-context/0.1`
experiment identity. Retain it and use the same inspect/edit/reopen sequence above.
This creates native scene objects rather than importing a flattened image. Each context
must still pass live save/reopen/edit/recovery qualification. These trusted reference
functions are not model attempts and cannot fill the primary comparison cells.

The new standalone `python -m pelicanbench.cycling_cli` module records cycling artifacts.
Penpot static attempts require the native project, safe SVG export, canonical preview,
and action/observation trajectory. Penpot video is a supplementary planned route;
no native timeline or video-export capability is assumed.
