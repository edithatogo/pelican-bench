import assert from 'node:assert/strict';
import {execFile} from 'node:child_process';
import {constants, createReadStream} from 'node:fs';
import {access, lstat, mkdir, readFile, writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {createServer} from 'node:http';
import {createRequire} from 'node:module';
import {delimiter, dirname, extname, isAbsolute, relative, resolve, sep} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {parseArgs, promisify} from 'node:util';
import validator from 'gltf-validator';
import {chromium} from 'playwright';
import {Quaternion, Vector3} from 'three';
import {GLTFExporter} from 'three/addons/exporters/GLTFExporter.js';
import {inspectGLB, sha256, validateGLB} from './cli.mjs';
import {createCyclingScene, DURATION, FPS, SCENARIOS} from './cycling-fixtures.mjs';

const root = dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const threeRoot = resolve(dirname(require.resolve('three')), '..');
const threeVersion = require(resolve(threeRoot, 'package.json')).version;
const run = promisify(execFile);
const writeJSON = (path, value) => writeFile(path, `${JSON.stringify(value, null, 2)}\n`);

export async function requireUnsealed(directory) {
  for (const name of ['', 'scene-submission.json', 'cycling-submission.json']) {
    const path = name ? resolve(directory, name) : directory;
    let info;
    try { info = await lstat(path); } catch (error) { if (error.code === 'ENOENT') continue; throw error; }
    if (name) throw new Error(`Refusing to overwrite a sealed bundle: ${directory}`);
    if (info.isSymbolicLink() || !info.isDirectory()) throw new Error('Output must be a real directory, not a symlink.');
  }
}

export function inspectAnimatedGLB(bytes) {
  // This explicit video profile never changes the heritage static intake.
  if (bytes.length < 20 || bytes.length > 16 * 1024 * 1024
      || bytes.readUInt32LE(0) !== 0x46546c67 || bytes.readUInt32LE(4) !== 2
      || bytes.readUInt32LE(8) !== bytes.length) throw new Error('Invalid or oversized animated GLB 2.0.');
  const length = bytes.readUInt32LE(12);
  if (bytes.readUInt32LE(16) !== 0x4e4f534a || length % 4 || 20 + length > bytes.length) throw new Error('Invalid GLB JSON chunk.');
  const document = JSON.parse(bytes.subarray(20, 20 + length).toString('utf8'));
  if (document.asset?.version !== '2.0' || (document.buffers ?? []).some((buffer) => buffer.uri !== undefined)) {
    throw new Error('Only embedded glTF 2.0 buffers are permitted.');
  }
  for (const property of ['images', 'textures', 'skins']) {
    if ((document[property] ?? []).length) throw new Error(`${property} are outside the cycling reference profile.`);
  }
  const allowed = new Set(['KHR_materials_ior', 'KHR_materials_specular', 'KHR_materials_unlit']);
  if ((document.extensionsUsed ?? []).some((extension) => !allowed.has(extension))) throw new Error('Unsupported extension.');
  if ((document.nodes ?? []).length > 2000 || (document.meshes ?? []).length > 2000
      || (document.accessors ?? []).some((accessor) => accessor.count > 1_000_000)) throw new Error('Scene complexity budget exceeded.');
  if (document.animations?.length !== 1 || document.animations[0].channels?.length > 256
      || document.animations[0].samplers?.length > 256
      || !document.animations[0].channels?.length) throw new Error('One bounded animation clip is required.');
  if (document.animations[0].channels.some((channel) => !['translation', 'rotation', 'scale'].includes(channel.target?.path))) {
    throw new Error('Only transform animation is supported by the reference profile.');
  }
  return document;
}

export async function validateAnimatedGLB(bytes) {
  inspectAnimatedGLB(bytes);
  const report = await validator.validateBytes(new Uint8Array(bytes), {uri: 'animation.glb', format: 'glb',
    writeTimestamp: false, maxIssues: 100, externalResourceFunction: async () => { throw new Error('External resources are disabled.'); }});
  return {schema_version: '0.1.0', validator: 'KhronosGroup/glTF-Validator', validator_version: validator.version(),
    scene_sha256: sha256(bytes), report};
}

export async function exportCyclingReference(scenario, animated) {
  globalThis.FileReader ??= class { readAsArrayBuffer(blob) {
    blob.arrayBuffer().then((result) => { this.result = result; this.onloadend?.(); });
  } };
  const fixture = createCyclingScene(scenario, animated ? 0 : 2);
  const bytes = Buffer.from(await new GLTFExporter().parseAsync(fixture.scene,
    {binary: true, trs: true, animations: animated ? [fixture.clip] : []}));
  return {bytes, recipe: fixture.recipe};
}

async function hashFile(path) {
  const hash = createHash('sha256'); for await (const chunk of createReadStream(path)) hash.update(chunk);
  return `sha256:${hash.digest('hex')}`;
}
async function sourceBindings() {
  const files = {cycling_cli_sha256: 'cycling-cli.mjs', static_cli_sha256: 'cli.mjs', cycling_viewer_sha256: 'cycling-viewer.mjs',
    cycling_html_sha256: 'cycling.html', cycling_fixture_sha256: 'cycling-fixtures.mjs',
    reference_fixture_sha256: 'fixtures.mjs', package_lock_sha256: 'package-lock.json'};
  return Object.fromEntries(await Promise.all(Object.entries(files).map(async ([key, name]) => [key, await hashFile(resolve(root, name))])));
}

export async function buildCyclingReferences(out, scenarios = SCENARIOS) {
  await requireUnsealed(out); for (const scenario of scenarios) await requireUnsealed(resolve(out, scenario));
  const baseSource = await readFile(resolve(root, 'fixtures.mjs'), 'utf8');
  const contextSource = (await readFile(resolve(root, 'cycling-fixtures.mjs'), 'utf8')).split('\n')
    .filter((line) => !line.startsWith('import ')).join('\n');
  for (const scenario of scenarios) {
    if (!SCENARIOS.includes(scenario)) throw new Error(`Unknown scenario: ${scenario}`);
    const directory = resolve(out, scenario); await mkdir(directory, {recursive: true});
    const frozen = await exportCyclingReference(scenario, false); const animated = await exportCyclingReference(scenario, true);
    const staticReport = await validateGLB(frozen.bytes); const animationReport = await validateAnimatedGLB(animated.bytes);
    assert.equal(staticReport.report.issues.numErrors, 0); assert.equal(animationReport.report.issues.numErrors, 0);
    await writeFile(resolve(directory, 'scene.glb'), frozen.bytes); await writeFile(resolve(directory, 'animation.glb'), animated.bytes);
    await writeFile(resolve(directory, 'scene.mjs'), `${baseSource}\n${contextSource}\nexport const {scene, clip} = createCyclingScene(${JSON.stringify(scenario)}, 0);\nexport const animations = [clip];\n`);
    await writeJSON(resolve(directory, 'context-geometry.json'), {schema_version: '0.1.0', scenario_id: scenario,
      evidence_kind: 'reference-fixture', geometry: frozen.recipe});
    await writeJSON(resolve(directory, 'validator-report.json'), staticReport);
    await writeJSON(resolve(directory, 'animation-validator-report.json'), animationReport);
    await writeJSON(resolve(directory, 'fixture-metadata.json'), {schema_version: '0.1.0', experiment_id: 'pelican-cycling-context/0.1',
      scenario_id: scenario, evidence_kind: 'reference-fixture', condition_id: 'threejs-code', video_condition_id: 'threejs-video',
      empirical_claim_permitted: false, application_control_qualified: false,
      scene_sha256: sha256(frozen.bytes), animation_sha256: sha256(animated.bytes),
      static_snapshot_time_seconds: 2, animation_start_time_seconds: 0,
      motion: {duration_seconds: DURATION, fps: FPS, root_translation: true, wheel_rotation: true, wheel_outer_radius: 0.745,
        crank_wheel_ratio: 0.5, enduro_coasting: scenario === 'enduro-world-championships',
        leg_motion: 'two-segment geometric fixture; no anatomical or contact calibration', physics_assessed: false},
      runtime: {application: 'Three.js', application_version: threeVersion, control_method: 'trusted-reference-code',
        capture_method: 'GLTFExporter', node: process.version, ...await sourceBindings()}});
  }
}

async function serve(frozen, animated) {
  const local = new Map([['/cycling.html', resolve(root, 'cycling.html')], ['/cycling-viewer.mjs', resolve(root, 'cycling-viewer.mjs')]]);
  const server = createServer(async (request, response) => {
    try {
      if (request.method !== 'GET') throw new Error('Read-only server.');
      const pathname = new URL(request.url, 'http://localhost').pathname;
      let data; let type;
      if (pathname === '/scene.glb' || pathname === '/animation.glb') {
        data = pathname === '/scene.glb' ? frozen : animated; type = 'model/gltf-binary';
      } else {
        const path = pathname.startsWith('/three/') ? resolve(threeRoot, pathname.slice(7)) : local.get(pathname);
        if (!path || (pathname.startsWith('/three/') && (relative(threeRoot, path).startsWith(`..${sep}`) || relative(threeRoot, path) === '..'))
          || !['.js', '.mjs', '.html'].includes(extname(path))) throw new Error('Unknown path.');
        data = await readFile(path); type = extname(path) === '.html' ? 'text/html' : 'text/javascript';
      }
      response.writeHead(200, {'Content-Type': type, 'Cache-Control': 'no-store',
        'Content-Security-Policy': "default-src 'none'; script-src 'self' 'unsafe-inline'; connect-src 'self'; style-src 'unsafe-inline'; img-src 'self' blob: data:; object-src 'none'; base-uri 'none'"});
      response.end(data);
    } catch { response.writeHead(404); response.end(); }
  });
  await new Promise((ready, reject) => { server.once('error', reject); server.listen(0, '127.0.0.1', ready); });
  return {server, origin: `http://127.0.0.1:${server.address().port}`};
}

async function binary(name, override) {
  const command = override || name;
  const candidates = isAbsolute(command) ? [command] : (process.env.PATH || '').split(delimiter).map((path) => resolve(path, command));
  for (const path of candidates) {
    try { await access(path, constants.X_OK); return path; } catch { /* Search the declared PATH. */ }
  }
  throw new Error(`Required executable is unavailable: ${command}`);
}

export function validateReferenceMotion(views, frames) {
  // Reference diagnostics only: these transforms do not assess semantics or physics.
  const positionTolerance = 1e-5; const angleTolerance = 1e-3;
  assert.equal(views.length, 4, 'Four static reference views are required.');
  assert.equal(frames.length, FPS * DURATION, '48 reference frames are required.');
  const finite = (value, size, label) => {
    assert(Array.isArray(value) && value.length === size && Array.from(value).every(Number.isFinite),
      `Invalid finite ${label}.`);
    return value;
  };
  const position = (state) => new Vector3().fromArray(finite(state.subject_position, 3, 'subject position'));
  const wheel = (state, name) => {
    const value = new Quaternion().fromArray(finite(state.wheel_quaternions?.[name], 4, `${name} wheel quaternion`));
    assert(Math.abs(value.length() - 1) <= positionTolerance, `Non-unit ${name} wheel quaternion.`);
    return value.normalize();
  };
  for (const state of [...views, ...frames]) {
    position(state); wheel(state, 'front'); wheel(state, 'rear');
    finite(state.camera_matrix_world, 16, 'camera matrix');
    assert(Number.isInteger(state.non_background_pixels) && state.non_background_pixels > 1000
      && state.non_background_pixels <= 512 * 512, 'A reference view or frame is empty or invalid.');
  }
  assert(frames.every((frame, index) => frame.index === index
    && Number.isFinite(frame.time_seconds) && Math.abs(frame.time_seconds - index / FPS) <= 1e-9),
  'Reference frames must retain their ordered sample times.');
  assert(position(frames[0]).distanceTo(position(frames.at(-1))) > positionTolerance, 'Subject did not move.');
  for (const name of ['front', 'rear']) {
    const first = wheel(frames[0], name);
    // angleTo treats q and -q as one orientation; a full turn may share endpoints.
    assert(frames.some((frame) => first.angleTo(wheel(frame, name)) > angleTolerance), `${name} wheel did not rotate.`);
  }
  assert(new Set(frames.map((frame) => frame.sha256)).size > 1, 'Captured frames are identical.');
  assert(frames.every((frame) => frame.camera_matrix_world.every((value, index) =>
    value === frames[0].camera_matrix_world[index])), 'Video camera moved.');
  const snapshot = frames[2 * FPS];
  for (const view of views) {
    assert(position(view).distanceTo(position(snapshot)) <= positionTolerance, 'Static subject differs from the two-second video snapshot.');
    for (const name of ['front', 'rear']) {
      assert(wheel(view, name).angleTo(wheel(snapshot, name)) <= angleTolerance,
        `Static ${name} wheel differs from the two-second video snapshot.`);
    }
  }
  return {subject_transform_changed: true, wheel_transform_changed: true, wheels_individually_rotated: true,
    finite_pose_observations: true, static_snapshot_matches_video: true, static_snapshot_time_seconds: 2,
    frame_pixels_changed: true, camera_unchanged: true, semantics_assessed: false, physics_assessed: false};
}

export async function renderCycling(frozen, animated, out) {
  await requireUnsealed(out); inspectGLB(frozen); inspectAnimatedGLB(animated);
  const staticValidation = await validateGLB(frozen); const animationValidation = await validateAnimatedGLB(animated);
  assert.equal(staticValidation.report.issues.numErrors, 0, 'Static GLB validation failed.');
  assert.equal(animationValidation.report.issues.numErrors, 0, 'Animation GLB validation failed.');
  await mkdir(resolve(out, 'frames'), {recursive: true});
  await writeJSON(resolve(out, 'validator-report.json'), staticValidation);
  await writeJSON(resolve(out, 'animation-validator-report.json'), animationValidation);
  const {server, origin} = await serve(frozen, animated);
  let browser; let deadline;
  try {
    const executable = process.env.PELICAN_CHROMIUM_EXECUTABLE || chromium.executablePath();
    browser = await chromium.launch({headless: true, executablePath: executable, chromiumSandbox: false,
      args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']});
    const context = await browser.newContext({viewport: {width: 512, height: 512}, deviceScaleFactor: 1,
      locale: 'en-US', timezoneId: 'UTC', serviceWorkers: 'block'});
    await context.route('**/*', (route) => route.request().url().startsWith(`${origin}/`) ? route.continue() : route.abort());
    const page = await context.newPage(); const errors = []; page.on('pageerror', (error) => errors.push(error.message));
    const capture = async () => {
      await page.goto(`${origin}/cycling.html`, {waitUntil: 'networkidle', timeout: 30_000});
      await page.waitForFunction(() => window.ready, null, {timeout: 30_000});
      const geometry = await page.evaluate(() => window.loadCyclingScene(false));
      const runtime = {application: 'Three.js cycling GLB viewer', application_version: threeVersion,
        control_method: 'trusted-fixture-capture', capture_method: 'frozen-context-glb',
        node: process.version, playwright: require('playwright/package.json').version, chromium: browser.version(),
        chromium_executable: executable, chromium_executable_sha256: await hashFile(executable),
        chromium_source: process.env.PELICAN_CHROMIUM_SOURCE || 'Playwright managed Chromium',
        sandbox: 'disabled; trusted fixtures only', webgl_renderer: geometry.webgl_renderer,
        webgl_version: geometry.webgl_version, ...await sourceBindings()};
      const staticProfile = await page.evaluate(() => window.staticProfile); const views = [];
      for (const azimuth of staticProfile.azimuth_degrees) {
        const state = await page.evaluate((angle) => window.captureCyclingView({azimuth: angle}), azimuth);
        const path = `view-${String(azimuth).padStart(3, '0')}.png`;
        const bytes = await page.locator('canvas').screenshot({animations: 'disabled', timeout: 30_000});
        await writeFile(resolve(out, path), bytes); views.push({path, sha256: sha256(bytes), bytes: bytes.length, ...state});
      }
      const common = {schema_version: '0.1.0', evidence_kind: 'reference-fixture', empirical_claim_permitted: false,
        application_control_qualified: false, scene_loads: 1, submitted_source_executions: 0, runtime};
      await writeJSON(resolve(out, 'render-metadata.json'), {...common, profile: staticProfile,
        scene_sha256: sha256(frozen), geometry, views});
      const animation = await page.evaluate(() => window.loadCyclingScene(true));
      assert(Math.abs(animation.clip_duration_seconds - DURATION) < 1e-5, 'Animation duration must be four seconds.');
      const profile = await page.evaluate(() => window.videoProfile); const frames = [];
      for (const [index, time] of profile.sample_times.entries()) {
        const state = await page.evaluate((time) => window.captureCyclingView({time}), time);
        const path = `frames/frame-${String(index).padStart(4, '0')}.png`;
        const bytes = await page.locator('canvas').screenshot({animations: 'disabled', timeout: 30_000});
        await writeFile(resolve(out, path), bytes);
        frames.push({path, sha256: sha256(bytes), bytes: bytes.length, index, time_seconds: time, ...state});
      }
      if (errors.length) throw new Error(errors.join('; '));
      const motionChecks = validateReferenceMotion(views, frames);
      const ffmpeg = await binary('ffmpeg', process.env.PELICAN_FFMPEG_EXECUTABLE);
      const ffprobe = await binary('ffprobe', process.env.PELICAN_FFPROBE_EXECUTABLE);
      const encodeArgs = ['-v', 'error', '-y', '-framerate', String(FPS), '-start_number', '0',
        '-i', resolve(out, 'frames/frame-%04d.png'), '-frames:v', String(FPS * DURATION), '-an', '-c:v', 'libx264',
        '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-threads', '1', '-map_metadata', '-1',
        '-fflags', '+bitexact', '-flags:v', '+bitexact', '-movflags', '+faststart', resolve(out, 'video.mp4')];
      await run(ffmpeg, encodeArgs, {timeout: 60_000, maxBuffer: 1024 * 1024});
      const ffmpegVersion = (await run(ffmpeg, ['-version'])).stdout.split('\n')[0];
      const ffprobeVersion = (await run(ffprobe, ['-version'])).stdout.split('\n')[0];
      const movie = await readFile(resolve(out, 'video.mp4'));
      const probe = JSON.parse((await run(ffprobe, ['-v', 'error', '-count_frames', '-show_streams', '-show_format',
        '-of', 'json', resolve(out, 'video.mp4')], {timeout: 30_000})).stdout);
      const streams = probe.streams.filter((stream) => stream.codec_type === 'video');
      assert.equal(streams.length, 1); assert.equal(probe.streams.length, 1);
      assert.equal(streams[0].width, 512); assert.equal(streams[0].height, 512);
      assert.equal(Number(streams[0].nb_read_frames), 48); assert.equal(streams[0].avg_frame_rate, '12/1');
      assert.equal(Number(streams[0].duration), 4);
      await writeJSON(resolve(out, 'ffprobe-report.json'), {schema_version: '0.1.0', tool: 'ffprobe',
        tool_version: ffprobeVersion, returncode: 0, movie_sha256: sha256(movie), report: probe});
      const metadata = {...common, profile, scene_sha256: sha256(animated), static_scene_sha256: sha256(frozen),
        runtime: {...runtime, capture_method: 'frozen-glb-fixed-time-video', ffmpeg: ffmpegVersion, ffprobe: ffprobeVersion,
          ffmpeg_executable: ffmpeg, ffmpeg_sha256: await hashFile(ffmpeg), ffprobe_sha256: await hashFile(ffprobe)},
        animation, frames, video: {path: 'video.mp4', sha256: sha256(movie), bytes: movie.length, codec: streams[0].codec_name},
        encoder_arguments: encodeArgs, motion_checks: motionChecks};
      await writeJSON(resolve(out, 'video-metadata.json'), metadata);
      return metadata;
    };
    return await Promise.race([capture(), new Promise((_, reject) => {
      deadline = setTimeout(() => reject(new Error('Cycling capture exceeded 180 seconds.')), 180_000);
    })]);
  } finally {
    clearTimeout(deadline); await browser?.close(); await new Promise((done) => server.close(done));
  }
}

async function main() {
  const {values, positionals} = parseArgs({allowPositionals: true, options: {
    out: {type: 'string'}, input: {type: 'string'}, animation: {type: 'string'}, setting: {type: 'string'},
    'trusted-fixture': {type: 'boolean', default: false},
  }});
  const [command] = positionals;
  if (positionals.length !== 1 || !['reference', 'render'].includes(command) || !values.out) {
    throw new Error('Usage: cycling-cli.mjs reference --out DIR [--setting ID]; render --trusted-fixture --input scene.glb --animation animation.glb --out DIR');
  }
  const out = resolve(values.out);
  if (command === 'reference') await buildCyclingReferences(out, values.setting ? [values.setting] : SCENARIOS);
  else {
    if (!values['trusted-fixture']) throw new Error('This unqualified worker requires --trusted-fixture.');
    if (!values.input || !values.animation) throw new Error('Both --input and --animation are required.');
    await renderCycling(await readFile(resolve(values.input)), await readFile(resolve(values.animation)), out);
  }
  console.log(JSON.stringify({command, status: 'pass', output: out, evidence_kind: 'reference-fixture'}));
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  main().catch((error) => { console.error(error.message); process.exitCode = 1; });
}
