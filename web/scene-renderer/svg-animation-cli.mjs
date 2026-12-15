/** Trusted, separately profiled SVG/SMIL reference capture; no submitted code. */
import assert from 'node:assert/strict';
import {execFile} from 'node:child_process';
import {createHash} from 'node:crypto';
import {readFile, writeFile, mkdir, realpath} from 'node:fs/promises';
import {createRequire} from 'node:module';
import {dirname, resolve, delimiter, isAbsolute} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {parseArgs, promisify} from 'node:util';

const root = dirname(fileURLToPath(import.meta.url));
const run = promisify(execFile);
const digest = (bytes) => `sha256:${createHash('sha256').update(bytes).digest('hex')}`;
const objectDigest = (value) => digest(JSON.stringify(Object.fromEntries(Object.entries(value).sort())));
const writeJSON = (path, value) => writeFile(path, `${JSON.stringify(value, null, 2)}\n`, {flag: 'wx'});
export const TIMES = Object.freeze(Array.from({length: 48}, (_, index) => index / 12));

export async function runBounded(execute, stop, timeoutMs = 180_000) {
  const cancellation = new AbortController();
  let timer; let execution;
  try {
    execution = Promise.resolve().then(() => execute(cancellation.signal));
    return await Promise.race([execution, new Promise((_, reject) => {
      timer = setTimeout(() => reject(new Error('Capture deadline exceeded.')), timeoutMs);
    })]);
  } finally {
    clearTimeout(timer);
    cancellation.abort();
    // Close an active browser to release screenshot waits, then await all work
    // before finalizing. Close again if a pending launch resolved after abort.
    try { await stop(); }
    finally { await execution?.catch(() => {}); await stop(); }
  }
}

export function validateTimeline(frames) {
  assert.equal(frames.length, 48, 'Exactly 48 ordered records are required.');
  for (let index = 0; index < 48; index++) {
    assert.equal(frames[index].index, index, 'Frame index mismatch.');
    assert.equal(frames[index].time_seconds, TIMES[index], 'Frame time mismatch.');
    assert.equal(frames[index].path, `frames/frame-${String(index).padStart(4, '0')}.png`, 'Frame path mismatch.');
    assert.match(frames[index].sha256, /^sha256:[0-9a-f]{64}$/);
  }
}

export function validateProfile(profile) {
  assert.equal(profile.profile_id, 'cycling-context-svg-video/0.1');
  for (const [key, value] of Object.entries({duration_seconds: 4, fps: 12, frame_count: 48,
    width: 512, height: 512, view_box: '0 0 800 800', camera_motion: 'none', shot_count: 1, audio: 'none',
    time_rule: 't_i=i/12, i=0..47; endpoint 4s excluded', capture: 'one frozen SVG document, paused native SMIL timeline'})) {
    assert.equal(profile[key], value, `Wrong profile value: ${key}`);
  }
}

async function executable(name, override) {
  const command = override || name;
  for (const candidate of isAbsolute(command) ? [command] : (process.env.PATH || '').split(delimiter).map((path) => resolve(path, command))) {
    try { return await realpath(candidate); } catch { /* Try the declared PATH. */ }
  }
  throw new Error(`Required executable is unavailable: ${command}`);
}

