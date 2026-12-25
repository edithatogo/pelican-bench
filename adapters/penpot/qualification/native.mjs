// Trusted fixture replay through Penpot's official MCP/Plugin API, never a model policy.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { createReadStream } from "node:fs";
import { lstat, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = fileURLToPath(new URL("../../../", import.meta.url));
const HERE = fileURLToPath(new URL("./", import.meta.url));
const ORIGIN = "http://127.0.0.1:9001";
export const LIMITS = Object.freeze({ perFile: 16 * 1024 * 1024, total: 128 * 1024 * 1024, calls: 160 });
export const sha256 = (bytes) => createHash("sha256").update(bytes).digest("hex");

export function redact(text, secrets = []) {
  let clean = String(text);
  for (const secret of secrets.filter((value) => typeof value === "string" && value.length >= 8)) {
    clean = clean.split(secret).join("[REDACTED]");
  }
  return clean.replace(/((?:userToken|password|auth-token|authorization|secret)["']?\s*[:=]\s*["']?)([^\s&"',}]+)/gi, "$1[REDACTED]")
    .replace(/Bearer\s+[A-Za-z0-9_.~+/=-]+/g, "Bearer [REDACTED]");
}

export class EvidenceWriter {
  constructor(directory, secrets = [], limits = LIMITS) {
    this.directory = directory;
    this.secrets = secrets;
    this.limits = limits;
    this.total = 0;
    this.files = [];
  }
  async put(name, value, binary = false) {
    assert.match(name, /^[a-z0-9][a-z0-9_.-]{0,119}$/);
    assert.ok(!name.includes(".."), "artifact path traversal");
    const bytes = binary ? Buffer.from(value) : Buffer.from(redact(
      typeof value === "string" ? value : JSON.stringify(value, null, 2) + "\n", this.secrets));
    assert.ok(bytes.length > 0 && bytes.length <= this.limits.perFile, "artifact size bound");
    assert.ok(this.total + bytes.length <= this.limits.total, "total artifact size bound");
    if (binary) {
      for (const secret of this.secrets) {
        assert.ok(!bytes.includes(Buffer.from(secret)), "credential in binary artifact; refusing retention");
      }
    }
    await writeFile(path.join(this.directory, name), bytes, { flag: "wx", mode: 0o600 });
    this.total += bytes.length;
    const record = { path: name, bytes: bytes.length, sha256: sha256(bytes) };
    this.files.push(record);
    return record;
  }
}

export function parseMcpReply(text, id) {
  assert.ok(Buffer.byteLength(text) <= LIMITS.perFile, "MCP response size bound");
  let messages;
  if (text.trimStart().startsWith("{")) messages = [JSON.parse(text)];
  else messages = text.split(/\r?\n\r?\n/).filter((event) => /^data:/m.test(event))
    .map((event) => JSON.parse(event.split(/\r?\n/).filter((line) => line.startsWith("data:"))
      .map((line) => line.slice(5).trimStart()).join("\n")));
  const matches = messages.filter((message) => message.jsonrpc === "2.0" && message.id === id);
  assert.equal(matches.length, 1, "one matching MCP response required");
  if (matches[0].error) throw new Error(`MCP protocol error: ${JSON.stringify(matches[0].error)}`);
  assert.ok(matches[0].result && typeof matches[0].result === "object", "missing MCP result");
  return matches[0].result;
}

export function decodeToolValue(result) {
  assert.ok(!result.isError, "MCP tool reported an error");
  const content = result.content;
  assert.ok(Array.isArray(content) && content.length === 1 && content[0].type === "text", "expected one tool text result");
  assert.ok(!content[0].text.startsWith("Tool execution failed:"), content[0].text);
  const envelope = JSON.parse(content[0].text);
  assert.ok(Object.hasOwn(envelope, "result"), "missing execute_code result envelope");
  return envelope.result;
}

export function decodeNative(value) {
  assert.equal(value?.__type, "base64", "native export must be the upstream byte envelope");
  assert.equal(typeof value.data, "string");
  assert.ok(value.data.length <= 4 * Math.ceil(LIMITS.perFile / 3), "native export size bound");
  assert.equal(value.data.length % 4, 0, "canonical base64 length required");
  assert.match(value.data, /^[A-Za-z0-9+/]*={0,2}$/);
  const bytes = Buffer.from(value.data, "base64");
  assert.equal(bytes.toString("base64"), value.data, "canonical base64 required");
  return nativeArchiveBytes(bytes);
}

