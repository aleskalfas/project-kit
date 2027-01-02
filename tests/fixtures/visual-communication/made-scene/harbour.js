// The tests' 3D scene: a beacon on a calm sea, and the page's title standing before it.

import * as THREE from "three";

export const pin = "three-187";

const ANGLE = 30;
const LOOK = new THREE.Vector3(0, 1.4, 0);
const EYE = new THREE.Vector3(0, 2.2, 13);

// How far before the camera the title stands, and how thick its letters are, in px.
const TITLE_AT = 9;
const THICK = 6;

export default async function build({ frame, title, colour, model }) {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color("#a9c6d8");

  const sea = new THREE.Mesh(
    new THREE.PlaneGeometry(200, 200),
    new THREE.MeshStandardMaterial({ color: colour("accent"), roughness: 0.25 }),
  );
  sea.rotation.x = -Math.PI / 2;
  scene.add(sea);

  const beacon = await model("shared/beacon/beacon.glb");
  beacon.position.set(3.2, 0, -1);
  scene.add(beacon);

  const sun = new THREE.DirectionalLight("#fff1dc", 3);
  sun.position.set(-4, 6, 8);
  scene.add(sun);

  const camera = new THREE.PerspectiveCamera(ANGLE, 1, 0.1, 400);
  camera.position.copy(EYE);
  camera.lookAt(LOOK);

  if (title) scene.add(standing(title, frame, camera));
  return { scene, camera };
}

// The title's letters before the camera, each where the page lays it: a px of the frame is
// `size` of the scene at that distance.
function standing(title, frame, camera) {
  const size = (2 * TITLE_AT * Math.tan(THREE.MathUtils.degToRad(ANGLE / 2))) / frame.height;
  const words = new THREE.Group();
  const painted = new THREE.MeshStandardMaterial({ color: "#fffdf6", roughness: 0.5 });
  for (const letter of title.letters) {
    const shape = new THREE.ExtrudeGeometry(letter.shapes(), { depth: THICK, bevelEnabled: false });
    const mesh = new THREE.Mesh(shape, painted);
    mesh.position.set(letter.x - frame.width / 2, frame.height / 2 - letter.y, -THICK);
    words.add(mesh);
  }
  words.scale.setScalar(size);
  words.quaternion.copy(camera.quaternion);
  words.position.copy(camera.position).add(camera.getWorldDirection(new THREE.Vector3()).multiplyScalar(TITLE_AT));
  return words;
}
