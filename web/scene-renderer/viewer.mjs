import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';

const renderer = new THREE.WebGLRenderer({antialias: false, preserveDrawingBuffer: true});
renderer.setPixelRatio(1);
renderer.setSize(512, 512);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.NoToneMapping;
renderer.shadowMap.enabled = false;
document.body.appendChild(renderer.domElement);
window.renderProfile = {
  id: 'pelican-glb-four-views/0.1', width: 512, height: 512,
  azimuth_degrees: [45, 135, 225, 315], elevation_degrees: 20,
  projection: 'orthographic', longest_extent: 2.8, half_span: 2.0,
  background: '#f1f3f5', antialias: false, tone_mapping: 'none',
  shadows: false, textures: false, animation: false,
};

window.loadFrozenScene = async () => {
  // Load once. Camera changes never evaluate submitted source or re-import it.
  const gltf = await new GLTFLoader().loadAsync('/scene.glb');
  const bounds = new THREE.Box3().setFromObject(gltf.scene, true);
  const dimensions = bounds.getSize(new THREE.Vector3());
  const centre = bounds.getCenter(new THREE.Vector3());
  const longest = Math.max(...dimensions.toArray());
  if (!Number.isFinite(longest) || longest <= 0) throw new Error('Scene has no finite geometry bounds.');

  let meshes = 0;
  let triangles = 0;
  const discard = [];
  gltf.scene.traverse((object) => {
    if (object.isLight || object.isCamera) discard.push(object);
    if (object.isMesh) {
      meshes += 1;
      triangles += (object.geometry.index?.count ?? object.geometry.attributes.position.count) / 3;
    }
  });
  discard.forEach((object) => object.removeFromParent());
  gltf.scene.position.sub(centre);
  const normalized = new THREE.Group();
  normalized.add(gltf.scene);
  normalized.scale.setScalar(2.8 / longest);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0xf1f3f5);
  scene.add(normalized);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x9ca3af, 2.4));
  const light = new THREE.DirectionalLight(0xffffff, 2.0);
  light.position.set(4, 7, 5);
  scene.add(light);
  const camera = new THREE.OrthographicCamera(-2.0, 2.0, 2.0, -2.0, 0.1, 30);
  const gl = renderer.getContext();
  const debug = gl.getExtension('WEBGL_debug_renderer_info');
  window.renderInfo = {
    mesh_count: meshes, triangle_count: triangles,
    source_bounds: {min: bounds.min.toArray(), max: bounds.max.toArray(), extent: dimensions.toArray()},
    geometry_diagnostics: {
      // ponytail: extent ratio catches the axis-aligned flat fixture only;
      // affine planarity and billboard challenges need separate qualification.
      minimum_to_maximum_extent: Math.min(...dimensions.toArray()) / longest,
      approximately_planar: Math.min(...dimensions.toArray()) / longest < 0.01,
      semantics_assessed: false,
    },
    webgl_version: gl.getParameter(gl.VERSION),
    webgl_renderer: debug ? gl.getParameter(debug.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER),
    three_revision: THREE.REVISION,
  };
  window.captureView = async (azimuth) => {
    const elevation = 20 * Math.PI / 180;
    const angle = azimuth * Math.PI / 180;
    camera.position.set(6 * Math.cos(angle) * Math.cos(elevation), 6 * Math.sin(elevation),
      6 * Math.sin(angle) * Math.cos(elevation));
    camera.lookAt(0, 0, 0);
    camera.updateMatrixWorld(true);
    await renderer.compileAsync(scene, camera);
    renderer.render(scene, camera);
    gl.finish();
    const pixels = new Uint8Array(512 * 512 * 4);
    gl.readPixels(0, 0, 512, 512, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
    let nonBackground = 0;
    for (let offset = 0; offset < pixels.length; offset += 4) {
      if (pixels[offset] !== pixels[0] || pixels[offset + 1] !== pixels[1]
          || pixels[offset + 2] !== pixels[2]) nonBackground += 1;
    }
    return {azimuth_degrees: azimuth, elevation_degrees: 20,
      camera_position: camera.position.toArray(), camera_matrix_world: camera.matrixWorld.toArray(),
      non_background_pixels: nonBackground};
  };
  return window.renderInfo;
};
window.ready = true;
