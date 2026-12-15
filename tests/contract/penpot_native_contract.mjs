// Non-live boundary tests. These do not qualify Penpot or supply native application evidence.
import assert from "node:assert/strict";
import { mkdtemp, readFile, rm, stat } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { Readable } from "node:stream";
import test from "node:test";
import { assertColourEdit, assertSameScene, checkpointFrom, decodeNative, decodeToolValue,
  EvidenceWriter, parseMcpReply, readNativeDownload, redact, sha256 } from "../../adapters/penpot/qualification/native.mjs";

const reply = (id = 1) => ({ jsonrpc: "2.0", id, result: { content: [] } });
const state = () => ({ schema_version: "0.1.0", condition_id: "penpot-app", attempt_id: "contract-only",
  file_id: "file", page_id: "page", board_id: "board", frame_id: "frame", shape_ids: ["frame", "eye"],
  shapes: [{ id: "frame", d: "M0 0L1 1", x: 0, y: 0, strokes: [{ strokeColor: "#2575c4", strokeWidth: 10 }] },
    { id: "eye", x: 2, y: 3, fills: [{ fillColor: "#000000" }] }], svg: "contract only" });

test("JSON and stream responses require exactly one matching JSON-RPC id", () => {
  assert.deepEqual(parseMcpReply(JSON.stringify(reply()), 1), { content: [] });
  assert.deepEqual(parseMcpReply(`event: message\ndata: ${JSON.stringify(reply())}\n\n`, 1), { content: [] });
  assert.throws(() => parseMcpReply(JSON.stringify(reply(2)), 1), /matching/);
  assert.throws(() => parseMcpReply(`data: ${JSON.stringify(reply())}\n\ndata: ${JSON.stringify(reply())}\n\n`, 1), /matching/);
  assert.throws(() => parseMcpReply(JSON.stringify({ ...reply(), error: { code: -1 } }), 1), /protocol error/);
  assert.throws(() => parseMcpReply("x".repeat(16 * 1024 * 1024 + 1), 1), /size bound/);
});

test("upstream textual tool failures cannot become successful execute_code results", () => {
  assert.equal(decodeToolValue({ content: [{ type: "text", text: '{"result":3,"log":[]}' }] }), 3);
  assert.throws(() => decodeToolValue({ content: [{ type: "text", text: "Tool execution failed: stale native shape" }] }), /stale native shape/);
  assert.throws(() => decodeToolValue({ isError: true, content: [] }), /reported an error/);
  assert.throws(() => decodeToolValue({ content: [{ type: "text", text: '{"log":[]}' }] }), /missing execute_code/);
});

test("native scene preservation rejects missing shapes, changed paths and another file", () => {
  const initial = state();
  assertSameScene(initial, structuredClone(initial));
  for (const change of [
    (copy) => { copy.file_id = "other"; },
    (copy) => { copy.shapes.pop(); },
    (copy) => { copy.shapes[0].d = "M0 0L2 2"; },
    (copy) => { copy.shapes[1].x += 1; },
  ]) {
    const changed = structuredClone(initial);
    change(changed);
    assert.throws(() => assertSameScene(initial, changed));
  }
  assert.ok(!Object.hasOwn(checkpointFrom(initial), "svg"));
});

test("a colour edit must change the blue frame alone and preserve its identity", () => {
  const initial = state();
  const edited = structuredClone(initial);
  edited.shapes[0].strokes[0].strokeColor = "#db3545";
  assertColourEdit(initial, edited);
  assert.throws(() => assertColourEdit(initial, initial), /unrelated native state/);
  edited.shapes[1].fills[0].fillColor = "#ffffff";
  assert.throws(() => assertColourEdit(initial, edited), /unrelated native state/);
});

test("native byte envelopes reject malformed base64, non-project content and oversize", () => {
  const zipPrefix = Buffer.alloc(64);
  zipPrefix.set([80, 75, 3, 4]);
  assert.deepEqual(decodeNative({ __type: "base64", data: zipPrefix.toString("base64") }), zipPrefix);
  assert.throws(() => decodeNative({ __type: "text", data: "not native" }));
  assert.throws(() => decodeNative({ __type: "base64", data: "%%%" }));
  assert.throws(() => decodeNative({ __type: "base64", data: Buffer.alloc(64).toString("base64") }), /ZIP archive/);
  assert.throws(() => decodeNative({ __type: "base64", data: Buffer.alloc(16 * 1024 * 1024 + 1).toString("base64") }), /size bound/);
});

function fakeDownload(chunks, { url = "http://127.0.0.1:9001/assets/tmpfile/project", failure = null } = {}) {
  const calls = { stream: 0, cancelled: 0, deleted: 0 };
  return { calls, url: () => url, createReadStream: async () => { calls.stream++; return Readable.from(chunks); },
    failure: async () => failure, cancel: async () => { calls.cancelled++; }, delete: async () => { calls.deleted++; } };
}

test("native UI downloads preserve real archive bytes and remove the temporary browser file", async () => {
  const bytes = Buffer.alloc(80);
  bytes.set([80, 75, 3, 4]);
  const download = fakeDownload([bytes.subarray(0, 17), bytes.subarray(17)]);
  assert.deepEqual(await readNativeDownload(download), bytes);
  assert.deepEqual(download.calls, { stream: 1, cancelled: 0, deleted: 1 });
});

