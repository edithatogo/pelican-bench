import assert from 'node:assert/strict';
import {execFile} from 'node:child_process';
import {mkdtemp, readFile, readdir, rm, symlink, writeFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {resolve} from 'node:path';
import {promisify} from 'node:util';
import test from 'node:test';
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {inspectGLB, sha256} from './cli.mjs';
import {exportCyclingReference, inspectAnimatedGLB, requireUnsealed, validateAnimatedGLB, validateReferenceMotion} from './cycling-cli.mjs';
import {SCENARIOS} from './cycling-fixtures.mjs';

const run = promisify(execFile);
const load = (bytes) => new GLTFLoader().parseAsync(bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength), '');

test('all four animated frozen exports pass Khronos, preserve the static profile boundary and repeat deterministically', async () => {
  for (const scenario of SCENARIOS) {
    const {bytes} = await exportCyclingReference(scenario, true);
    const report = await validateAnimatedGLB(bytes);
    assert.equal(report.report.issues.numErrors, 0, scenario);
    assert.equal(report.report.issues.numWarnings, 0, scenario);
    assert.equal(report.scene_sha256, sha256(bytes));
    assert.equal(inspectAnimatedGLB(bytes).animations.length, 1);
    assert.throws(() => inspectGLB(bytes), /animations/);
    assert.equal(sha256(bytes), sha256((await exportCyclingReference(scenario, true)).bytes));
  }
});

test('the emitted GLB itself moves subject and wheels; the static artifact is its two-second snapshot', async () => {
  for (const scenario of SCENARIOS) {
    const frozen = await load((await exportCyclingReference(scenario, false)).bytes);
    const animated = await load((await exportCyclingReference(scenario, true)).bytes);
    assert.equal(animated.animations[0].duration, 4);
    const mixer = new THREE.AnimationMixer(animated.scene);
    mixer.clipAction(animated.animations[0]).play();
    const subject = animated.scene.getObjectByName('rider_motion');
    const wheel = animated.scene.getObjectByName('wheel_front_motion');
    mixer.setTime(0); const initialPosition = subject.position.toArray(); const initialWheel = wheel.quaternion.toArray();
    mixer.setTime(2);
    assert.notDeepEqual(subject.position.toArray(), initialPosition);
    assert.notDeepEqual(wheel.quaternion.toArray(), initialWheel);
    for (const name of ['rider_motion', 'wheel_front_motion', 'wheel_rear_motion', 'pedal_near_motion', 'foot_far_motion']) {
      const first = frozen.scene.getObjectByName(name); const second = animated.scene.getObjectByName(name);
      assert(first.position.distanceTo(second.position) < 1e-5, `${scenario}: ${name} position`);
      assert(first.quaternion.angleTo(second.quaternion) < 1e-3, `${scenario}: ${name} orientation`);
    }
    const crank = animated.scene.getObjectByName('crank_near_motion');
    const enduroPose = crank.quaternion.toArray(); mixer.setTime(3);
    if (scenario === 'enduro-world-championships') assert.deepEqual(crank.quaternion.toArray(), enduroPose);
    else assert.notDeepEqual(crank.quaternion.toArray(), enduroPose);
  }
});

test('new capture refuses unacknowledged input and sealed output including dangling manifest links', async () => {
  const directory = await mkdtemp(resolve(tmpdir(), 'pelican-cycling-'));
  try {
    await assert.rejects(run(process.execPath, ['cycling-cli.mjs', 'render', '--input', '/missing.glb', '--animation', '/missing.glb', '--out', directory],
      {cwd: new URL('.', import.meta.url).pathname}), /trusted-fixture/);
    await writeFile(resolve(directory, 'cycling-submission.json'), '{}');
    await assert.rejects(requireUnsealed(directory), /sealed/);
    assert.deepEqual(await readdir(directory), ['cycling-submission.json']);
    assert.equal(await readFile(resolve(directory, 'cycling-submission.json'), 'utf8'), '{}');
    await rm(resolve(directory, 'cycling-submission.json'));
    await symlink('/does-not-exist', resolve(directory, 'cycling-submission.json'));
    await assert.rejects(requireUnsealed(directory), /sealed/);
  } finally { await rm(directory, {recursive: true, force: true}); }
});

