import assert from 'node:assert/strict';
import test from 'node:test';
import {TIMES, runBounded, validateProfile, validateTimeline} from './svg-animation-cli.mjs';

const profile = {profile_id: 'cycling-context-svg-video/0.1', duration_seconds: 4, fps: 12,
  frame_count: 48, width: 512, height: 512, view_box: '0 0 800 800', camera_motion: 'none',
  shot_count: 1, audio: 'none', time_rule: 't_i=i/12, i=0..47; endpoint 4s excluded',
  capture: 'one frozen SVG document, paused native SMIL timeline'};
const frames = TIMES.map((time, index) => ({index, time_seconds: time,
  path: `frames/frame-${String(index).padStart(4, '0')}.png`, sha256: `sha256:${'0'.repeat(64)}`}));

test('fixed profile has 48 samples in [0, 4), not an extra endpoint', () => {
  validateProfile(profile);
  validateTimeline(frames);
  assert.equal(TIMES.length, 48);
  assert.equal(TIMES[0], 0);
  assert.equal(TIMES.at(-1), 47 / 12);
  assert(!TIMES.includes(4));
  for (const key of ['fps', 'duration_seconds', 'frame_count', 'width', 'height']) {
    assert.throws(() => validateProfile({...profile, [key]: profile[key] + 1}));
  }
  assert.throws(() => validateProfile({...profile, profile_id: 'cycling-context-video/0.1'}));
  assert.throws(() => validateProfile({...profile, view_box: '0 0 512 512'}));
});

test('missing, reordered, duplicated, retimed and relabelled frames cannot pass', () => {
  assert.throws(() => validateTimeline(frames.slice(1)));
  assert.throws(() => validateTimeline([...frames, frames[0]]));
  assert.throws(() => validateTimeline(frames.toReversed()));
  for (const replacement of [frames[0], {...frames[1], time_seconds: 4},
    {...frames[1], path: '../frame.png'}, {...frames[1], sha256: 'sha256:abc'}]) {
    const changed = structuredClone(frames); changed[1] = replacement;
    assert.throws(() => validateTimeline(changed));
  }
});

test('deadline cancels pending work and closes a browser that arrives after abort', async () => {
  const events = []; let launched = false; let release;
  const pending = new Promise((resolve) => { release = resolve; });
  await assert.rejects(runBounded(async (signal) => {
    await pending;
    launched = true; events.push('late-launch');
    signal.throwIfAborted();
    events.push('incorrect-late-success');
  }, async () => {
    if (launched) events.push('closed');
    else release();
  }, 5), /deadline exceeded/);
  events.push('terminal-receipt');
  await new Promise((resolve) => setTimeout(resolve, 10));
  assert.deepEqual(events, ['late-launch', 'closed', 'terminal-receipt']);
});
