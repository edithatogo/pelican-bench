import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {createReadStream} from 'node:fs';
import {lstat, mkdir, readFile, writeFile} from 'node:fs/promises';
import {createServer} from 'node:http';
import {createRequire} from 'node:module';
import {dirname, extname, relative, resolve, sep} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {parseArgs} from 'node:util';
import validator from 'gltf-validator';
import {chromium} from 'playwright';
import {GLTFExporter} from 'three/addons/exporters/GLTFExporter.js';
import {createPlanarNegative, createReferenceScene} from './fixtures.mjs';

const root = dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const threeRoot = resolve(dirname(require.resolve('three')), '..');
const threeVersion = require(resolve(threeRoot, 'package.json')).version;
const MAX_BYTES = 16 * 1024 * 1024;
const fixtureIds = ['initial', 'colour-edit', 'planar-negative'];

export const sha256 = (data) => `sha256:${createHash('sha256').update(data).digest('hex')}`;
const writeJSON = (path, value) => writeFile(path, `${JSON.stringify(value, null, 2)}\n`);

async function requireUnsealed(directory) {
  for (const path of [directory, resolve(directory, 'scene-submission.json')]) {
    let info;
    try { info = await lstat(path); } catch (error) {
      if (error.code === 'ENOENT') continue;
      throw error;
    }
    if (path !== directory) throw new Error(`Refusing to overwrite a sealed bundle: ${directory}`);
    if (info.isSymbolicLink() || !info.isDirectory()) throw new Error('Output must be a real directory, not a symlink.');
  }
}

export function inspectGLB(bytes) {
  if (bytes.length < 20 || bytes.length > MAX_BYTES) throw new Error('GLB byte budget exceeded or header missing.');
  if (bytes.readUInt32LE(0) !== 0x46546c67 || bytes.readUInt32LE(4) !== 2
      || bytes.readUInt32LE(8) !== bytes.length) throw new Error('Invalid GLB 2.0 header.');
  const length = bytes.readUInt32LE(12);
  if (bytes.readUInt32LE(16) !== 0x4e4f534a || length % 4 !== 0 || 20 + length > bytes.length) {
    throw new Error('Invalid GLB JSON chunk.');
  }
  const document = JSON.parse(bytes.subarray(20, 20 + length).toString('utf8'));
  if (document.asset?.version !== '2.0') throw new Error('Expected glTF 2.0.');
  if ((document.buffers ?? []).some((buffer) => buffer.uri !== undefined)) {
    throw new Error('External or data URI buffers are outside the embedded fixture profile.');
  }
  for (const property of ['images', 'textures', 'animations', 'skins']) {
    if ((document[property] ?? []).length) throw new Error(`${property} are outside the static untextured fixture profile.`);
  }
  const extensions = new Set(['KHR_materials_ior', 'KHR_materials_specular', 'KHR_materials_unlit']);
  if ((document.extensionsUsed ?? []).some((name) => !extensions.has(name))) {
    throw new Error('Unsupported extension in the fixture profile.');
  }
  if ((document.nodes ?? []).length > 2000 || (document.meshes ?? []).length > 2000
      || (document.accessors ?? []).some((accessor) => accessor.count > 1_000_000)) {
    throw new Error('Scene complexity exceeds the fixture profile.');
  }
  return document;
}

export async function validateGLB(bytes) {
  inspectGLB(bytes);
  const report = await validator.validateBytes(new Uint8Array(bytes), {
    uri: 'scene.glb', format: 'glb', writeTimestamp: false, maxIssues: 100,
    externalResourceFunction: async () => { throw new Error('External resources are disabled.'); },
  });
  return {schema_version: '0.1.0', validator: 'KhronosGroup/glTF-Validator',
    validator_version: validator.version(), scene_sha256: sha256(bytes), report};
}

export async function exportReference(id) {
  if (!fixtureIds.includes(id)) throw new Error(`Unknown reference fixture: ${id}`);
  // GLTFExporter uses FileReader even for embedded, texture-free binary export.
  // Node supplies Blob.arrayBuffer; this tiny bridge keeps the official exporter.
  globalThis.FileReader ??= class {
    readAsArrayBuffer(blob) {
      blob.arrayBuffer().then((result) => { this.result = result; this.onloadend?.(); });
    }
  };
  const scene = id === 'planar-negative' ? createPlanarNegative()
    : createReferenceScene(id === 'colour-edit' ? 0x166534 : 0xdc2626);
  return Buffer.from(await new GLTFExporter().parseAsync(scene, {binary: true, trs: true}));
}