test('reference motion binds both wheel orientations and the static snapshot, with negative controls', async () => {
  let baseline;
  for (const scenario of SCENARIOS) {
    const frozen = await load((await exportCyclingReference(scenario, false)).bytes);
    const animated = await load((await exportCyclingReference(scenario, true)).bytes);
    const mixer = new THREE.AnimationMixer(animated.scene);
    mixer.clipAction(animated.animations[0]).play();
    const observe = (gltf, index = 0) => {
      gltf.scene.updateMatrixWorld(true);
      // Real exported poses; synthetic camera/pixel observations isolate this unit check.
      // The existing trusted-reference pilot supplies actual browser captures.
      return {index, time_seconds: index / 12, sha256: `unit-pixel-observation-${index}`,
        camera_matrix_world: new THREE.Matrix4().toArray(), non_background_pixels: 2000,
        subject_position: gltf.scene.getObjectByName('rider_motion').getWorldPosition(new THREE.Vector3()).toArray(),
        wheel_quaternions: Object.fromEntries(['front', 'rear'].map((name) =>
          [name, gltf.scene.getObjectByName(`wheel_${name}_motion`).quaternion.toArray()]))};
    };
    const views = Array.from({length: 4}, () => observe(frozen));
    const frames = Array.from({length: 48}, (_, index) => { mixer.setTime(index / 12); return observe(animated, index); });
    const result = validateReferenceMotion(views, frames);
    assert.equal(result.wheels_individually_rotated, true, scenario);
    assert.equal(result.static_snapshot_matches_video, true, scenario);
    assert.equal(result.semantics_assessed, false);
    assert.equal(result.physics_assessed, false);
    baseline ??= {views, frames};
  }
  const controls = [
    ['stationary front', ({frames}) => frames.forEach((frame) => { frame.wheel_quaternions.front = frames[0].wheel_quaternions.front; }), /front wheel did not rotate/],
    ['stationary rear', ({frames}) => frames.forEach((frame) => { frame.wheel_quaternions.rear = frames[0].wheel_quaternions.rear; }), /rear wheel did not rotate/],
    ['quaternion sign only', ({frames}) => {
      const first = frames[0].wheel_quaternions.front;
      frames.forEach((frame, index) => { frame.wheel_quaternions.front = first.map((value) => index % 2 ? -value : value); });
    }, /front wheel did not rotate/],
    ['missing wheel', ({frames}) => { delete frames[3].wheel_quaternions.rear; }, /Invalid finite rear wheel/],
    ['nonfinite subject', ({frames}) => { frames[3].subject_position[0] = Infinity; }, /Invalid finite subject/],
    ['nonfinite wheel', ({frames}) => { frames[3].wheel_quaternions.front[0] = NaN; }, /Invalid finite front wheel/],
    ['nonunit wheel', ({frames}) => { frames[3].wheel_quaternions.rear = [0, 0, 0, 0]; }, /Non-unit rear wheel/],
    ['nonfinite camera', ({frames}) => { frames[3].camera_matrix_world[0] = Infinity; }, /Invalid finite camera/],
    ['static subject mismatch', ({views}) => { views[3].subject_position[0] += 1; }, /Static subject differs/],
    ['static wheel mismatch', ({views}) => {
      views[0].wheel_quaternions.front = new THREE.Quaternion().fromArray(views[0].wheel_quaternions.front)
        .multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 0, 1), 0.1)).toArray();
    }, /Static front wheel differs/],
    ['moving camera', ({frames}) => { frames[3].camera_matrix_world[12] += 1; }, /Video camera moved/],
    ['empty frame', ({frames}) => { frames[3].non_background_pixels = 0; }, /empty or invalid/],
    ['identical pixels', ({frames}) => frames.forEach((frame) => { frame.sha256 = frames[0].sha256; }), /frames are identical/],
    ['stationary subject', ({frames}) => frames.forEach((frame) => { frame.subject_position = frames[0].subject_position; }), /Subject did not move/],
    ['missing frame', ({frames}) => { frames.pop(); }, /48 reference frames/],
    ['unordered frames', ({frames}) => { [frames[1], frames[2]] = [frames[2], frames[1]]; }, /ordered sample times/],
  ];
  for (const [name, mutate, expected] of controls) {
    const changed = structuredClone(baseline); mutate(changed);
    assert.throws(() => validateReferenceMotion(changed.views, changed.frames), expected, name);
  }
  // A real turn can return to the initial orientation; use the whole sequence.
  const fullTurn = structuredClone(baseline);
  for (const name of ['front', 'rear']) fullTurn.frames.at(-1).wheel_quaternions[name] = fullTurn.frames[0].wheel_quaternions[name];
  assert.equal(validateReferenceMotion(fullTurn.views, fullTurn.frames).wheels_individually_rotated, true);
});
