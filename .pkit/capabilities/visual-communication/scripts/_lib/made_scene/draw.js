// Draws a 3D scene by path tracing, as a JPEG (visual-communication DEC-099 points 1, 3 and 4).

import * as THREE from "three";
import { agxToneMapping, dot, float, max, mix, pow, sRGBTransferOETF, texture, vec3, vec4 } from "three/tsl";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";
import { initUNetFromURL } from "oidn-webgpu";
import { OIDNDenoiser, WebGPUPathTracer } from "three-gpu-pathtracer/webgpu";

const WEIGHTS = "/three/oidn-weights/rt_hdr_alb_nrm.tza";

// How many times light turns, and the brightest a turn may add, which keeps sparks out.
const BOUNCES = 6;
const BRIGHTEST_TURN = 4;

// How long one step may hold the graphics card, in milliseconds, and what it starts with.
const STEP_TIME = 120;
const STEP_SIZE = 2e6;

// A colour's weight in how light it looks.
const LIGHTNESS = vec3(0.2126, 0.7152, 0.0722);

// The picture `handed` asks for, as base64: see `plugins/made_scene.py` for what it holds.
export async function draw(handed) {
  const { default: build } = await import("/code.js");
  if (typeof build !== "function") throw new Error("the 3D scene's file exports no default function");
  const made = await seeded(() => build(given(handed)));
  if (!made?.scene?.isScene || !made.camera?.isCamera) {
    throw new Error("the 3D scene's function returns no `scene` and `camera` of three.js");
  }
  const renderer = await started(handed.width, handed.height);
  aim(made.camera, handed);
  made.scene.background ??= new THREE.Color(0);
  made.scene.updateMatrixWorld(true);
  const light = await traced(renderer, made, handed);
  const ground = new THREE.NodeMaterial();
  ground.fragmentNode = finished(light, made);
  renderer.setRenderTarget(null);
  new THREE.QuadMesh(ground).render(renderer);
  const url = renderer.domElement.toDataURL("image/jpeg", handed.quality);
  renderer.domElement.remove();
  renderer.dispose();
  return url.slice(url.indexOf(",") + 1);
}

// The renderer, on a graphics card, with every byte of its memory the card offers.
async function started(width, height) {
  const adapter = await navigator.gpu?.requestAdapter();
  if (!adapter) throw new Error("no graphics card: the browser offers none to draw on");
  const { maxStorageBufferBindingSize, maxBufferSize } = adapter.limits;
  const renderer = new THREE.WebGPURenderer({
    antialias: false,
    requiredLimits: { maxStorageBufferBindingSize, maxBufferSize },
  });
  renderer.setPixelRatio(1);
  renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
  renderer.toneMapping = THREE.NoToneMapping;
  document.body.append(renderer.domElement);
  await renderer.init();
  renderer.setSize(width, height, false);
  return renderer;
}

// The light the camera sees, path traced and cleaned of grain.
async function traced(renderer, { scene, camera }, { width, height, samples }) {
  const tracer = new WebGPUPathTracer(renderer);
  Object.assign(tracer, {
    renderToCanvas: false,
    synchronizeRenderSize: false,
    maxBounces: BOUNCES,
    maxSamples: samples,
    dynamicLowRes: false,
    renderDelay: 0,
    fadeDuration: 0,
    clampIndirect: BRIGHTEST_TURN,
    adaptiveFrameBudget: true,
    targetFrameTime: STEP_TIME,
    frameBudget: STEP_SIZE,
  });
  tracer.setSize(width, height);
  tracer.setDenoiser(new OIDNDenoiser({ initUNetFromURL, auxWeightsUrl: WEIGHTS }));
  await tracer.setScene(scene, camera);
  while (!tracer.complete && !window.pkit.errors.length) {
    tracer.renderSample();
    await new Promise((done) => requestAnimationFrame(done));
  }
  const light = new THREE.RenderTarget(width, height, { type: THREE.HalfFloatType });
  tracer.renderTo(light, { output: "beauty" });
  return light.texture;
}

