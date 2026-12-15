import * as THREE from 'three';
import {createReferenceScene} from './fixtures.mjs';

// These public, manually specified scenes are engineering fixtures. Their
// setting, anatomy and mechanics have not been calibrated by semantic judges.
export const SCENARIOS = ['beach-footpath', 'velodrome',
  'enduro-world-championships', 'belgian-cobbled-classic'];
export const DURATION = 4;
export const FPS = 12;

export function riderPose(scenario, time) {
  const x = time - 2;
  const y = scenario === 'enduro-world-championships' ? 0.40 - 0.15 * x
    : scenario === 'velodrome' ? 0.2025
      : scenario === 'belgian-cobbled-classic' ? 0.075 + 0.012 * Math.sin(time * Math.PI * 8) : 0.015;
  return {position: [x, y, 0], roll: scenario === 'enduro-world-championships' ? -Math.atan(0.15) : 0,
    wheel: -time / 0.745, crank: Math.PI / 4 + (scenario === 'enduro-world-championships' ? 0 : -time / 1.49)};
}

export function legPose(phase, z) {
  const hip = [0.10, 2.02, z];
  const pedal = [Math.cos(phase) * 0.30, 0.78 + Math.sin(phase) * 0.30, z];
  const ankle = [pedal[0], pedal[1] + 0.09, z];
  const dx = ankle[0] - hip[0];
  const dy = ankle[1] - hip[1];
  const distance = Math.hypot(dx, dy);
  const offset = Math.sqrt(Math.max(0, 0.80 ** 2 - (distance / 2) ** 2));
  const knee = [(hip[0] + ankle[0]) / 2 - dy / distance * offset,
    (hip[1] + ankle[1]) / 2 + dx / distance * offset, z];
  return {hip, pedal, ankle, knee, foot: [pedal[0] + 0.07, pedal[1] + 0.05, z]};
}