function nativeArchiveBytes(bytes) {
  assert.ok(bytes.length >= 64 && bytes.length <= LIMITS.perFile, "native export size bound");
  assert.deepEqual([...bytes.subarray(0, 4)], [80, 75, 3, 4], "the pinned v3 native export must be a ZIP archive");
  return bytes;
}

export async function readNativeDownload(download, { timeoutMs = 150000, cleanupTimeoutMs = 5000 } = {}) {
  assert.ok(Number.isSafeInteger(timeoutMs) && timeoutMs > 0 && timeoutMs <= 150000, "native download time bound");
  assert.ok(Number.isSafeInteger(cleanupTimeoutMs) && cleanupTimeoutMs > 0 && cleanupTimeoutMs <= 5000, "native download cleanup time bound");
  let stream;
  let timer;
  let finished = false;
  let cancel = true;
  let failure;
  const read = async () => {
    const url = new URL(download.url());
    assert.ok(url.origin === ORIGIN && ["http:", "blob:"].includes(url.protocol), "native download requires the fixed loopback origin");
    stream = await download.createReadStream();
    assert.ok(stream, "native download stream required");
    if (finished) { stream.destroy(); throw new Error("native download deadline passed"); }
    const chunks = [];
    let length = 0;
    for await (const chunk of stream) {
      length += chunk.length;
      assert.ok(length <= LIMITS.perFile, "native export size bound");
      chunks.push(Buffer.from(chunk));
    }
    assert.equal(await download.failure(), null, "native download failed");
    return nativeArchiveBytes(Buffer.concat(chunks));
  };
  const cleanup = async (operation) => {
    let deadline;
    try {
      await Promise.race([download[operation](), new Promise((_, reject) => {
        deadline = setTimeout(() => reject(new Error(`native ${operation} cleanup deadline exceeded`)), cleanupTimeoutMs);
      })]);
    } finally { clearTimeout(deadline); }
  };
  try {
    const bytes = await Promise.race([read(), new Promise((_, reject) => {
      timer = setTimeout(() => reject(new Error("native download deadline exceeded")), timeoutMs);
    })]);
    cancel = false;
    return bytes;
  } catch (error) {
    failure = error;
    throw error;
  } finally {
    finished = true;
    clearTimeout(timer);
    stream?.destroy();
    const errors = [];
    if (cancel) {
      try { await cleanup("cancel"); } catch (error) { errors.push(error); }
    }
    try { await cleanup("delete"); } catch (error) { errors.push(error); }
    if (errors.length) {
      if (failure) errors.unshift(failure);
      throw new AggregateError(errors, errors.map((error) => error.message).join("; "));
    }
  }
}

export function checkpointFrom(state) {
  return Object.fromEntries(["schema_version", "condition_id", "attempt_id", "file_id", "page_id",
    "board_id", "frame_id", "shape_ids", "experiment_id", "scenario_id", "media_stage"]
    .filter((key) => Object.hasOwn(state, key)).map((key) => [key, state[key]]));
}

export function assertSameScene(before, after) {
  assert.deepEqual(checkpointFrom(after), checkpointFrom(before), "native object identity changed");
  assert.deepEqual(after.shapes, before.shapes, "native geometry, path or styles changed");
}

export function assertColourEdit(before, after) {
  assert.deepEqual(checkpointFrom(after), checkpointFrom(before), "native object identity changed");
  assert.deepEqual(after.shapes, before.shapes.map((shape) => shape.id === before.frame_id
    ? { ...shape, strokes: shape.strokes.map((stroke) => ({ ...stroke, strokeColor: "#db3545" })) }
    : shape), "controlled edit changed unrelated native state");
  assert.ok(before.shapes.find((shape) => shape.id === before.frame_id).strokes
    .some((stroke) => stroke.strokeColor.toLowerCase() === "#2575c4"), "blue starting frame required");
}

async function boundedBody(response) {
  assert.ok(response.body, "missing response body");
  const reader = response.body.getReader();
  const chunks = [];
  let length = 0;
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      length += value.length;
      assert.ok(length <= LIMITS.perFile, "response size bound");
      chunks.push(value);
    }
  } finally { await reader.cancel(); }
  return Buffer.concat(chunks);
}

