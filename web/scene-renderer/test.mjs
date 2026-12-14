import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtemp, mkdir, readFile, rm, symlink, writeFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {dirname, join, resolve} from 'node:path';
import test from 'node:test';
import {fileURLToPath} from 'node:url';
import {buildReferences, exportReference, inspectGLB, renderFrozen, sha256, validateGLB} from './cli.mjs';

const root = dirname(fileURLToPath(import.meta.url));

function replaceJSON(bytes, edit) {
  const oldLength = bytes.readUInt32LE(12);
  const document = inspectGLB(bytes);
  edit(document);
  let json = Buffer.from(JSON.stringify(document));
  json = Buffer.concat([json, Buffer.alloc((4 - json.length % 4) % 4, 0x20)]);
  const body = bytes.subarray(20 + oldLength);
  const header = Buffer.from(bytes.subarray(0, 20));
  header.writeUInt32LE(20 + json.length + body.length, 8);
  header.writeUInt32LE(json.length, 12);
  return Buffer.concat([header, json, body]);
}

test('official exporter is repeatable and the colour edit preserves every geometry byte', async () => {
  const initial = await exportReference('initial');
  assert.equal(sha256(initial), sha256(await exportReference('initial')));
  const edit = await exportReference('colour-edit');
  const originalDocument = inspectGLB(initial);
  const editedDocument = inspectGLB(edit);
  const originalFrame = originalDocument.materials.find((material) => material.name === 'frame');
  const editedFrame = editedDocument.materials.find((material) => material.name === 'frame');
  assert.notDeepEqual(originalFrame.pbrMetallicRoughness.baseColorFactor, editedFrame.pbrMetallicRoughness.baseColorFactor);
  originalFrame.pbrMetallicRoughness.baseColorFactor = editedFrame.pbrMetallicRoughness.baseColorFactor;
  assert.deepEqual(originalDocument, editedDocument);
  assert.deepEqual(initial.subarray(20 + initial.readUInt32LE(12)), edit.subarray(20 + edit.readUInt32LE(12)));
});

test('Khronos reports are bound to the actual bytes and do not call a plane a semantic success', async () => {
  for (const fixture of ['initial', 'colour-edit', 'planar-negative']) {
    const bytes = await exportReference(fixture);
    const result = await validateGLB(bytes);
    assert.equal(result.scene_sha256, sha256(bytes));
    assert.equal(result.validator, 'KhronosGroup/glTF-Validator');
    assert.equal(result.report.issues.numErrors, 0);
    assert.equal(result.report.issues.numWarnings, 0);
    assert.equal(result.report.valid, undefined);
    assert.equal(result.report.timestamp, undefined);
  }
});

test('malformed headers, external resources and unsupported media fail before rendering', async () => {
  const initial = await exportReference('initial');
  assert.throws(() => inspectGLB(Buffer.from('invalid')), /header/);
  const broken = Buffer.from(initial);
  broken.writeUInt32LE(1, 4);
  assert.throws(() => inspectGLB(broken), /header/);
  assert.throws(() => inspectGLB(replaceJSON(initial, (json) => { json.buffers[0].uri = 'https://example.org/payload'; })), /URI/);
  assert.throws(() => inspectGLB(replaceJSON(initial, (json) => { json.images = [{uri: 'data:image/png;base64,AA=='}]; })), /images/);
  assert.throws(() => inspectGLB(replaceJSON(initial, (json) => { json.extensionsUsed = ['KHR_draco_mesh_compression']; })), /extension/);
  const badLength = replaceJSON(initial, (json) => { json.buffers[0].byteLength += 128; });
  assert((await validateGLB(badLength)).report.issues.numErrors > 0);
});

test('the unqualified browser worker refuses inputs without trusted-fixture acknowledgement', () => {
  const result = spawnSync(process.execPath, [resolve(root, 'cli.mjs'), 'render', '--input', 'absent.glb', '--out', 'unused'], {encoding: 'utf8'});
  assert.equal(result.status, 1);
  assert.match(result.stderr, /reviewed fixtures only/);
});

test('reference, render and validation cannot overwrite sealed bundles or symlink manifests', async () => {
  const directory = await mkdtemp(join(tmpdir(), 'pelican-scene-test-'));
  try {
    const bundle = resolve(directory, 'initial');
    await mkdir(bundle);
    const scene = await exportReference('initial');
    await writeFile(resolve(bundle, 'scene.glb'), scene);
    await writeFile(resolve(bundle, 'scene-submission.json'), '{"sealed":true}\n');
    await assert.rejects(() => buildReferences(directory), /sealed bundle/);
    await assert.rejects(() => renderFrozen(scene, bundle), /sealed bundle/);
    const result = spawnSync(process.execPath, [resolve(root, 'cli.mjs'), 'validate', '--input',
      resolve(bundle, 'scene.glb'), '--out', bundle], {encoding: 'utf8'});
    assert.equal(result.status, 1);
    assert.match(result.stderr, /sealed bundle/);
    assert.deepEqual(await readFile(resolve(bundle, 'scene.glb')), scene);
    assert.equal(await readFile(resolve(bundle, 'scene-submission.json'), 'utf8'), '{"sealed":true}\n');
    await rm(resolve(bundle, 'scene-submission.json'));
    await symlink(resolve(directory, 'absent-manifest'), resolve(bundle, 'scene-submission.json'));
    await assert.rejects(() => renderFrozen(scene, bundle), /sealed bundle/);
  } finally {
    await rm(directory, {recursive: true, force: true});
  }
});