// A compact primitive recipe is also retained for the native Blender producer.
// It describes only these reviewed fixtures; it is not a submitted-code format.
export function contextGeometry(scenario) {
  if (!SCENARIOS.includes(scenario)) throw new Error(`Unknown cycling scenario: ${scenario}`);
  const items = [];
  const add = (name, kind, colour, position, scale, extra = {}) => {
    items.push({name, kind, colour, position, scale, ...extra});
  };
  const box = (name, colour, position, scale, extra) => add(name, 'box', colour, position, scale, extra);
  const sphere = (name, colour, position, scale) => add(name, 'sphere', colour, position, scale);
  const cone = (name, colour, position, scale) => add(name, 'cone', colour, position, scale);
  const cylinder = (name, colour, position, scale) => add(name, 'cylinder', colour, position, scale);
  const line = (name, colour, a, b, radius = 0.035) => add(name, 'bar', colour, a, [1, 1, 1], {end: b, radius});
  const tree = (x, z, index, pine = false) => {
    cylinder(`tree-${index}-trunk`, 0x79543b, [x, 1.0, z], [0.13, 2, 0.13]);
    if (pine) {
      cone(`tree-${index}-foliage`, 0x245e45, [x, 2.0, z], [0.85, 2.4, 0.85]);
    } else {
      for (let leaf = 0; leaf < 5; leaf += 1) {
        const angle = leaf * Math.PI * 2 / 5;
        sphere(`tree-${index}-leaf-${leaf}`, 0x39865c,
          [x + Math.cos(angle) * 0.55, 2.13, z + Math.sin(angle) * 0.55], [0.70, 0.14, 0.30]);
      }
    }
  };
  const flag = (x, z, index, belgian = false) => {
    cylinder(`flagpole-${index}`, 0x64748b, [x, 1.25, z], [0.025, 2.5, 0.025]);
    for (let strip = 0; strip < 3; strip += 1) {
      box(`flag-${index}-${strip}`, (belgian ? [0x252525, 0xf9d53b, 0xe83f46] : [0x1d4ed8, 0xffffff, 0xe64242])[strip],
        [x + 0.15 + strip * 0.20, 2.1, z], [0.2, 0.50, 0.035]);
    }
  };
  const glyphs = {
    E: ['111','100','110','100','111'], N: ['101','111','111','111','101'],
    D: ['110','101','101','101','110'], U: ['101','101','101','101','111'],
    R: ['110','101','110','101','101'], O: ['111','101','101','101','111'],
  };
  const enduroSign = () => {
    box('enduro-sign', 0x152a31, [0, 2.6, -2.4], [3.4, 0.85, 0.10]);
    for (const [letterIndex, letter] of [...'ENDURO'].entries()) {
      for (const [row, pattern] of glyphs[letter].entries()) {
        [...pattern].forEach((cell, column) => {
          if (cell === '1') box(`sign-${letterIndex}-${row}-${column}`, 0xffe174,
            [-1.45 + letterIndex * 0.50 + column * 0.12, 2.84 - row * 0.12, -2.33], [0.10, 0.10, 0.035]);
        });
      }
    }
    line('sign-left-support', 0x64748b, [-1.7, 0, -2.4], [-1.7, 3.1, -2.4]);
    line('sign-right-support', 0x64748b, [1.7, 0, -2.4], [1.7, 3.1, -2.4]);
  };
  if (scenario === 'beach-footpath') {
    box('beach-sand', 0xe8d3a3, [0, -0.18, -2.7], [15, 0.3, 4.0]);
    box('sea', 0x38a8b3, [0, -0.12, -5.0], [15, 0.12, 2.8]);
    box('footpath', 0x9ca3a3, [0, -0.065, 0], [15, 0.13, 2.5]);
    box('grass-verge', 0x8eae71, [0, -0.16, 3.0], [15, 0.2, 3.5]);
    for (let index = 0; index < 6; index += 1) {
      box(`wave-${index}`, 0xc5f3ed, [-6 + index * 2.2, -0.043, -4.2 - (index % 2) * 0.5], [1.25, 0.025, 0.08]);
    }
    for (const z of [-1.19, 1.19]) box(`path-edge-${z}`, 0xe7e5de, [0, 0.008, z], [15, 0.025, 0.06]);
    tree(-4.8, -2.5, 0); tree(4.8, -2.8, 1);
    cylinder('umbrella-pole', 0xeee5d2, [-2.7, 0.85, -3.1], [0.035, 1.7, 0.035]);
    cone('umbrella-canopy', 0xee865b, [-2.7, 1.8, -3.1], [0.9, 0.48, 0.9]);
  } else if (scenario === 'velodrome') {
    box('velodrome-base', 0xd1d5d8, [0, -0.25, -3.5], [16, 0.2, 10.0]);
    box('track-infield', 0x5d9276, [0, -0.10, -3.5], [10.0, 0.10, 5.8]);
    const ring = (name, colour, inner, outer, lift = 0) => {
      const vertices = [];
      const faces = [];
      for (let side = 0; side < 2; side += 1) {
        for (let step = 0; step <= 32; step += 1) {
          const angle = -Math.PI / 2 + side * Math.PI + step * Math.PI / 32;
          for (const radius of [inner, outer]) vertices.push((side === 0 ? 3.2 : -3.2) + Math.cos(angle) * radius,
            (radius - 3) * 0.375 + lift, -3.5 + Math.sin(angle) * radius);
        }
      }
      const count = vertices.length / 6;
      for (let index = 0; index < count; index += 1) {
        const a = index * 2; const b = ((index + 1) % count) * 2;
        faces.push(a, b, a + 1, a + 1, b, b + 1);
      }
      add(name, 'mesh', colour, [0, 0, 0], [1, 1, 1], {vertices, faces});
    };
    ring('banked-wood-track', 0xc68d55, 3.0, 4.6);
    ring('track-blue-line', 0x3a91c6, 3.04, 3.12, 0.012);
    ring('track-red-line', 0xc93e43, 3.36, 3.41, 0.012);
    ring('track-black-line', 0x272f34, 3.60, 3.64, 0.012);
    for (let row = 0; row < 3; row += 1) {
      box(`grandstand-${row}`, [0x465e8a, 0x7094b4, 0x465e8a][row], [0, 0.5 + row * 0.45, -8.3 - row * 0.38], [10.5, 0.42, 0.42]);
    }
  } else if (scenario === 'enduro-world-championships') {
    box('forest-floor', 0x758756, [0, -0.75, 0], [15, 0.35, 9]);
    const vertices = [-7, 1.45, -1.2, 7, -0.65, -1.2, 7, -0.65, 1.2, -7, 1.45, 1.2];
    add('descending-dirt-trail', 'mesh', 0xb78754, [0, 0, 0], [1, 1, 1], {vertices, faces: [0, 2, 1, 0, 3, 2]});
    for (const [index, x] of [-5.6, -3.8, 3.9, 5.8].entries()) tree(x, -3.0, index, true);
    cone('distant-peak-left', 0x78837e, [-4.2, 1.3, -4.9], [2.3, 4.0, 1.5]);
    cone('distant-peak-right', 0x8b9591, [4.2, 1.8, -5.1], [2.4, 5.0, 1.8]);
    for (let index = 0; index < 8; index += 1) {
      const x = -6 + index * 1.7;
      sphere(`trail-rock-${index}`, 0x8c8a78, [x, 0.20 - x * 0.15, index % 2 ? 1.45 : -1.5], [0.3, 0.22, 0.25]);
    }
    for (const z of [-1.45, 1.45]) {
      line(`course-tape-${z}`, 0xf4d35d, [-6.3, 1.8, z], [6.3, -0.09, z], 0.025);
      for (let index = 0; index < 5; index += 1) {
        const x = -6 + index * 3;
        line(`stake-${z}-${index}`, 0xe9d4ae, [x, 0.2 - x * 0.15, z], [x, 0.85 - x * 0.15, z]);
      }
    }
    enduroSign(); flag(-3.2, -1.8, 0); flag(3.1, -1.8, 1);
  } else {
    box('cobbled-road-base', 0x71746f, [0, -0.1, 0], [15, 0.16, 2.9]);
    box('roadside-grass', 0x8b9c65, [0, -0.21, 0], [15, 0.15, 9]);
    for (let row = 0; row < 5; row += 1) {
      for (let column = 0; column < 28; column += 1) {
        box(`cobble-${row}-${column}`, [0x8a8980, 0xa2a092, 0x797e79][(row + column) % 3],
          [-7.1 + column * 0.52 + (row % 2) * 0.25, 0.005 + ((row + column) % 3) * 0.008, -1.12 + row * 0.55], [0.48, 0.10, 0.50]);
      }
    }
    for (const [index, x] of [-4.8, -1.5, 2.0, 5.0].entries()) {
      const height = [2.6, 3.1, 2.8, 2.5][index];
      box(`brick-house-${index}`, [0xa9694f, 0xb57b59, 0x8e594d, 0xc29a70][index], [x, height / 2, -3.9], [2.6, height, 1.5]);
      add(`gable-${index}`, 'mesh', 0x4e545b, [x, height, -3.9], [1, 1, 1], {
        vertices: [-1.4, 0, -0.85, 1.4, 0, -0.85, 0, 0.9, -0.85, -1.4, 0, 0.85, 1.4, 0, 0.85, 0, 0.9, 0.85],
        faces: [0, 2, 1, 3, 4, 5, 0, 3, 5, 0, 5, 2, 1, 2, 5, 1, 5, 4],
      });
      for (const windowX of [-0.65, 0.65]) box(`window-${index}-${windowX}`, 0xc4dece, [x + windowX, height * 0.60, -3.12], [0.45, 0.62, 0.035]);
    }
    flag(-4.0, -1.65, 0, true); flag(4.0, -1.65, 1, true);
    for (const z of [-1.7, 1.7]) {
      line(`barrier-top-${z}`, 0xc4cbd0, [-6.0, 0.73, z], [6.0, 0.73, z]);
      for (let index = 0; index < 9; index += 1) line(`barrier-${z}-${index}`, 0xaab5bc,
        [-6 + index * 1.5, 0, z], [-6 + index * 1.5, 0.73, z]);
    }
  }
  return items;
}

