import * as THREE from 'three';

// Public, manually specified primitives. These are engineering fixtures, never
// model outputs or calibrated evidence of pelican recognition.
export function createReferenceScene(frameColour = 0xdc2626) {
  const scene = new THREE.Scene();
  const materials = Object.fromEntries(Object.entries({
    feather: 0xf8f6ed, wing: 0xc9ced3, beak: 0xf4b942, pouch: 0xe89d3d,
    tyre: 0x20242a, metal: 0x64748b, frame: frameColour,
  }).map(([name, color]) => [name, new THREE.MeshStandardMaterial({
    name, color, roughness: 0.8, metalness: 0,
  })]));

  function mesh(name, geometry, material, position, scale = [1, 1, 1]) {
    geometry.deleteAttribute('uv');
    const object = new THREE.Mesh(geometry, materials[material]);
    object.name = name;
    object.position.set(...position);
    object.scale.set(...scale);
    scene.add(object);
    return object;
  }

  function ellipsoid(name, material, position, scale) {
    return mesh(name, new THREE.SphereGeometry(1, 24, 16), material, position, scale);
  }

  function bar(name, start, end, radius, material) {
    const a = new THREE.Vector3(...start);
    const b = new THREE.Vector3(...end);
    const direction = b.clone().sub(a);
    const object = mesh(name,
      new THREE.CylinderGeometry(radius, radius, direction.length(), 12), material,
      a.clone().add(b).multiplyScalar(0.5).toArray());
    object.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), direction.normalize());
    return object;
  }

  for (const [name, x] of [['rear', -1.25], ['front', 1.25]]) {
    mesh(`${name}-tyre`, new THREE.TorusGeometry(0.68, 0.065, 12, 48), 'tyre', [x, 0.73, 0]);
    mesh(`${name}-rim`, new THREE.TorusGeometry(0.59, 0.025, 8, 48), 'metal', [x, 0.73, 0]);
    bar(`${name}-axle`, [x, 0.73, -0.10], [x, 0.73, 0.10], 0.06, 'metal');
    for (let index = 0; index < 12; index += 1) {
      const angle = index * Math.PI / 6;
      bar(`${name}-spoke-${index}`, [x, 0.73, 0],
        [x + Math.cos(angle) * 0.59, 0.73 + Math.sin(angle) * 0.59, 0], 0.012, 'metal');
    }
  }

  const rear = [-1.25, 0.73, 0];
  const crank = [0, 0.78, 0];
  const seat = [-0.35, 1.78, 0];
  const steering = [0.83, 1.78, 0];
  for (const [index, [a, b]] of [
    [rear, crank], [rear, seat], [seat, crank], [seat, steering],
    [crank, steering], [steering, [1.25, 0.73, 0]],
  ].entries()) bar(`frame-${index}`, a, b, 0.055, 'frame');
  ellipsoid('saddle', 'tyre', [-0.35, 1.90, 0], [0.32, 0.07, 0.16]);
  bar('handlebar-stem', steering, [0.95, 2.18, 0], 0.045, 'metal');
  bar('handlebar', [0.95, 2.18, -0.28], [0.95, 2.18, 0.28], 0.045, 'tyre');
  bar('crank-axle', [0, 0.78, -0.24], [0, 0.78, 0.24], 0.045, 'metal');
  for (const z of [-0.24, 0.24]) {
    const direction = z < 0 ? -1 : 1;
    bar(`crank-${direction}`, [0, 0.78, z], [direction * 0.25, 0.96, z], 0.035, 'metal');
    mesh(`pedal-${direction}`, new THREE.BoxGeometry(0.32, 0.07, 0.20), 'tyre',
      [direction * 0.25, 0.96, z]);
    bar(`leg-${direction}-upper`, [0.10, 2.02, z], [0.42, 1.48, z], 0.06, 'beak');
    bar(`leg-${direction}-lower`, [0.42, 1.48, z], [direction * 0.25, 1.06, z], 0.05, 'beak');
    mesh(`foot-${direction}`, new THREE.BoxGeometry(0.32, 0.07, 0.22), 'beak',
      [direction * 0.25 + 0.05, 1.04, z]);
  }

  ellipsoid('body', 'feather', [-0.15, 2.40, 0], [0.90, 0.57, 0.43]);
  ellipsoid('tail', 'feather', [-1.00, 2.40, 0], [0.38, 0.13, 0.20]).rotation.z = 0.25;
  for (const z of [-0.39, 0.39]) {
    ellipsoid(`wing-${z}`, 'wing', [-0.30, 2.44, z], [0.62, 0.25, 0.11]);
  }
  ellipsoid('neck', 'feather', [0.40, 2.88, 0], [0.24, 0.50, 0.25]).rotation.z = 0.25;
  ellipsoid('head', 'feather', [0.67, 3.28, 0], [0.32, 0.25, 0.26]);
  const bill = mesh('bill', new THREE.ConeGeometry(0.15, 1.05, 4), 'beak', [1.27, 3.20, 0]);
  bill.rotation.z = -Math.PI / 2;
  ellipsoid('pouch', 'pouch', [1.12, 3.04, 0], [0.46, 0.15, 0.15]);
  for (const z of [-0.235, 0.235]) {
    ellipsoid(`eye-${z}`, 'tyre', [0.76, 3.33, z], [0.045, 0.045, 0.025]);
  }
  scene.updateMatrixWorld(true);
  return scene;
}

export function createPlanarNegative() {
  const scene = new THREE.Scene();
  const geometry = new THREE.PlaneGeometry(4, 3);
  geometry.deleteAttribute('uv');
  const plane = new THREE.Mesh(geometry,
    new THREE.MeshStandardMaterial({color: 0xd9e3ef, roughness: 0.8, side: THREE.DoubleSide}));
  // A plausible label is deliberately not evidence that geometry is 3D.
  plane.name = 'pelican-riding-bicycle';
  plane.position.y = 1.5;
  scene.add(plane);
  return scene;
}
