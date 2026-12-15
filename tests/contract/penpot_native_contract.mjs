// Non-live boundary tests. These do not qualify Penpot or supply native application evidence.
import assert from "node:assert/strict";
import { mkdtemp, readFile, rm, stat } from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import test from "node:test";
import { assertColourEdit, assertSameScene, checkpointFrom, decodeNative, decodeToolValue,
  EvidenceWriter, parseMcpReply, redact, sha256 } from "../../adapters/penpot/qualification/native.mjs";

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