export async function capture(bundle) {
  const declaration = JSON.parse(await readFile(resolve(bundle, 'declaration.json'), 'utf8'));
  validateProfile(declaration.profile);
  assert.equal(objectDigest(declaration.profile), declaration.profile_sha256, 'Profile hash mismatch.');
  assert.equal(declaration.condition_id, 'svg-video');
  assert.equal(declaration.evidence_kind, 'reference-fixture');
  assert.equal(declaration.included_in_primary_count, false);
  const source = await readFile(resolve(bundle, 'animation.svg'));
  assert(source.length < 256 * 1024 && source.length > 0, 'SVG source byte bound.');
  assert.equal(digest(source), declaration.source_sha256, 'Frozen SVG hash mismatch.');
  assert.equal(digest(await readFile(resolve(bundle, 'parent-static.svg'))), declaration.parent_static_sha256);
  assert.equal(digest(await readFile(fileURLToPath(import.meta.url))), declaration.capture_sha256);
  assert.equal(digest(await readFile(resolve(root, 'package-lock.json'))), declaration.browser_lock_sha256);
  await mkdir(resolve(bundle, 'frames'));
  const {chromium} = await import('playwright');
  const require = createRequire(import.meta.url);
  const browserPath = process.env.PELICAN_CHROMIUM_EXECUTABLE || chromium.executablePath();
  let browser; let cleanupSucceeded = false;
  const report = {schema_version: 'pelicanbench.svg-animation-capture.v1', passed: false,
    source_sha256: declaration.source_sha256, profile: declaration.profile,
    profile_sha256: declaration.profile_sha256, frames: [],
    model_calls: 0, source_loads: 0, submitted_source_executions: 0,
    semantics_assessed: false, physics_assessed: false, empirical_claim_permitted: false,
    independent_reproduction: false, penpot_animation_qualified: false};
  try {
    const execute = async (signal) => {
      signal.throwIfAborted();
      browser = await chromium.launch({headless: true, executablePath: browserPath, chromiumSandbox: false});
      signal.throwIfAborted();
      const context = await browser.newContext({viewport: {width: 512, height: 512}, deviceScaleFactor: 1,
        locale: 'en-US', timezoneId: 'UTC', serviceWorkers: 'block'});
      const blocked = [];
      await context.route('**/*', (route) => { blocked.push(route.request().url()); return route.abort(); });
      const page = await context.newPage(); const errors = [];
      page.on('pageerror', (error) => errors.push(error.message));
      await page.setContent('<!doctype html><html><head><style>html,body{margin:0;width:512px;height:512px;overflow:hidden}svg{display:block}</style></head><body></body></html>');
      await page.evaluate((text) => {
        if (/<!DOCTYPE|<!ENTITY/i.test(text)) throw new Error('No SVG declarations or entities.');
        const document = new DOMParser().parseFromString(text, 'image/svg+xml');
        if (document.querySelector('parsererror')) throw new Error('Malformed SVG.');
        const allowed = new Set(['svg', 'g', 'title', 'path', 'rect', 'circle', 'ellipse', 'line', 'animateTransform']);
        const elements = [...document.querySelectorAll('*')];
        if (elements.length > 5000) throw new Error('SVG node bound.');
        for (const element of elements) {
          if (element.namespaceURI !== 'http://www.w3.org/2000/svg' || !allowed.has(element.localName)) throw new Error('Unexpected SVG element.');
          for (const attribute of element.attributes) {
            if (attribute.name.startsWith('on') || ['href', 'src', 'style', 'xml:base'].includes(attribute.name)
                || (!attribute.name.startsWith('xmlns') && /(?:url\s*\(|https?:|data:|javascript:|file:)/i.test(attribute.value))) throw new Error('Active/external SVG attribute.');
          }
          if (element.localName === 'animateTransform') {
            if (element.getAttribute('attributeName') !== 'transform' || !['translate', 'rotate'].includes(element.getAttribute('type'))
                || element.getAttribute('dur') !== '4s' || element.getAttribute('repeatCount') !== '1'
                || element.getAttribute('begin') !== '0s' || element.getAttribute('fill') !== 'freeze'
                || element.getAttribute('calcMode') !== 'linear') throw new Error('Unexpected animation contract.');
          }
        }
        const svg = document.documentElement;
        if (svg.localName !== 'svg' || svg.getAttribute('viewBox') !== '0 0 800 800'
            || svg.getAttribute('width') !== '512' || svg.getAttribute('height') !== '512'
            || document.querySelectorAll('animateTransform').length !== 3) throw new Error('Wrong SVG root/profile.');
        globalThis.document.body.append(globalThis.document.adoptNode(svg));
        svg.pauseAnimations(); svg.setCurrentTime(0);
      }, source.toString('utf8'));
      report.source_loads = 1;
      for (const [index, time] of TIMES.entries()) {
        signal.throwIfAborted();
        const state = await page.evaluate(async (time) => {
          const svg = document.querySelector('svg'); svg.setCurrentTime(time);
          await new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done)));
          const matrix = (value) => ['a', 'b', 'c', 'd', 'e', 'f'].map((key) => value[key]);
          return {actual_time_seconds: svg.getCurrentTime(), animations_paused: svg.animationsPaused(),
            viewport_matrix: matrix(svg.getScreenCTM()), setting_matrix: matrix(document.getElementById('setting').getCTM()),
            translation_matrix: matrix(document.getElementById('reference-motion').transform.animVal.getItem(0).matrix),
            rear_wheel_matrix: matrix(document.getElementById('rear-wheel-rotation').transform.animVal.getItem(0).matrix)};
        }, time);
        assert(state.animations_paused); assert(Math.abs(state.actual_time_seconds - time) < 1e-5);
        const bytes = await page.screenshot({animations: 'allow', timeout: 15_000, fullPage: false});
        signal.throwIfAborted();
        assert(bytes.length < 2 * 1024 * 1024);
        const path = `frames/frame-${String(index).padStart(4, '0')}.png`;
        await writeFile(resolve(bundle, path), bytes, {flag: 'wx'});
        report.frames.push({index, time_seconds: time, path, sha256: digest(bytes), bytes: bytes.length, ...state});
      }
      validateTimeline(report.frames);
      report.ordered_frame_sha256 = digest(`${report.frames.map((frame) => frame.sha256).join('\n')}\n`);
      assert.equal(blocked.length, 0, 'Fixture attempted a network request.');
      assert.equal(errors.length, 0, 'Browser error.');
      assert(new Set(report.frames.map((frame) => frame.sha256)).size > 1, 'No visible pixel change.');
      assert.notDeepEqual(report.frames[0].translation_matrix, report.frames.at(-1).translation_matrix);
      assert.notDeepEqual(report.frames[0].rear_wheel_matrix, report.frames.at(-1).rear_wheel_matrix);
      assert(report.frames.every((frame) => JSON.stringify(frame.viewport_matrix) === JSON.stringify(report.frames[0].viewport_matrix)));
      assert(report.frames.every((frame) => JSON.stringify(frame.setting_matrix) === JSON.stringify(report.frames[0].setting_matrix)));
      const ffmpeg = await executable('ffmpeg', process.env.PELICAN_FFMPEG_EXECUTABLE);
      const ffprobe = await executable('ffprobe', process.env.PELICAN_FFPROBE_EXECUTABLE);
      const args = ['-v', 'error', '-n', '-framerate', '12', '-start_number', '0', '-i', resolve(bundle, 'frames/frame-%04d.png'),
        '-frames:v', '48', '-an', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p',
        '-threads', '1', '-map_metadata', '-1', '-fflags', '+bitexact', '-flags:v', '+bitexact', '-movflags', '+faststart', resolve(bundle, 'video.mp4')];
      await run(ffmpeg, args, {timeout: 60_000, maxBuffer: 1024 * 1024, signal});
      const movie = await readFile(resolve(bundle, 'video.mp4')); assert(movie.length < 16 * 1024 * 1024);
      const probe = JSON.parse((await run(ffprobe, ['-v', 'error', '-count_frames', '-show_streams', '-show_format', '-of', 'json', resolve(bundle, 'video.mp4')], {timeout: 30_000, signal})).stdout);
      assert.equal(probe.streams.length, 1); const stream = probe.streams[0];
      assert.equal(stream.codec_type, 'video'); assert.equal(stream.width, 512); assert.equal(stream.height, 512);
      assert.equal(stream.avg_frame_rate, '12/1'); assert.equal(Number(stream.nb_read_frames), 48); assert.equal(Number(stream.duration), 4);
      report.runtime = {node: process.version, playwright: require('playwright/package.json').version,
        chromium: browser.version(), chromium_executable: browserPath, chromium_sha256: digest(await readFile(browserPath)),
        sandbox: 'disabled; trusted authored fixtures only', chromium_source: process.env.PELICAN_CHROMIUM_SOURCE || 'Playwright managed Chromium',
        ffmpeg: (await run(ffmpeg, ['-version'], {timeout: 10_000, signal})).stdout.split('\n')[0], ffmpeg_sha256: digest(await readFile(ffmpeg)),
        ffprobe: (await run(ffprobe, ['-version'], {timeout: 10_000, signal})).stdout.split('\n')[0], ffprobe_sha256: digest(await readFile(ffprobe))};
      report.runtime_sha256 = objectDigest(report.runtime);
      report.video = {path: 'video.mp4', sha256: digest(movie), bytes: movie.length};
      report.encoder_arguments = args;
      report.network_requests = blocked;
      report.motion_checks = {subject_transform_changed: true, wheel_transform_changed: true,
        pixels_changed: true, camera_and_setting_unchanged: true, semantics_assessed: false, physics_assessed: false};
      await writeJSON(resolve(bundle, 'ffprobe-report.json'), {video_sha256: digest(movie), report: probe});
      report.ffprobe_report_sha256 = digest(await readFile(resolve(bundle, 'ffprobe-report.json')));
      signal.throwIfAborted();
      report.passed = true;
    };
    await runBounded(execute, async () => { await browser?.close(); });
  } catch (error) { report.passed = false; report.error = `${error.name}: ${error.message}`.slice(0, 2000); }
  finally {
    try { await browser?.close(); cleanupSucceeded = true; }
    catch (error) { report.cleanup_error = `${error.name}: ${error.message}`.slice(0, 2000); report.passed = false; }
    report.cleanup_succeeded = cleanupSucceeded;
    await writeJSON(resolve(bundle, 'capture-report.json'), report);
  }
  return report;
}

async function main() {
  const {values} = parseArgs({options: {bundle: {type: 'string'}, 'trusted-fixture': {type: 'boolean', default: false}}});
  assert(values.bundle && values['trusted-fixture'], 'Use --trusted-fixture --bundle NEW_FROZEN_BUNDLE.');
  const report = await capture(resolve(values.bundle));
  console.log(JSON.stringify({passed: report.passed, frames: report.frames.length, error: report.error}));
  if (!report.passed) process.exitCode = 1;
}
if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  main().catch((error) => { console.error(error.message); process.exitCode = 1; });
}