// The light as the picture's colours: AgX, then the scene's own finish.
function finished(light, { exposure = 1, contrast = 1, saturation = 1, finish = null }) {
  let colour = max(agxToneMapping(texture(light).xyz, float(exposure)), 0);
  colour = sRGBTransferOETF(pow(colour, vec3(contrast)));
  colour = mix(vec3(dot(colour, LIGHTNESS)), colour, saturation);
  return vec4((finish ? finish(colour) : colour).clamp(0, 1), 1);
}

// The camera, made for the frame, drawing the overhang at each side too.
function aim(camera, { frame, overhang }) {
  const { width, height } = frame;
  if (camera.isPerspectiveCamera) camera.aspect = width / height;
  camera.setViewOffset(width, height, -overhang, 0, width + 2 * overhang, height);
  camera.updateProjectionMatrix();
  camera.updateMatrixWorld(true);
}

// What the scene's function is handed.
function given({ frame, overhang, colours, models, title }) {
  return Object.freeze({
    frame,
    overhang,
    title: title && { ...title, letters: title.letters.map(withShapes) },
    colour: (role) => coloured(colours, role),
    model: (name, roles = {}) => placed(models, name, (role) => coloured(colours, role), roles),
  });
}

function coloured(colours, role) {
  if (!Object.hasOwn(colours, role)) {
    throw new Error(`the 3D scene reads the role \`${role}\`, which its image names under no \`roles\``);
  }
  return new THREE.Color(colours[role]);
}

// A model's shapes, with no light and no camera of its own. `roles` gives a material, by its
// name, the brand's role it takes.
async function placed(models, name, colour, roles) {
  if (!Object.hasOwn(models, name)) {
    throw new Error(`the 3D scene shows the model \`${name}\`, which its image names under no \`models\``);
  }
  const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
  const data = await (await fetch(`/${models[name]}`)).arrayBuffer();
  const { scene } = await loader.parseAsync(data, "");
  const left = new Set(Object.keys(roles));
  const dropped = [];
  scene.traverse((each) => {
    if (each.isLight || each.isCamera) dropped.push(each);
    if (!each.isMesh) return;
    plain(each.geometry);
    for (const material of [each.material].flat()) {
      if (Object.hasOwn(roles, material.name)) {
        material.color.copy(colour(roles[material.name]));
        left.delete(material.name);
      }
    }
  });
  if (left.size) throw new Error(`the model \`${name}\` holds no material named \`${[...left].join("`, `")}\``);
  for (const each of dropped) each.removeFromParent();
  return scene;
}

// Packed numbers as plain ones, which the path tracer reads.
function plain(geometry) {
  for (const [name, held] of Object.entries(geometry.attributes)) {
    if (held.array instanceof Float32Array && !held.isInterleavedBufferAttribute) continue;
    const numbers = new Float32Array(held.count * held.itemSize);
    for (let at = 0; at < held.count; at++) {
      for (let part = 0; part < held.itemSize; part++) {
        numbers[at * held.itemSize + part] = held.getComponent(at, part);
      }
    }
    geometry.setAttribute(name, new THREE.BufferAttribute(numbers, held.itemSize));
  }
}

// A letter with its outline as shapes of three.js, y up, its origin on its line's baseline.
function withShapes(letter) {
  const shapes = () => {
    const path = new THREE.ShapePath();
    for (const [step, ...points] of letter.outline) {
      if (step === "M") path.moveTo(...points);
      else if (step === "L") path.lineTo(...points);
      else if (step === "Q") path.quadraticCurveTo(...points);
      else path.bezierCurveTo(...points);
    }
    return path.toShapes();
  };
  return { ...letter, shapes };
}

// Runs `make` with chance repeated, so a scene that scatters things scatters them alike each time.
async function seeded(make) {
  const chance = Math.random;
  let state = 1;
  Math.random = () => {
    state = (state + 0x6d2b79f5) | 0;
    let mixed = Math.imul(state ^ (state >>> 15), 1 | state);
    mixed = (mixed + Math.imul(mixed ^ (mixed >>> 7), 61 | mixed)) ^ mixed;
    return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296;
  };
  try {
    return await make();
  } finally {
    Math.random = chance;
  }
}