test("native UI downloads reject other origins, failed downloads, invalid archives and oversize", async () => {
  const bytes = Buffer.alloc(80);
  bytes.set([80, 75, 3, 4]);
  for (const [download, message] of [
    [fakeDownload([bytes], { url: "https://outside.example/project.penpot" }), /fixed loopback origin/],
    [fakeDownload([bytes], { failure: "cancelled by browser" }), /native download failed/],
    [fakeDownload([Buffer.alloc(80)]), /ZIP archive/],
    [fakeDownload([Buffer.alloc(16 * 1024 * 1024 + 1)]), /size bound/],
  ]) {
    await assert.rejects(readNativeDownload(download), message);
    assert.equal(download.calls.cancelled, 1);
    assert.equal(download.calls.deleted, 1);
  }
});

test("native UI download deadline cancels an unfinished stream and deletes temporary bytes", async () => {
  const download = fakeDownload([]);
  const stalled = new Readable({ read() {} });
  download.createReadStream = async () => stalled;
  await assert.rejects(readNativeDownload(download, { timeoutMs: 20 }), /download deadline/);
  assert.equal(stalled.destroyed, true);
  assert.equal(download.calls.cancelled, 1);
  assert.equal(download.calls.deleted, 1);
});

test("native UI cleanup deadlines still attempt deletion when cancellation stalls", async () => {
  const download = fakeDownload([]);
  const stalled = new Readable({ read() {} });
  download.createReadStream = async () => stalled;
  download.cancel = () => { download.calls.cancelled++; return new Promise(() => {}); };
  const outcome = await Promise.race([
    readNativeDownload(download, { timeoutMs: 20, cleanupTimeoutMs: 20 })
      .then(() => "unexpected success", (error) => error),
    new Promise((resolve) => setTimeout(() => resolve("cleanup remained pending"), 1000)),
  ]);
  assert.ok(outcome instanceof Error, String(outcome));
  assert.match(String(outcome), /cancel cleanup deadline/);
  assert.equal(download.calls.cancelled, 1);
  assert.equal(download.calls.deleted, 1);
  assert.equal(stalled.destroyed, true);
});

test("native UI cleanup cannot claim success when deleting a completed download stalls", async () => {
  const bytes = Buffer.alloc(80);
  bytes.set([80, 75, 3, 4]);
  const download = fakeDownload([bytes]);
  download.delete = () => { download.calls.deleted++; return new Promise(() => {}); };
  const outcome = await Promise.race([
    readNativeDownload(download, { cleanupTimeoutMs: 20 })
      .then(() => "unexpected success", (error) => error),
    new Promise((resolve) => setTimeout(() => resolve("cleanup remained pending"), 1000)),
  ]);
  assert.ok(outcome instanceof Error, String(outcome));
  assert.match(String(outcome), /delete cleanup deadline/);
  assert.equal(download.calls.deleted, 1);
});

test("text retention redacts exact credentials, query keys and bearer headers before hashing", async () => {
  const directory = await mkdtemp(path.join(os.tmpdir(), "pelican-penpot-test-"));
  try {
    const secret = "ephemeral-" + "a".repeat(32);
    const writer = new EvidenceWriter(directory, [secret]);
    const record = await writer.put("action.json", { value: secret, message: `url?userToken=${secret}&x=y`, header: `Bearer ${secret}` });
    const bytes = await readFile(path.join(directory, record.path));
    assert.ok(!bytes.includes(Buffer.from(secret)));
    assert.match(bytes.toString(), /REDACTED/);
    assert.equal(record.sha256, sha256(bytes));
    assert.equal(record.bytes, bytes.length);
    assert.doesNotThrow(() => JSON.parse(bytes));
    assert.equal((await stat(path.join(directory, record.path))).mode & 0o777, 0o600);
    await assert.rejects(writer.put("action.json", "replacement"), /EEXIST/);
  } finally { await rm(directory, { recursive: true }); }
});

test("artifact paths, per-file and total bytes fail closed without writing rejected data", async () => {
  const directory = await mkdtemp(path.join(os.tmpdir(), "pelican-penpot-test-"));
  try {
    const writer = new EvidenceWriter(directory, [], { perFile: 16, total: 20 });
    await assert.rejects(writer.put("../escape", "payload"));
    await assert.rejects(writer.put("big.txt", "x".repeat(17)), /size bound/);
    await writer.put("first.txt", "x".repeat(12));
    await assert.rejects(writer.put("second.txt", "x".repeat(9)), /total artifact/);
    assert.equal(writer.total, 12);
    await assert.rejects(stat(path.join(directory, "big.txt")), /ENOENT/);
    await assert.rejects(stat(path.join(directory, "second.txt")), /ENOENT/);
  } finally { await rm(directory, { recursive: true }); }
});

test("binary artifacts containing a credential are rejected rather than corrupted", async () => {
  const directory = await mkdtemp(path.join(os.tmpdir(), "pelican-penpot-test-"));
  try {
    const secret = "ephemeral-" + "b".repeat(32);
    const writer = new EvidenceWriter(directory, [secret]);
    await assert.rejects(writer.put("native.penpot", Buffer.from(`prefix ${secret} suffix`), true), /credential in binary/);
    assert.equal(writer.files.length, 0);
    await assert.rejects(stat(path.join(directory, "native.penpot")), /ENOENT/);
    assert.equal(redact("password=hiddenvalue userToken=anotherhiddenvalue"), "password=[REDACTED] userToken=[REDACTED]");
  } finally { await rm(directory, { recursive: true }); }
});
