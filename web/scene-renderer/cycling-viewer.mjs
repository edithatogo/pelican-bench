import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';

const renderer = new THREE.WebGLRenderer({antialias: false, preserveDrawingBuffer: true});
renderer.setPixelRatio(1); renderer.setSize(512, 512);
renderer.outputColorSpace = THREE.SRGBColorSpace; renderer.toneMapping = THREE.NoToneMapping;
renderer.shadowMap.enabled = false; document.body.appendChild(renderer.domElement);
const shared = {width: 512, height: 512, elevation_degrees: 30, projection: 'orthographic',
  half_span: 6, target: [0, 1.3, 0], bounds_normalization: false, background: '#eaf1f4',
  antialias: false, shadows: false, tone_mapping: 'none', textures: false};
window.staticProfile = {...shared, id: 'cycling-context-four-views/0.1',
  azimuth_degrees: [45, 135, 225, 315], animation: false};
window.videoProfile = {...shared, id: 'cycling-context-video/0.1', azimuth_degrees: 45,
  camera_motion: false, fps: 12, duration_seconds: 4, frame_count: 48,
  sample_times: Array.from({length: 48}, (_, index) => index / 12), animation: true};

let scene;
let gltf;
let mixer;
const camera = new THREE.OrthographicCamera(-6, 6, 6, -6, 0.1, 100);
function setCamera(azimuth) {
  const angle = azimuth * Math.PI / 180; const elevation = Math.PI / 6;
  camera.position.set(24 * Math.cos(angle) * Math.cos(elevation), 1.3 + 24 * Math.sin(elevation),
    24 * Math.sin(angle) * Math.cos(elevation));
  camera.lookAt(0, 1.3, 0); camera.updateMatrixWorld(true);
}

window.loadCyclingScene = async (animated) => {
  if (scene) scene.traverse((object) => {
    object.geometry?.dispose();
    if (object.material) (Array.isArray(object.material) ? object.material : [object.material]).forEach((material) => material.dispose());
  });
  mixer = undefined;
  gltf = await new GLTFLoader().loadAsync(animated ? '/animation.glb' : '/scene.glb');
  scene = new THREE.Scene(); scene.background = new THREE.Color(0xeaf1f4);
  const discard = [];
  let meshes = 0;
  gltf.scene.traverse((object) => {
    if (object.isCamera || object.isLight) discard.push(object);
    if (object.isMesh) meshes += 1;
  });
  discard.forEach((object) => object.removeFromParent()); scene.add(gltf.scene);
  scene.add(new THREE.HemisphereLight(0xffffff, 0xa4b39f, 2.4));
  const light = new THREE.DirectionalLight(0xffffff, 2.0); light.position.set(4, 10, 6); scene.add(light);
  if (animated) {
    if (gltf.animations.length !== 1) throw new Error('One frozen reference animation is required.');
    mixer = new THREE.AnimationMixer(gltf.scene);
    const action = mixer.clipAction(gltf.animations[0]);
    action.setLoop(THREE.LoopOnce, 1); action.clampWhenFinished = true; action.play();
  }
  const gl = renderer.getContext(); const debug = gl.getExtension('WEBGL_debug_renderer_info');
  const bounds = new THREE.Box3().setFromObject(gltf.scene, true);
  return {mesh_count: meshes, clip_count: gltf.animations.length,
    clip_duration_seconds: gltf.animations[0]?.duration ?? null,
    source_bounds: {min: bounds.min.toArray(), max: bounds.max.toArray()},
    webgl_version: gl.getParameter(gl.VERSION),
    webgl_renderer: debug ? gl.getParameter(debug.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER),
    semantics_assessed: false, physics_assessed: false};
};

window.captureCyclingView = async ({azimuth = 45, time = null}) => {
  if (time !== null) {
    if (!mixer) throw new Error('Animation was not loaded under the video profile.');
    mixer.setTime(time);
  }
  setCamera(azimuth); scene.updateMatrixWorld(true);
  await renderer.compileAsync(scene, camera); renderer.render(scene, camera);
  const gl = renderer.getContext(); gl.finish();
  const pixels = new Uint8Array(512 * 512 * 4); gl.readPixels(0, 0, 512, 512, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
  let nonBackground = 0;
  for (let offset = 0; offset < pixels.length; offset += 4) {
    if (pixels[offset] !== pixels[0] || pixels[offset + 1] !== pixels[1] || pixels[offset + 2] !== pixels[2]) nonBackground += 1;
  }
  const rider = gltf.scene.getObjectByName('rider_motion');
  const front = gltf.scene.getObjectByName('wheel_front_motion');
  const rear = gltf.scene.getObjectByName('wheel_rear_motion');
  return {azimuth_degrees: azimuth, elevation_degrees: 30, camera_matrix_world: camera.matrixWorld.toArray(),
    non_background_pixels: nonBackground, subject_position: rider?.getWorldPosition(new THREE.Vector3()).toArray() ?? null,
    wheel_quaternions: {front: front?.quaternion.toArray() ?? null, rear: rear?.quaternion.toArray() ?? null}};
};
window.ready = true;
