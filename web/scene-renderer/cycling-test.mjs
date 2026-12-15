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
import {exportCyclingReference, inspectAnimatedGLB, requireUnsealed, validateAnimatedGLB} from './cycling-cli.mjs';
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