function makeContext(scene, recipe) {
  const materials = new Map();
  for (const item of recipe) {
    if (!materials.has(item.colour)) materials.set(item.colour,
      new THREE.MeshStandardMaterial({color: item.colour, roughness: 0.9, metalness: 0, side: THREE.DoubleSide}));
    let geometry;
    if (item.kind === 'box') geometry = new THREE.BoxGeometry(1, 1, 1);
    else if (item.kind === 'sphere') geometry = new THREE.SphereGeometry(1, 16, 10);
    else if (item.kind === 'cone') geometry = new THREE.ConeGeometry(1, 1, 16);
    else if (item.kind === 'cylinder' || item.kind === 'bar') geometry = new THREE.CylinderGeometry(1, 1, 1, 10);
    else {
      geometry = new THREE.BufferGeometry();
      geometry.setAttribute('position', new THREE.Float32BufferAttribute(item.vertices, 3));
      geometry.setIndex(item.faces); geometry.computeVertexNormals();
    }
    geometry.deleteAttribute('uv');
    const object = new THREE.Mesh(geometry, materials.get(item.colour));
    object.name = item.name;
    object.position.set(...item.position); object.scale.set(...item.scale);
    if (item.kind === 'bar') setBar(object, item.position, item.end, item.radius);
    scene.add(object);
  }
}

