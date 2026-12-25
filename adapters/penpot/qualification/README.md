# Disposable native Penpot qualification

Run **Native Penpot qualification** in GitHub Actions. It checks out the exact pull-request
head and runs the official application, integrated MCP server and bundled plugin on a
disposable runner. It makes **zero model calls** and creates only an upstream demo profile
inside that stack. No hosted Penpot account, real participant, external credentials,
paid service or production deployment is needed.

The pinned native fixture passed all four cycling contexts in
[run `49535088966`](https://github.com/edithatogo/pelican-bench/actions/runs/49535088966)
at source `406c011cc36e61ff8b206227ce626a027fd8c88c`. Its actual runtime/native receipts,
source hashes, 267 action/artifact hashes and eight native archives were read back and
verified. This establishes bounded E2 application evidence for the declared contract.
Semantic calibration, animation, independent replay, empirical model/participant trials
and production operation remain separate. The broken plugin `File.export` method is
explicitly excluded; native file export uses the declared visible application UI below.

## Runtime and isolation

`runtime.json` pins Penpot **2.20.0**, upstream commit
`4651a5962ffe83925d775d1b80af4e702e9fab81`, and six Docker image index digests and
Linux/amd64 manifest digests. These were read from Docker Hub's registry on 15 December
2026. The four application images' configuration labels independently identify that
same commit/release; the runner checks them again after pulling. The plugin comes from
the pinned frontend image. Its actually loaded assets, live MCP tool definitions,
browser version/executable hash and existing Playwright 1.66.0 lock are receipt-bound.
No floating application tag is executed.

`compose.json` is Docker Compose in JSON syntax, requiring no added parser dependency.
It uses an internal network, CPU/memory/process limits and no host directory mounts.
Only frontend port `127.0.0.1:9001` is requested for publication. If Docker inspection
shows that this exact requested mapping is absent, a bounded host process relays that
same loopback port to the owned frontend's inspected private IPv4 on port 8080. The
selector verifies the exact container and pinned image identities, Compose ownership,
sole internal bridge membership and agreement between container/network inspection;
unexpected mappings or targets fail closed. An effective Docker mapping is used directly.
This does not attach an external network or change the browser origin. Database and asset volumes are bounded
temporary memory filesystems. Upstream PostgreSQL/Valkey entrypoints retain only the
capabilities needed to initialize disposable storage and drop user; other services
drop all capabilities. Every service disallows privilege escalation. The containers
retain their upstream writable runtime filesystems; read-only-root compatibility is
not claimed.

Registration, mail, telemetry, external fonts/templates, developer REPLs, webhooks and
the administration console are disabled. The frontend enables the upstream
`enable-air-gapped-conf` entrypoint mode to remove external Nginx proxy locations;
disabling the font/template UI alone still leaves startup-time external DNS resolution.
MCP remote/multi-user mode removes local
filesystem tools. The actual tool list must be exactly the four ordinary upstream tools,
and `export_shape` must not expose `filePath`. Browser HTTP/WebSocket traffic is restricted
to the loopback application. Containers cannot reach external services during replay;
image/browser installation precedes execution using the declared public sources.

Limits are 160 MCP requests, 150 seconds per request, 20 minutes for the native trajectory,
16 MiB per response/artifact and 128 MiB for native artifacts. Actions has a 40-minute
limit including pulls/startup/cleanup. There are no automatic drawing retries. Failure
ends replay and retains the dispatched requests and four predeclared context states,
including failed and not-started contexts.

The optional relay accepts at most 32 concurrent connections, reserves at most 1 GiB of
forwarded bytes across both directions, reads chunks no larger than 64 KiB, and uses
three-second connect/send timeouts and a 180-second idle timeout. These transport limits
accommodate the bounded browser and WebSocket trajectory without changing its existing
request, artifact or wall-clock limits. It copies opaque bytes and preserves half-close;
it performs no DNS lookup, HTTP redirect or external connection. Its receipt records
mode, identity, budget counters and shutdown. Exceeding concurrency/byte limits or failing
shutdown prevents qualification. Listener and active sockets close before Docker teardown,
including failed teardown. No detached relay process or payload log is created.

## Required trajectory in each context

The unchanged cycling experiment and `reference.mjs` define the four contexts. Each
gets a separate native file and one trusted reference attempt. These engineering fixtures
do not occupy model-comparison cells.

1. Connect the bundled plugin with the visible MCP control. Use official management
   methods to create/open a file and `execute_code` to construct native paths, ellipses
   and a board.
2. Retain initial object state, safe SVG, upstream PNG, browser screenshot and a native
   `.penpot` project through the declared native-file download contract below.
3. Group the two wheels, translate the group and check expected coordinates and unchanged
   unrelated objects. Use native undo twice; check restored geometry and removal of the
   group object.
4. Recolour the original frame blue to red while preserving its ID, path, geometry,
   other styles and unrelated objects. Retain final state/SVG/PNG/project/browser output.
   Verify native undo and redo of the colour edit.
5. Delete the native eye, observe the stale-reference failure and restore it with undo.
   Observe duplicate-attempt refusal without replacing the drawing.
6. Close the tab, observe a disconnected-call failure, open a fresh tab and reconnect.
   Check the original persisted file/page/object IDs and edited state after reload.

The twelve deliberate tool failures stay in the action log and separate expected-failure
records. Unexpected errors remain failures. Partial contexts, missing native projects,
missing plugin identity or failed archive CRCs cannot produce a successful runtime receipt.
The v3 `.penpot` ZIP members are checked without extracting them onto the filesystem.
Qualification also requires the editable JSON objects inside each archive to match the
recorded API state and the initial/final pair to contain only the declared frame-colour edit.

### Separate prototype-interaction candidate

The continuation adds one separate file after the four static contexts. It uses
the pinned public `Board.addInteraction` API to connect two native boards with an
explicit 600 ms delay and a 250 ms linear dissolve. These values are fixture
parameters; they are not measured playback timing. The bundled MCP plugin already
has `content:read` and `content:write`; this probe requests no additional permission.

The existing driver records the public interaction, rejects a checkpoint for the
wrong page, downloads the editable file with the same visible UI contract, closes
the tab and verifies the original file/page/board IDs and interaction after a fresh
connection. The read-only archive verifier checks the manifest, exact board
inventory, geometry, fills and native interaction against both recorded states.
Upstream-created flow metadata is retained. All source, actions and artifact hashes
remain in the existing receipts and resource limits.

This candidate must pass an actual pinned application run before native interaction
persistence is qualified. The receipt reports that result separately. It keeps
`playback_qualified: false`: API state and an editable archive do not establish View
mode playback, frame timing, animated SVG/video export or temporal equivalence.
T21 retains temporal scoring, calibration and independent scene reproduction.
The original four-context receipts and supplementary SVG animation capture remain
historical evidence for their original source revisions.

Primary source at the unchanged upstream pin:
[public types](https://github.com/penpot/penpot/blob/4651a5962ffe83925d775d1b80af4e702e9fab81/plugins/libs/plugin-types/index.d.ts),
[native interaction rules](https://github.com/penpot/penpot/blob/4651a5962ffe83925d775d1b80af4e702e9fab81/common/src/app/common/types/shape/interactions.cljc),
[Plugin API parser](https://github.com/penpot/penpot/blob/4651a5962ffe83925d775d1b80af4e702e9fab81/frontend/src/app/plugins/parser.cljs)
and [bundled permissions](https://github.com/penpot/penpot/blob/4651a5962ffe83925d775d1b80af4e702e9fab81/mcp/packages/plugin/public/manifest.json).

### Native-file download contract 0.2.0

Native construction, inspection and edits continue through the official MCP/Plugin API.
The pinned application's `File.export` Plugin API is **not qualified**: run
`49532940765` reached the first native file but its eighth MCP call failed with
`PluginTaskError: Error handling task: No matching clause`. The exact request matched
the live API declaration. In the same pinned source, the plugin still dispatches the
removed `:export-files` worker command; the native UI uses the current backend export
job instead. Its failure receipt and request/response remain retained.

For each initial/final snapshot, the qualification now first awaits the official
`waitForSave` and verifies the current native file ID. It then clicks **Main menu →
File → Download Penpot file (.penpot)** in the actual application. The fresh reference
files have no linked libraries; the upstream dialog automatically exports them using
`include-libraries`. No application internals or backend state are changed by the driver.
This specific GUI download is declared as part of the trusted execution contract; it
does not establish general GUI competence or qualify the broken plugin export method.

The download-start and download-read waits are each bounded at 150 seconds, within the
unchanged 20-minute total trajectory. Only the fixed loopback origin is accepted.
Downloaded native bytes must meet the existing 16 MiB bound and ZIP signature before
retention; every browser temporary download is deleted, with cancellation on failure.
Cancellation and deletion each have a five-second cleanup deadline. Deletion is still
attempted when cancellation fails or stalls; either cleanup failure rejects the export.
The driver records each UI dispatch and outcome, closes the completed export dialog,
and retains all eight native project archives for CRC/expansion and semantic checks.
There is no automatic drawing retry or synthetic replacement archive.

### Editable archive correspondence contract 0.1.0

The runtime reads each initial/final `.penpot` archive together with its recorded
`context-*-initial.json` or `context-*-final.json` API snapshot. It requires the original
file, page, board, frame and shape IDs; exactly the declared scene objects; and the original
root/board hierarchy and stacking order. Native object geometry, selection bounds, corner
points and identity transforms must match. Fills and strokes must match, and all path
commands and coordinates must match without a numeric tolerance. Duplicate ZIP names,
ambiguous paths, duplicate JSON keys, missing objects and nonfinite numbers reject readback.
Comparisons preserve JSON types, so booleans cannot stand in for numeric values; the
manifest version must be an integer. Path numbers must use the ASCII SVG grammar,
including valid separators, while legitimate signed and exponent forms remain accepted.

Comparison accounts only for the pinned representations observed in the actual archive:
native `circle` is the API's `ellipse`, path geometry is stored in `selrect`, absent optional
style fields appear as API nulls, and equal-sided stored strokes expose API
`strokeWidthType: simple`. Explicit M/L/C/Z path numbers are compared as decimal values,
so `0` and `0.0` agree without rounding different coordinates. Unexpected shape fields
are rejected by this bounded reference contract.

The complete before/after native page and object records must remain equal except for
the original bicycle frame's blue `#2575c4` strokes becoming red `#db3545`; API snapshots
must independently show that same limited edit. File timestamps, revision counters and
optional preview thumbnails are not scene objects and are not used to establish this
correspondence. The runtime records both archive and snapshot hashes for every pair and
cannot qualify the application if any semantic check fails.

For readback of already retained evidence, place the eight named `.penpot` files and their
eight matching JSON snapshots in one directory, then run:

```bash
python3 adapters/penpot/qualification/run_native.py --verify-exports retained-native-evidence
```

This read-only mode emits the comparison receipt, launches no application and changes no
evidence. It does not establish a fresh application replay. Archives remain limited to
16 MiB compressed, 64 MiB expanded and 10,000 members; each parsed JSON document is at
most 2 MiB, and the declared scene contains at most 1,024 shapes.

## Evidence and credentials

Actions retains `penpot-native-<run-id>-<attempt>` for 90 days. It includes:

- `runtime-qualification.json`: checkout commit/tree, image identities, actual container
  settings, native archive integrity and cleanup outcome.
- `native-qualification.json`: four context outcomes, source/plugin/tool/browser hashes,
  expected/unexpected failures and an artifact inventory with sizes and SHA-256 hashes.
- `mcp-*.json`: every dispatched request and actual response/error, including failures.
- `context-*-native-export*.json`: native UI export dispatches and actual outcomes.
- `context-*-initial.*` / `context-*-final.*`: native projects, SVGs, PNGs and state;
  separate group/transform/undo/reopen observations and browser screenshots.
- Bounded, redacted setup/container/cleanup logs. Any omitted log prefix is labelled.
  Action bodies and project artifacts are never silently truncated.

Random database/application secrets, the demo password, cookies and MCP key remain in a
private temporary directory outside the upload tree, removed after teardown. Text is
redacted for those exact values and protocol authentication fields before hashing/writing.
Binary output containing a generated credential is rejected. Headers, browser auth state,
HAR traces and the private redaction file are never uploaded. Native projects contain
only the generated demo identity and project-authored vector fixtures.

On failure, inspect the first retained failing action/container log, preserve the failed
run and correct the interface/configuration defect in a new revision. Never overwrite
or relabel a failed receipt. Upgrades require new image pins, identity checks and a full
fresh replay. Rollback reruns the previous pinned revision on a new disposable stack.
The repository maintainer owns this engineering qualification. Sustained production
operation and independent replay remain separate acceptance gates.

## Observed native fixture result

The successful run made 89 MCP requests and retained all twelve expected tool failures,
with no unexpected failures or browser errors. Each context passed native creation,
inspection, grouping, translation, undo, the controlled colour edit, before/after native
and image export, stale-reference recovery, duplicate refusal and tab reconnect/save/reload.

| Cycling context | Native shapes | Result |
| --- | ---: | --- |
| Beach footpath | 18 | All 15 declared checks passed |
| Velodrome | 18 | All 15 declared checks passed |
| Mountain-bike enduro championship | 27 | All 15 declared checks passed |
| Belgian cobbled classic | 124 | All 15 declared checks passed |

Artifact `16876573268` is 2,933,377 bytes, with SHA-256
`b962c290d494c1ea8b6e8f110c6d2698f818e54a031c34c4740a140422278447`.
Readback verified all 289 outer ZIP members by CRC, every declared artifact's bytes/hash,
all eight source paths and all eight native project ZIPs. The browser was Chromium
`160.0.8195.19` under the existing Playwright `1.66.0` lock. The fixed-origin health
check reached HTTP 200 at 20.036 seconds. The relay peaked at ten connections and
reserved 69,486,885 forwarded bytes, with no rejected connections, transport errors,
idle closures or exceeded limits. Its listener shut down successfully, and all
disposable containers/volumes/network were removed.

The source-bound compact record is
`benchmark/evidence/track-completion-2026-12-15/t15-406c011-native-qualified/observation.json`,
with the exact native and runtime receipts alongside it. GitHub retains the complete
artifact until 15 March 2027. Archive readback is separate from independent application
reproduction; the latter remains unqualified.

An additive semantic readback of that same retained artifact verified all 374 shape
snapshots across the eight native projects, including IDs, geometry, paths, styles,
hierarchy and the frame-only colour change. Its source-bound result is
`benchmark/evidence/track-completion-2026-12-15/t15-406c011-native-qualified/semantic-readback.json`.
The original successful runtime receipt remains unchanged: its executed source checked
archive integrity. The new semantic guard was executed against those retained native
bytes; a fresh hosted replay at the guard's source revision is a separate receiving check.

## Local checks and actual replay

The [first actual hosted attempt](https://github.com/edithatogo/pelican-bench/actions/runs/49487230723),
attempt 1 at source `5b2bfe53947f169c96c5dc82fa7726fadf5f0970`, failed before native
replay. All six pinned images were pulled and verified, but the frontend Nginx process
exited because its default external proxy configuration could not resolve
`raw.githubusercontent.com` on the internal network. The other five services ran,
and teardown removed all six containers, both temporary volumes and the network.
Artifact `16854073493` retains that failed receipt and logs (archive SHA-256
`345dc7da9f08ed33196cdb422b1b147f7427922cdf201cfd57767bab3689bded`);
the runtime receipt has `application_qualified: false` and `cleanup_succeeded: true`.
The supported frontend air-gapped mode corrects this configuration defect without
changing image pins, allowing egress or relaxing the trajectory. A fresh replay was
required after that correction; no native context passed in the first attempt.
The later successful run is retained as separate evidence.

The later hosted attempts at `cba32800` (run `49489741435`) and `b7ee1d33`
(run `49504475554`) also failed. The latest retained archive
`16862190763` has SHA-256
`148c5992213989cce0307d824f491f572b338b2ee6fa0ff7787abffa1aca2986`.
Its runtime receipt records successful image checks, startup and internal-network
verification; all six containers were running and PostgreSQL/Valkey were healthy.
The backend started its HTTP server, but the host readiness request timed out
after 300 seconds before any native trajectory ran. Cleanup succeeded.
The pinned upstream Nginx route and backend agree on `/readyz` and HTTP 200;
the retained evidence does not identify the host/proxy/network failure precisely.

Readiness now retains the last twelve bounded HTTP-status or transport-class
observations, together with attempt counts and the names of any configured proxy
environment variables. It never records proxy values or arbitrary exception text.
On timeout, three fixed diagnostics observe the published port, frontend loopback
health and backend health from the frontend container. The pinned image supplies Bash;
two literal `/dev/tcp` requests retain only a status line, capped at 1,024 bytes with a
three-second read and ten-second process timeout. They consult no proxy configuration
and cannot follow redirects. A diagnostic failure is retained and cannot bypass teardown. These probes do
not change the network, timeout, fixed host origin or HTTP-200 acceptance rule.
These diagnostic probes did not themselves qualify a native context.

The diagnostic checkpoint at `60aae98f65fa5488b57f289240a7a73da7b71213`,
[run `49528707579`](https://github.com/edithatogo/pelican-bench/actions/runs/49528707579),
retained 151 unsuccessful host probes, with connection-refused errno 111 through the
300-second limit. Compose reported no effective frontend port 8080 despite the requested
loopback binding; all six containers were running. Both internal probes exited 127
because the pinned frontend does not contain curl. The failed receipt and artifact
`16872304755` (SHA-256
`7f7d45be1684c669e48c278e54c7eb832a8000ea0b9b498a74c4e81b410f4605`)
remain unchanged. The relay and fixed Bash probes address these observed boundaries.
At that checkpoint, an actual fresh replay was still required; the correction itself
did not qualify a context.

The relay checkpoint at `e74ccb020bb610ddb0ef9d892e243caa38d2113f`, run
`49532940765`, reached HTTP 200 after 24.025 seconds and then executed eight actual MCP
requests. The first native file and SVG were created before the plugin export failure.
The relay peaked at nine connections, forwarded 12,493,957 reserved bytes, recorded no
transport errors or exceeded limits, and shut down successfully before successful
container teardown. Artifact `16876880987` has SHA-256
`53b9b061af7c80feaf3fe6ddb4698f60d7c83ee21036ce6b65223f633fdfe147`.
That checkpoint established the corrected transport boundary but did not qualify a
native context. The subsequent successful four-context run is reported separately above.

```sh
node --test tests/contract/penpot_native_contract.mjs
python -m pytest tests/contract/test_penpot_native.py tests/contract/test_penpot_reference.py tests/contract/test_penpot_loopback_relay.py
```

These are explicitly non-live checks of correlation, errors, state preservation, bounded
decoding, credential redaction, artifact/archive integrity and declared isolation. The
existing 27-case helper mock suite remains unchanged. Docker is not installed in the
authoring environment; the live evidence above comes from the hosted runner.

With Docker Compose and the locked browser installed, a clean machine can run the same
actual replay using a **new** output directory:

```sh
python3 -B adapters/penpot/qualification/run_native.py --output artifacts/penpot-native
```

## Primary upstream contracts

- [Release source and bundled MCP/plugin](https://github.com/penpot/penpot/tree/4651a5962ffe83925d775d1b80af4e702e9fab81/mcp)
- [Official Compose topology](https://github.com/penpot/penpot/blob/4651a5962ffe83925d775d1b80af4e702e9fab81/docker/images/docker-compose.yaml)
- [Upstream frontend air-gapped entrypoint mode](https://github.com/penpot/penpot/blob/4651a5962ffe83925d775d1b80af4e702e9fab81/docker/images/files/nginx-entrypoint.sh)
- [Demo bootstrap used by upstream E2E tests](https://github.com/penpot/penpot/blob/4651a5962ffe83925d775d1b80af4e702e9fab81/backend/test/e2e/helpers/auth.mjs)
- [Native file export, grouping, save and file management API](https://github.com/penpot/penpot/blob/4651a5962ffe83925d775d1b80af4e702e9fab81/plugins/libs/plugin-types/index.d.ts)
- [Upstream stateless MCP wire test/protocol pin](https://github.com/penpot/penpot/blob/4651a5962ffe83925d775d1b80af4e702e9fab81/mcp/packages/server/src/PenpotMcpServer.http.test.ts)
- [Docker internal-network host communication](https://docs.docker.com/reference/cli/docker/network/create/#internal)

A successful replay supplies E2 trusted-fixture evidence. Semantic calibration,
participants, model results, scientific acceptance, animation, independent reproduction
and production operation require their own evidence.