export async function buildReferences(out) {
  await requireUnsealed(out);
  for (const id of fixtureIds) await requireUnsealed(resolve(out, id));
  const source = await readFile(resolve(root, 'fixtures.mjs'), 'utf8');
  for (const id of fixtureIds) {
    const directory = resolve(out, id);
    await mkdir(directory, {recursive: true});
    const bytes = await exportReference(id);
    const report = await validateGLB(bytes);
    assert.equal(report.report.issues.numErrors, 0, `${id}: validator errors`);
    await writeFile(resolve(directory, 'scene.glb'), bytes);
    const expression = id === 'planar-negative' ? 'createPlanarNegative()'
      : `createReferenceScene(${id === 'colour-edit' ? '0x166534' : '0xdc2626'})`;
    await writeFile(resolve(directory, 'scene.mjs'), `${source}\nexport const scene = ${expression};\n`);
    await writeJSON(resolve(directory, 'validator-report.json'), report);
    await writeJSON(resolve(directory, 'fixture-metadata.json'), {
      schema_version: '0.1.0', fixture_id: id, evidence_kind: 'reference-fixture',
      empirical_claim_permitted: false, scene_sha256: sha256(bytes),
      runtime: {application: 'Three.js', application_version: threeVersion,
        control_method: 'trusted-reference-code', capture_method: 'GLTFExporter', node: process.version,
        ...await sourceBindings()},
    });
  }
}

async function hashFile(path) {
  const hash = createHash('sha256');
  for await (const chunk of createReadStream(path)) hash.update(chunk);
  return `sha256:${hash.digest('hex')}`;
}

async function sourceBindings() {
  const files = {renderer_cli_sha256: 'cli.mjs', renderer_viewer_sha256: 'viewer.mjs',
    renderer_html_sha256: 'index.html', reference_fixture_sha256: 'fixtures.mjs',
    package_lock_sha256: 'package-lock.json'};
  return Object.fromEntries(await Promise.all(Object.entries(files)
    .map(async ([key, name]) => [key, await hashFile(resolve(root, name))])));
}

async function serve(bytes) {
  const localFiles = new Map(['index.html', 'viewer.mjs'].map((name) => [`/${name}`, resolve(root, name)]));
  const server = createServer(async (request, response) => {
    try {
      const pathname = new URL(request.url, 'http://localhost').pathname;
      let data;
      let type;
      if (request.method !== 'GET') throw new Error('Read-only server.');
      if (pathname === '/scene.glb') { data = bytes; type = 'model/gltf-binary'; }
      else {
        const path = pathname.startsWith('/three/')
          ? resolve(threeRoot, pathname.slice('/three/'.length)) : localFiles.get(pathname);
        if (!path || (pathname.startsWith('/three/')
          && (relative(threeRoot, path).startsWith(`..${sep}`) || relative(threeRoot, path) === '..'))) {
          throw new Error('Unknown path.');
        }
        if (!['.js', '.mjs', '.html'].includes(extname(path))) throw new Error('Unsupported resource.');
        data = await readFile(path);
        type = extname(path) === '.html' ? 'text/html' : 'text/javascript';
      }
      response.writeHead(200, {'Content-Type': type, 'Cache-Control': 'no-store',
        'Content-Security-Policy': "default-src 'none'; script-src 'self' 'unsafe-inline'; connect-src 'self'; style-src 'unsafe-inline'; img-src 'self' blob: data:; object-src 'none'; base-uri 'none'"});
      response.end(data);
    } catch {
      response.writeHead(404);
      response.end();
    }
  });
  await new Promise((ready, reject) => { server.once('error', reject); server.listen(0, '127.0.0.1', ready); });
  return {server, origin: `http://127.0.0.1:${server.address().port}`};
}