async function hashFile(filename) {
  const hash = createHash("sha256");
  for await (const chunk of createReadStream(filename)) hash.update(chunk);
  return hash.digest("hex");
}

// Runs in the browser against a detached XML document, never installs the SVG into the app.
export function safeSvg(source) {
  if (/<!\s*(?:DOCTYPE|ENTITY)\b/i.test(source)) throw new Error("SVG declarations are not permitted");
  const doc = new DOMParser().parseFromString(source, "image/svg+xml");
  if (doc.querySelector("parsererror") || doc.documentElement.localName !== "svg") throw new Error("invalid SVG export");
  const allowed = new Set(["svg", "g", "defs", "path", "rect", "circle", "ellipse", "line", "polyline",
    "polygon", "clipPath", "mask", "linearGradient", "radialGradient", "stop", "title", "desc", "style"]);
  const stack = [[doc.documentElement, 0]];
  let count = 0;
  while (stack.length) {
    const [node, depth] = stack.pop();
    if (++count > 10000 || depth > 64 || !allowed.has(node.localName)
        || node.namespaceURI !== "http://www.w3.org/2000/svg") throw new Error("unsafe SVG element/bound");
    for (const attr of node.attributes) {
      if (/^on/i.test(attr.name) || attr.value.includes("\\") || (/href$/i.test(attr.name) && !/^#[A-Za-z0-9_-]+$/.test(attr.value))
          || /(?:javascript:|https?:|@import)/i.test(attr.value.replace(/http:\/\/www\.w3\.org\/(?:2000\/svg|1999\/xlink)/g, ""))) {
        throw new Error("unsafe SVG attribute");
      }
      for (const match of attr.value.matchAll(/url\(([^)]*)\)/gi)) {
        if (!/^['"]?#[A-Za-z0-9_-]+['"]?$/.test(match[1].trim())) throw new Error("external SVG resource");
      }
    }
    if (node.localName === "style" && /(?:\\|@|url\s*\(|javascript:|https?:)/i.test(node.textContent)) throw new Error("external SVG style");
    for (const child of node.children) stack.push([child, depth + 1]);
  }
  return { safe: true, elements: count };
}

async function main() {
  assert.equal(process.argv.length, 4, "usage: native.mjs OUTPUT_DIRECTORY PRIVATE_REDACTION_FILE");
  const output = path.resolve(process.argv[2]);
  const privateFile = path.resolve(process.argv[3]);
  assert.ok((await lstat(output)).isDirectory() && !(await lstat(output)).isSymbolicLink());
  const secrets = JSON.parse(await readFile(privateFile, "utf8"));
  const writer = new EvidenceWriter(output, secrets);
  const runtime = JSON.parse(await readFile(path.join(HERE, "runtime.json"), "utf8"));
  const experiment = JSON.parse(await readFile(path.join(ROOT, "benchmark/experiments/cycling-context-v1.json"), "utf8"));
  assert.deepEqual(runtime.scenario_ids, experiment.scenarios.map((scenario) => scenario.scenario_id));
  const helper = (await readFile(path.join(HERE, "reference.mjs"), "utf8")).replace(/^export /gm, "");
  const { chromium } = await import(path.join(ROOT, "web/scene-renderer/node_modules/playwright/index.mjs"));
  const packageInfo = JSON.parse(await readFile(path.join(ROOT, "web/scene-renderer/node_modules/playwright/package.json"), "utf8"));
  assert.equal(packageInfo.version, runtime.playwright_version);
  const receipt = { schema_version: "0.1.0", condition_id: "penpot-app", evidence_level: "E2",
    evidence_kind: "actual-native-reference-fixture", application_qualified: false, model_calls: 0,
    independent_reproduction: false, production_qualified: false, scientific_acceptance: false,
    prototype_interaction: { contract_version: "0.1.0", status: "not_started",
      api_persistence_qualified: false, playback_qualified: false,
      scope: "native delayed board transition persistence; no playback, video or temporal calibration" },
    runtime, scenarios: runtime.scenario_ids.map((scenario, index) => ({ scenario_id: scenario,
      attempt_id: `native-${scenario}`, artifact_prefix: `context-${index + 1}`, status: "not_started", passed: false })),
    checks: [], mcp_calls: 0, expected_tool_failures: 0, unexpected_failures: [],
    observation_method: "official Plugin API state, official exports and actual browser screenshots",
    control_method: "official integrated MCP/Plugin API; native browser export, undo and reload",
    native_project_export: { contract_version: "0.2.0", method: "official-visible-file-download",
      format: "binfile-v3", library_policy: "include-libraries", maximum_bytes: LIMITS.perFile,
      download_start_timeout_ms: 150000, download_read_timeout_ms: 150000,
      download_cleanup_timeout_ms_per_operation: 5000,
      temporary_download_policy: "delete after consumption; cancel and delete on failure",
      plugin_File_export_qualified: false, upstream_failure_run: "49532940765" } };
  let browser;
  let page;
  let activeScenario;
  process.once("SIGTERM", () => {
    receipt.unexpected_failures.push("Native trajectory wall-clock limit or termination requested");
    process.exitCode = 1;
    if (browser) browser.close().catch(() => {});
  });
  const consoleErrors = [];
  const pendingAssets = new Set();
  const pluginAssets = new Map();
  let token;
  async function rememberSecret(value) {
    assert.equal(typeof value, "string");
    assert.ok(value.length >= 8);
    if (!secrets.includes(value)) secrets.push(value);
    await writeFile(privateFile, JSON.stringify(secrets), { mode: 0o600 });
  }
  async function mcp(method, params = {}) {
    const id = ++receipt.mcp_calls;
    assert.ok(id <= runtime.maximum_mcp_calls, "MCP call budget exhausted");
    const request = { jsonrpc: "2.0", id, method, params: { ...params, _meta: {
      "io.modelcontextprotocol/protocolVersion": runtime.mcp_protocol_version,
      "io.modelcontextprotocol/clientInfo": { name: "pelicanbench-native-qualification", version: "0.1.0" },
      "io.modelcontextprotocol/clientCapabilities": {},
    } } };
    const record = { id, method, request, started_at: new Date().toISOString() };
    // Preserve dispatch intent even if a process/runner timeout interrupts the response.
    await writer.put(`mcp-${String(id).padStart(3, "0")}-request.json`, record);
    try {
      const response = await fetch(`${ORIGIN}/mcp/stream`, { method: "POST", redirect: "error",
        signal: AbortSignal.timeout(150000), headers: { "Content-Type": "application/json",
          Accept: "application/json, text/event-stream", Authorization: `Bearer ${token}`,
          "MCP-Protocol-Version": runtime.mcp_protocol_version, "Mcp-Method": method,
          ...(params.name ? { "Mcp-Name": params.name } : {}) }, body: JSON.stringify(request) });
      record.http_status = response.status;
      record.response = (await boundedBody(response)).toString("utf8");
      assert.equal(response.status, 200, `MCP HTTP status ${response.status}`);
      return parseMcpReply(record.response, id);
    } catch (error) { record.error = String(error); throw error; }
    finally {
      record.finished_at = new Date().toISOString();
      await writer.put(`mcp-${String(id).padStart(3, "0")}.json`, record);
    }
  }
  const tool = (name, args) => mcp("tools/call", { name, arguments: args });
  const execute = async (code) => decodeToolValue(await tool("execute_code", { code }));
  const inspect = (checkpoint) => execute(`${helper}\nreturn inspectReference(penpot, ${JSON.stringify(checkpoint)});`);
  async function expectFailure(label, operation, pattern) {
    let failure;
    try { await operation(); } catch (error) { failure = String(error); }
    assert.ok(failure && pattern.test(failure), `${label} did not produce the required native failure: ${failure}`);
    receipt.expected_tool_failures += 1;
    receipt.checks.push({ label, passed: true, expected_failure: redact(failure, secrets) });
  }
  async function connect() {
    await page.getByTestId("mcp-btn").click();
    await page.getByRole("menuitem", { name: "Connect", exact: true }).click();
    // The visible connected state comes from the official plugin's WebSocket handshake.
    if (await page.getByTestId("mcp-btn").getAttribute("aria-expanded") !== "true") {
      await page.getByTestId("mcp-btn").click();
    }
    await page.getByText("MCP connected", { exact: true }).waitFor({ timeout: 30000 });
    await page.keyboard.press("Escape");
  }
  async function undo(checkpoint, expected, label) {
    await page.keyboard.press("Escape");
    await page.getByTestId("viewport").click({ position: { x: 8, y: 8 } });
    await page.keyboard.press("Control+z");
    const state = await inspect(checkpoint);
    assertSameScene(expected, state);
    await writer.put(`${label}.json`, state);
    receipt.checks.push({ label, passed: true, control: "native Control+z" });
    return state;
  }
  async function retainNativeProject(label, fileId) {
    const saved = await execute("await penpot.waitForSave(60000); return { saved: true, file_id: penpot.currentFile.id };");
    assert.equal(saved.saved, true);
    assert.equal(saved.file_id, fileId, "native download must use the saved current file");
    const action = { label, file_id: fileId, started_at: new Date().toISOString(),
      method: "official-visible-file-download", origin: ORIGIN, menu: "#file-menu-binary-file",
      format: "binfile-v3", library_policy: "include-libraries", status: "dispatched" };
    await writer.put(`${label}-native-export-request.json`, action);
    try {
      await page.getByRole("button", { name: "Main menu", exact: true }).click();
      await page.getByTestId("file").hover();
      const [download] = await Promise.all([
        page.waitForEvent("download", { timeout: 150000 }),
        page.locator("#file-menu-binary-file").click(),
      ]);
      const bytes = await readNativeDownload(download);
      await page.getByRole("button", { name: "Done", exact: true }).click();
      await writer.put(`${label}.penpot`, bytes, true);
      action.status = "passed";
      action.bytes = bytes.length;
      action.sha256 = sha256(bytes);
      receipt.checks.push({ label: `${label}-native-project`, passed: true, control: action.method });
    } catch (error) { action.status = "failed"; action.error = String(error); throw error; }
    finally {
      action.finished_at = new Date().toISOString();
      await writer.put(`${label}-native-export.json`, action);
    }
  }
  async function retainState(label, state) {
    assert.match(state.application_version, /^2\.20\.0(?:[+.-]|$)/);
    assert.equal(state.application_qualified, false, "do not rewrite the reference helper's evidence claim");
    assert.ok(state.shapes.length >= 11 && state.shapes.length <= 1024);
    await page.evaluate(safeSvg, state.svg);
    await writer.put(`${label}.json`, state);
    await writer.put(`${label}.svg`, state.svg);
    await retainNativeProject(label, state.file_id);
    const result = await tool("export_shape", { shapeId: state.board_id, format: "png", mode: "shape" });
    assert.ok(!result.isError && result.content?.length === 1 && result.content[0].type === "image"
      && result.content[0].mimeType === "image/png", "native PNG export required");
    const png = Buffer.from(result.content[0].data, "base64");
    assert.deepEqual([...png.subarray(0, 8)], [137, 80, 78, 71, 13, 10, 26, 10]);
    assert.ok(png.length >= 24 && png.readUInt32BE(16) > 0 && png.readUInt32BE(16) <= 2048
      && png.readUInt32BE(20) > 0 && png.readUInt32BE(20) <= 2048, "native PNG dimensions bound");
    await writer.put(`${label}.png`, png, true);
    await writer.put(`${label}-browser.png`, await page.getByTestId("viewport").screenshot(), true);
  }
  try {
    browser = await chromium.launch({ headless: true });
    receipt.browser = { version: browser.version(), playwright: packageInfo.version,
      executable_sha256: await hashFile(chromium.executablePath()) };
    const context = await browser.newContext({ viewport: { width: 1440, height: 1080 },
      locale: "en-US", timezoneId: "UTC", serviceWorkers: "block", acceptDownloads: true });
    await context.route("**/*", (route) => {
      const url = new URL(route.request().url());
      return url.origin === ORIGIN && !/^\/(?:github|internal\/gfonts)\//.test(url.pathname)
        ? route.continue() : route.abort("blockedbyclient");
    });
    await context.routeWebSocket("**", (socket) => {
      if (new URL(socket.url()).origin === "ws://127.0.0.1:9001") socket.connectToServer();
      else socket.close();
    });
    context.on("page", (newPage) => {
      newPage.on("pageerror", (error) => consoleErrors.push(redact(String(error), secrets)));
      newPage.on("response", (response) => {
        const url = new URL(response.url());
        if (url.origin !== ORIGIN || !url.pathname.startsWith("/plugins/mcp/") || response.status() !== 200) return;
        const promise = (async () => {
          const bytes = await response.body();
          assert.ok(bytes.length <= LIMITS.perFile, "plugin asset bound");
          pluginAssets.set(url.pathname, { path: url.pathname, bytes: bytes.length, sha256: sha256(bytes) });
        })();
        pendingAssets.add(promise);
        promise.finally(() => pendingAssets.delete(promise)).catch((error) => consoleErrors.push(String(error)));
      });
    });
    // Official upstream E2E bootstrap. All identities and credentials die with this stack.
    const rpc = async (method, data) => {
      const response = await context.request.post(`${ORIGIN}/api/main/methods/${method}`, {
        headers: { Accept: "application/json" }, data, timeout: 30000, maxRedirects: 0 });
      assert.equal(response.status(), 200, `disposable bootstrap ${method} status`);
      return response.json();
    };
    const demo = await rpc("create-demo-profile", { skipOnboarding: true, expiresIn: "1h", renderer: "svg" });
    await rememberSecret(demo.password);
    const profile = await rpc("login-with-password", { email: demo.email, password: demo.password });
    for (const cookie of await context.cookies()) await rememberSecret(cookie.value);
    await rpc("update-profile-props", { props: { mcpEnabled: true } });
    const key = await rpc("create-access-token", { name: "Disposable native qualification", type: "mcp", expiration: "1h" });
    token = key.token;
    await rememberSecret(token);
    receipt.bootstrap = { method: "official create-demo-profile", real_account: false, email_sent: false,
      requested_profile_lifetime: "1h", credential_retention: false, renderer: "svg" };
    const definitions = await mcp("tools/list");
    assert.deepEqual(definitions.tools.map((item) => item.name).sort(),
      ["execute_code", "export_shape", "high_level_overview", "penpot_api_info"]);
    assert.ok(!Object.hasOwn(definitions.tools.find((item) => item.name === "export_shape").inputSchema.properties, "filePath"));
    await writer.put("tool-definitions.json", definitions);
    await tool("high_level_overview", {});
    for (const [type, member] of [["Penpot", "group"], ["File", "export"], ["PenpotMgmt", "openFile"]]) {
      const info = await tool("penpot_api_info", { type, member });
      assert.ok(!info.isError && !JSON.stringify(info).includes("Tool execution failed:"), `missing official ${type}.${member} documentation`);
    }
    page = await context.newPage();
    await page.goto(`${ORIGIN}/?screen=dashboard-recent&team-id=${profile.defaultTeamId}`, { waitUntil: "domcontentloaded" });
    await connect();
    for (const [index, scenario] of runtime.scenario_ids.entries()) {
      const prefix = `context-${index + 1}`;
      const attempt = `native-${scenario}`;
      activeScenario = receipt.scenarios[index];
      activeScenario.status = "in_progress";
      const created = await execute(`const projects = await penpotMgmt.listProjects({teamId:${JSON.stringify(profile.defaultTeamId)}});
const project = projects.find(item => item.id === ${JSON.stringify(profile.defaultProjectId)});
if (!project) throw new Error('Disposable project is missing');
const file = await project.createFile({name:${JSON.stringify(attempt)}}); await file.open();
return {file_id:penpot.currentFile.id, page_id:penpot.currentPage.id, workspace:penpotMgmt.workspace.status};`);
      assert.equal(created.workspace, "ready");
      activeScenario.file_id = created.file_id;
      await page.getByTestId("viewport").waitFor({ timeout: 30000 });
      const initial = await execute(`${helper}\nreturn await createReference(penpot, ${JSON.stringify(attempt)}, ${JSON.stringify(scenario)});`);
      const checkpoint = checkpointFrom(initial);
      const cp = JSON.stringify(checkpoint);
      const fileUrl = page.url();
      assert.equal(new URL(fileUrl).origin, ORIGIN);
      assert.equal(new URL(fileUrl).searchParams.get("file-id"), checkpoint.file_id);
      await retainState(`${prefix}-initial`, initial);
      const group = await execute(`${helper}\nconst cp=${cp}; const shapes=inspectReference(penpot,cp).shapes;
const wheels=shapes.filter(shape=>['rear-wheel','front-wheel'].includes(shape.name)).map(shape=>penpot.currentPage.getShapeById(shape.id));
if(wheels.length!==2) throw new Error('Two native wheels required');
const tx=penpot.history.undoBlockBegin(); let group;
try { group=penpot.group(wheels); if(!group) throw new Error('Native grouping failed'); group.name='qualification-wheels'; }
finally {penpot.history.undoBlockFinish(tx);}
await penpot.waitForSave(60000); return {id:group.id, type:group.type, children:group.children.map(shape=>shape.id), state:inspectReference(penpot,cp)};`);
      assert.equal(group.type, "group");
      assert.equal(group.children.length, 2);
      assertSameScene(initial, group.state);
      await writer.put(`${prefix}-group.json`, group);
      const moved = await execute(`${helper}\nconst tx=penpot.history.undoBlockBegin();
try {const group=penpot.currentPage.getShapeById(${JSON.stringify(group.id)}); group.x+=12; group.y-=4;}
finally {penpot.history.undoBlockFinish(tx);} await penpot.waitForSave(60000); return inspectReference(penpot,${cp});`);
      const expectedMove = { ...initial, shapes: initial.shapes.map((shape) => group.children.includes(shape.id)
        ? { ...shape, x: shape.x + 12, y: shape.y - 4 } : shape) };
      assertSameScene(expectedMove, moved);
      await writer.put(`${prefix}-transformed.json`, moved);
      await undo(checkpoint, initial, `${prefix}-undo-transform`);
      assert.equal(await execute(`return penpot.currentPage.getShapeById(${JSON.stringify(group.id)})?.type;`), "group");
      await undo(checkpoint, initial, `${prefix}-undo-group`);
      assert.equal(await execute(`return penpot.currentPage.getShapeById(${JSON.stringify(group.id)}) === null;`), true);
      const edited = await execute(`${helper}\nreturn await editReference(penpot,${cp});`);
      assertColourEdit(initial, edited);
      await retainState(`${prefix}-final`, edited);
      await undo(checkpoint, initial, `${prefix}-undo-colour`);
      // Restore with native redo; the final edited file must survive a new tab and plugin session.
      await page.keyboard.press("Control+Shift+z");
      assertSameScene(edited, await inspect(checkpoint));
      const victim = edited.shapes.find((shape) => shape.name === "eye").id;
      await execute(`const tx=penpot.history.undoBlockBegin(); try {penpot.currentPage.getShapeById(${JSON.stringify(victim)}).remove();}
finally {penpot.history.undoBlockFinish(tx);} await penpot.waitForSave(60000); return {removed_id:${JSON.stringify(victim)}};`);
      await expectFailure(`${prefix}-stale-reference`, () => inspect(checkpoint), /Checkpoint shape is missing/);
      await undo(checkpoint, edited, `${prefix}-undo-deletion`);
      await expectFailure(`${prefix}-duplicate-attempt`, () => execute(`${helper}\nreturn await createReference(penpot,${JSON.stringify(attempt)},${JSON.stringify(scenario)});`), /Attempt already exists/);
      await page.close();
      await expectFailure(`${prefix}-closed-tab`, () => inspect(checkpoint), /(?:no.*(?:connect|session)|not connected|disconnected|connection.*closed)/i);
      page = await context.newPage();
      await page.goto(fileUrl, { waitUntil: "domcontentloaded" });
      await page.getByTestId("viewport").waitFor({ timeout: 30000 });
      await connect();
      const reopened = await inspect(checkpoint);
      assertSameScene(edited, reopened);
      await writer.put(`${prefix}-reopened.json`, reopened);
      await writer.put(`${prefix}-reopened-browser.png`, await page.getByTestId("viewport").screenshot(), true);
      Object.assign(activeScenario, { native_shape_count: initial.shapes.length, passed: true, status: "passed",
        checks: ["native-create", "native-inspect", "group", "transform", "undo-transform", "undo-group",
          "colour-edit-preservation", "native-export-before-after", "png-svg-export", "undo-redo-colour",
          "stale-reference-failure", "undo-deletion", "duplicate-refusal", "closed-tab-failure", "reconnect-save-reload"] });
      activeScenario = undefined;
    }
    await Promise.all([...pendingAssets]);
    assert.ok([...pluginAssets.keys()].some((name) => name.endsWith("/plugin.js")), "actual bundled plugin script identity required");
    assert.equal(receipt.scenarios.filter((scenario) => scenario.passed).length, 4);
    assert.equal(receipt.expected_tool_failures, 12);
    // Keep this two-board fixture outside the four contexts and primary experiment cells.
    receipt.prototype_interaction.status = "in_progress";
    const created = await execute(`const projects = await penpotMgmt.listProjects({teamId:${JSON.stringify(profile.defaultTeamId)}});
const project = projects.find(item => item.id === ${JSON.stringify(profile.defaultProjectId)});
if (!project) throw new Error('Disposable project is missing');
const file = await project.createFile({name:'native-prototype-transition'}); await file.open();
return {file_id:penpot.currentFile.id,page_id:penpot.currentPage.id,workspace:penpotMgmt.workspace.status};`);
    assert.equal(created.workspace, "ready");
    await page.getByTestId("viewport").waitFor({ timeout: 30000 });
    const prototype = await execute(`${helper}\nreturn await createPrototypeReference(penpot);`);
    assert.equal(prototype.file_id, created.file_id);
    assert.equal(prototype.page_id, created.page_id);
    assert.match(prototype.application_version, /^2\.20\.0(?:[+.-]|$)/);
    const prototypeUrl = page.url();
    assert.equal(new URL(prototypeUrl).origin, ORIGIN);
    assert.equal(new URL(prototypeUrl).searchParams.get("file-id"), prototype.file_id);
    await writer.put("prototype-initial.json", prototype);
    await retainNativeProject("prototype", prototype.file_id);
    await expectFailure("prototype-wrong-page", () => execute(`${helper}\nreturn inspectPrototypeReference(penpot,
${JSON.stringify({ ...prototype, page_id: "00000000-0000-0000-0000-000000000000" })});`), /original Penpot file and page/);
    await page.close();
    page = await context.newPage();
    await page.goto(prototypeUrl, { waitUntil: "domcontentloaded" });
    await page.getByTestId("viewport").waitFor({ timeout: 30000 });
    await connect();
    const reopened = await execute(`${helper}\nreturn inspectPrototypeReference(penpot,${JSON.stringify(prototype)});`);
    assert.deepEqual(reopened, prototype, "native prototype changed across save/reload");
    await writer.put("prototype-reopened.json", reopened);
    await writer.put("prototype-reopened-browser.png", await page.getByTestId("viewport").screenshot(), true);
    Object.assign(receipt.prototype_interaction, { status: "passed", api_persistence_qualified: true,
      file_id: prototype.file_id, page_id: prototype.page_id, board_ids: prototype.board_ids,
      expected_tool_failures: 1, checks: ["native-create-interaction", "declared-delay-and-animation",
        "wrong-page-refusal", "native-editable-export", "reconnect-save-reload"] });
    assert.equal(receipt.expected_tool_failures, 13);
    assert.equal(receipt.unexpected_failures.length, 0);
    receipt.application_qualified = true;
  } catch (error) {
    if (activeScenario) activeScenario.status = "failed";
    if (receipt.prototype_interaction.status === "in_progress") receipt.prototype_interaction.status = "failed";
    receipt.unexpected_failures.push(redact(String(error?.stack ?? error), secrets));
    if (page && !page.isClosed()) {
      await writer.put("failure-browser.png", await page.screenshot(), true).catch(() => {});
    }
    process.exitCode = 1;
  } finally {
    if (browser) await browser.close();
    await Promise.allSettled([...pendingAssets]);
    receipt.plugin_assets = [...pluginAssets.values()].sort((a, b) => a.path.localeCompare(b.path));
    receipt.browser_errors = consoleErrors;
    receipt.source_hashes = {};
    for (const name of ["adapters/penpot/qualification/native.mjs", "adapters/penpot/qualification/reference.mjs",
      "adapters/penpot/qualification/runtime.json", "adapters/penpot/qualification/compose.json",
      "benchmark/experiments/cycling-context-v1.json", runtime.playwright_lock]) {
      receipt.source_hashes[name] = await hashFile(path.join(ROOT, name));
    }
    receipt.artifacts = writer.files;
    receipt.artifact_bytes = writer.total;
    await writer.put("native-qualification.json", receipt);
    console.log(`PENPOT_NATIVE_${receipt.application_qualified ? "PASS" : "FAIL"} contexts=${receipt.scenarios.filter((scenario) => scenario.passed).length}/4 calls=${receipt.mcp_calls} expected_failures=${receipt.expected_tool_failures}`);
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch((error) => { console.error(`Penpot qualification setup failed: ${error.name}`); process.exitCode = 1; });
}