function setBar(object, start, end, radius = 1) {
  const a = new THREE.Vector3(...start); const b = new THREE.Vector3(...end);
  const direction = b.clone().sub(a);
  object.position.copy(a).add(b).multiplyScalar(0.5);
  object.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), direction.clone().normalize());
  object.scale.set(radius, direction.length(), radius);
}

export function createCyclingScene(scenario, sampleTime = 2) {
  if (!SCENARIOS.includes(scenario)) throw new Error(`Unknown cycling scenario: ${scenario}`);
  const scene = createReferenceScene(scenario === 'enduro-world-championships' ? 0x157f7a : 0xdc2626);
  const rider = new THREE.Group(); rider.name = 'rider_motion';
  for (const object of [...scene.children]) rider.add(object);
  scene.add(rider);
  const wheels = [];
  for (const [name, x] of [['rear', -1.25], ['front', 1.25]]) {
    const wheel = new THREE.Group(); wheel.name = `wheel_${name}_motion`; wheel.position.set(x, 0.73, 0);
    rider.add(wheel); scene.updateMatrixWorld(true);
    for (const object of [...rider.children]) if (object.name.startsWith(`${name}-`)) wheel.attach(object);
    wheels.push(wheel);
    // A small tyre marker makes rotation observable despite spoke symmetry.
    const marker = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.05, 0.08),
      new THREE.MeshStandardMaterial({color: 0xffdc5e, roughness: 0.8}));
    marker.geometry.deleteAttribute('uv'); marker.name = `${name}-rotation-marker`;
    marker.position.set(0, 0.68, 0.075); wheel.add(marker);
  }
  const materials = {};
  rider.traverse((object) => { if (object.isMesh) materials[object.material.name] = object.material; });
  const limbs = [];
  for (const side of [-1, 1]) {
    for (const name of [`crank-${side}`, `pedal-${side}`, `leg-${side}-upper`, `leg-${side}-lower`, `foot-${side}`]) {
      rider.getObjectByName(name)?.removeFromParent();
    }
    const meshes = {};
    for (const [part, material, dimensions] of [['crank', 'metal', null], ['upper', 'beak', null],
      ['lower', 'beak', null], ['pedal', 'tyre', [0.32, 0.07, 0.20]], ['foot', 'beak', [0.32, 0.07, 0.22]]]) {
      const geometry = dimensions ? new THREE.BoxGeometry(...dimensions) : new THREE.CylinderGeometry(1, 1, 1, 12);
      geometry.deleteAttribute('uv');
      const object = new THREE.Mesh(geometry, materials[material]); object.name = `${part}_${side === 1 ? 'near' : 'far'}_motion`;
      rider.add(object); meshes[part] = object;
    }
    limbs.push({side, meshes});
  }
  const recipe = contextGeometry(scenario); makeContext(scene, recipe);
  const pose = (time) => {
    const state = riderPose(scenario, time);
    rider.position.set(...state.position); rider.rotation.z = state.roll;
    wheels.forEach((wheel) => { wheel.rotation.z = state.wheel; });
    for (const {side, meshes} of limbs) {
      const leg = legPose(state.crank + (side < 0 ? Math.PI : 0), side * 0.24);
      setBar(meshes.crank, [0, 0.78, side * 0.24], leg.pedal, 0.035);
      setBar(meshes.upper, leg.hip, leg.knee, 0.06); setBar(meshes.lower, leg.knee, leg.ankle, 0.05);
      meshes.pedal.position.set(...leg.pedal); meshes.foot.position.set(...leg.foot);
    }
    scene.updateMatrixWorld(true);
  };
  const animated = [rider, ...wheels, ...limbs.flatMap(({meshes}) => Object.values(meshes))];
  const tracks = [];
  const times = Array.from({length: DURATION * FPS + 1}, (_, index) => index / FPS);
  const channels = animated.map((object) => ({object, position: [], quaternion: [], scale: []}));
  for (const time of times) {
    pose(time);
    for (const channel of channels) {
      channel.position.push(...channel.object.position.toArray());
      channel.quaternion.push(...channel.object.quaternion.toArray()); channel.scale.push(...channel.object.scale.toArray());
    }
  }
  for (const channel of channels) {
    tracks.push(new THREE.VectorKeyframeTrack(`${channel.object.name}.position`, times, channel.position),
      new THREE.QuaternionKeyframeTrack(`${channel.object.name}.quaternion`, times, channel.quaternion),
      new THREE.VectorKeyframeTrack(`${channel.object.name}.scale`, times, channel.scale));
  }
  const clip = new THREE.AnimationClip('cycling-reference', DURATION, tracks);
  pose(sampleTime);
  return {scene, clip, recipe, pose};
}