export async function renderFrozen(bytes, out) {
  await requireUnsealed(out);
  // This worker has no OS isolation. It is deliberately limited to reviewed
  // fixtures; admitting model-generated code/assets needs a separate worker.
  const validation = await validateGLB(bytes);
  await mkdir(out, {recursive: true});
  await writeJSON(resolve(out, 'validator-report.json'), validation);
  if (validation.report.issues.numErrors) throw new Error('Khronos validation failed; no render attempted.');
  const {server, origin} = await serve(bytes);
  let browser;
  let deadline;
  try {
    const executable = process.env.PELICAN_CHROMIUM_EXECUTABLE || chromium.executablePath();
    browser = await chromium.launch({headless: true, executablePath: executable, chromiumSandbox: false,
      args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']});
    const context = await browser.newContext({viewport: {width: 512, height: 512}, deviceScaleFactor: 1,
      locale: 'en-US', timezoneId: 'UTC', serviceWorkers: 'block'});
    await context.route('**/*', (route) => route.request().url().startsWith(`${origin}/`) ? route.continue() : route.abort());
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror', (error) => errors.push(error.message));
    const capture = async () => {
      await page.goto(`${origin}/index.html`, {waitUntil: 'networkidle', timeout: 30_000});
      await page.waitForFunction(() => window.ready, null, {timeout: 30_000});
      const geometry = await page.evaluate(() => window.loadFrozenScene());
      const profile = await page.evaluate(() => window.renderProfile);
      const views = [];
      for (const azimuth of profile.azimuth_degrees) {
        const camera = await page.evaluate((angle) => window.captureView(angle), azimuth);
        const filename = `view-${String(azimuth).padStart(3, '0')}.png`;
        const image = await page.locator('canvas').screenshot({animations: 'disabled', timeout: 30_000});
        await writeFile(resolve(out, filename), image);
        views.push({path: filename, sha256: sha256(image), bytes: image.length, ...camera});
      }
      if (errors.length) throw new Error(errors.join('; '));
      return {schema_version: '0.1.0', profile, evidence_kind: 'reference-fixture',
        empirical_claim_permitted: false, application_control_qualified: false,
        scene_sha256: sha256(bytes), scene_loads: 1, submitted_source_executions: 0,
        runtime: {application: 'Three.js common GLB viewer', application_version: threeVersion,
          control_method: 'trusted-fixture-capture', capture_method: 'frozen-glb-four-views',
          node: process.version, playwright: require('playwright/package.json').version,
          chromium: browser.version(), chromium_executable_sha256: await hashFile(executable),
          chromium_source: process.env.PELICAN_CHROMIUM_SOURCE || 'Playwright managed Chromium',
          chromium_executable: executable, sandbox: 'disabled; trusted fixtures only',
          ...await sourceBindings(),
          webgl_renderer: geometry.webgl_renderer, webgl_version: geometry.webgl_version}, geometry, views};
    };
    const metadata = await Promise.race([capture(), new Promise((_, reject) => {
      deadline = setTimeout(() => reject(new Error('Fixture render exceeded 60 seconds.')), 60_000);
    })]);
    await writeJSON(resolve(out, 'render-metadata.json'), metadata);
    return metadata;
  } finally {
    clearTimeout(deadline);
    await browser?.close();
    await new Promise((done) => server.close(done));
  }
}

async function smoke(out) {
  await buildReferences(out);
  const results = {};
  for (const id of fixtureIds) {
    const directory = resolve(out, id);
    results[id] = await renderFrozen(await readFile(resolve(directory, 'scene.glb')), directory);
    assert(results[id].views.every((view) => view.non_background_pixels > 1000));
  }
  assert.equal(results.initial.geometry.geometry_diagnostics.approximately_planar, false);
  assert.equal(results['planar-negative'].geometry.geometry_diagnostics.approximately_planar, true);
  const first = await readFile(resolve(out, 'initial/scene.glb'));
  assert.equal(sha256(first), sha256(await exportReference('initial')));
  const repeat = await renderFrozen(first, resolve(out, 'repeat'));
  assert.deepEqual(repeat.views.map((view) => view.sha256), results.initial.views.map((view) => view.sha256));
  assert.notDeepEqual(results['colour-edit'].views.map((view) => view.sha256), repeat.views.map((view) => view.sha256));
  await writeJSON(resolve(out, 'smoke-receipt.json'), {
    schema_version: '0.1.0', status: 'pass', evidence_kind: 'reference-fixture',
    empirical_claim_permitted: false, application_control_qualified: false,
    deterministic_export_same_runtime: true, repeated_render_same_runtime: true,
    colour_edit_changes_pixels: true, planar_negative_flagged: true,
    scene_sha256: results.initial.scene_sha256, runtime: repeat.runtime,
  });
}

async function main() {
  const {values, positionals} = parseArgs({allowPositionals: true, options: {
    out: {type: 'string'}, input: {type: 'string'}, 'trusted-fixture': {type: 'boolean', default: false},
  }});
  const [command] = positionals;
  if (positionals.length !== 1 || !['reference', 'render', 'validate', 'smoke'].includes(command) || !values.out) {
    throw new Error('Usage: cli.mjs reference|smoke --out DIR; render --trusted-fixture --input GLB --out DIR; validate --input GLB --out DIR');
  }
  const out = resolve(values.out);
  if (command === 'reference') await buildReferences(out);
  else if (command === 'smoke') await smoke(out);
  else {
    if (!values.input) throw new Error('--input is required.');
    if (command === 'render' && !values['trusted-fixture']) {
      throw new Error('This unqualified worker accepts reviewed fixtures only; --trusted-fixture is required.');
    }
    const bytes = await readFile(resolve(values.input));
    if (command === 'render') await renderFrozen(bytes, out);
    else {
      await requireUnsealed(out);
      await mkdir(out, {recursive: true});
      const report = await validateGLB(bytes);
      await writeJSON(resolve(out, 'validator-report.json'), report);
      if (report.report.issues.numErrors) throw new Error('Khronos validation failed.');
    }
  }
  console.log(JSON.stringify({command, status: 'pass', output: out, evidence_kind: 'reference-fixture'}));
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  main().catch((error) => { console.error(error.message); process.exitCode = 1; });
}
