// A two-masted ship of "Tide and Tower", as a model any 3D scene may show. Its water line lies at
// y = 0, its bow points to +x, and it is about 2.3 units long. Paint the material `flag` to tell
// one ship from another.
// Saved with: pkit visual save-model visual/assets/ship/ship.js shared/ship/ship.glb

import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { mergeGeometries, mergeVertices, toCreasedNormals } from "three/addons/utils/BufferGeometryUtils.js";

export const pin = "three-187";

const { PI, abs, cos, max, sin } = Math;

const painted = (name, color, roughness) =>
  new THREE.MeshPhysicalMaterial({ name, color, roughness, clearcoat: 0.25, clearcoatRoughness: 0.2, side: THREE.DoubleSide });
const MATERIALS = [
  painted("hull", "#7c3f2c", 0.36),
  painted("oak", "#b06d42", 0.36),
  painted("cream", "#fff0d4", 0.42),
  painted("flag", "#c2607a", 0.5),
  new THREE.MeshPhysicalMaterial({ name: "sail", color: "#fbeed6", roughness: 0.75, side: THREE.DoubleSide }),
  new THREE.MeshPhysicalMaterial({ name: "brass", color: "#e0ab55", metalness: 1, roughness: 0.26 }),
];

// The hull's ribs from stern to bow, and the points of each rib from keel to gunwale.
const RIBS = 40;
const RISE = 14;

const parts = new Map();
const moved = (x, y, z) => new THREE.Matrix4().makeTranslation(x, y, z);

function add(material, geometry, crease = 40) {
  let shape = geometry.index ? geometry.toNonIndexed() : geometry;
  for (const name of Object.keys(shape.attributes)) if (name !== "position") shape.deleteAttribute(name);
  shape.computeVertexNormals();
  shape = toCreasedNormals(shape, THREE.MathUtils.degToRad(crease));
  if (!parts.has(material)) parts.set(material, []);
  parts.get(material).push(shape);
}

// A surface from its corners and its faces, each a list of corners' numbers.
function surface(corners, faces) {
  const made = new THREE.BufferGeometry();
  made.setAttribute("position", new THREE.Float32BufferAttribute(corners.flat(), 3));
  made.setIndex(faces.flatMap((face) => face.slice(2).flatMap((corner, i) => [face[0], face[i + 1], corner])));
  return made;
}

const spar = (material, points, thick) =>
  add(material, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(points.map((p) => new THREE.Vector3(...p))), points.length * 8, thick, 8), 180);

function rib(t) {
  const beam = max(0.004, 0.33 * (t < 0.43 ? 1 - abs(2 * t - 0.86) ** 2.6 * 0.75 : 1 - ((t - 0.43) / 0.57) ** 2.3));
  const sheer = 0.34 + 0.3 * (t - 0.42) ** 2 * (t > 0.42 ? 1.9 : 2.2);
  const rake = t > 0.6 ? 0.22 * ((t - 0.6) / 0.4) ** 2 : 0;
  return Array.from({ length: RISE + 1 }, (_, j) => {
    const up = j / RISE;
    const angle = (up * PI) / 2;
    return [-1 + 2.1 * t + rake * up, beam * sin(angle) ** 0.62, -0.2 + (sheer + 0.2) * (1 - cos(angle)) ** 0.9];
  });
}

function hull() {
  const ribs = Array.from({ length: RIBS + 1 }, (_, i) => rib(i / RIBS));
  const row = RISE + 1;
  const half = ribs.flat();
  const corners = [...half, ...half.map(([x, y, z]) => [x, -y, z])];
  const faces = [];
  const deck = [];
  for (let i = 0; i < RIBS; i++) {
    for (let j = 0; j < RISE; j++) {
      const a = i * row + j;
      const b = half.length + a;
      faces.push([a, a + 1, a + row + 1, a + row], [b, b + row, b + row + 1, b + 1]);
    }
    const edge = i * row + RISE;
    deck.push([edge, half.length + edge, half.length + edge + row, edge + row]);
  }
  faces.push([...Array(row).keys(), ...Array.from({ length: RISE }, (_, j) => half.length + RISE - j)]);
  add("hull", surface(corners, faces));
  add("oak", surface(corners.map(([x, y, z]) => [x, y * 0.97, z - 0.035]), deck));
  for (const side of [1, -1]) {
    const along = (j, out, up) => ribs.filter((_, i) => i % 3 === 0).map((points) => [points[j][0], side * (points[j][1] + out), points[j][2] + up]);
    spar("cream", along(RISE - 3, 0.008, 0), 0.02);
    spar("brass", along(RISE, 0, 0.01), 0.02);
  }
  add("oak", new RoundedBoxGeometry(0.42, 0.4, 0.2, 2, 0.03).applyMatrix4(moved(-0.72, 0, 0.55)), 50);
}

// A square sail full of wind, on a yard above and one below.
function sail(x, foot, width, tall, taper = 0.75, belly = 0.17) {
  const cuts = 14;
  const corners = [];
  const faces = [];
  for (let i = 0; i <= cuts; i++) {
    for (let j = 0; j <= cuts; j++) {
      const across = (i / cuts) * 2 - 1;
      const up = j / cuts;
      const reach = (width * (1 - (1 - taper) * up)) / 2;
      const full = belly * (1 - across ** 2) * (1 - (2 * up - 1) ** 2) ** 0.6;
      corners.push([x + full + 0.02, across * reach, foot + tall * up + 0.05 * (1 - up) * (1 - across ** 2)]);
      if (i < cuts && j < cuts) {
        const a = i * (cuts + 1) + j;
        faces.push([a, a + 1, a + cuts + 2, a + cuts + 1]);
      }
    }
  }
  add("sail", surface(corners, faces), 180);
  for (const [z, reach] of [[foot, width], [foot + tall, width * taper]]) {
    spar("oak", [[x, -reach / 2 - 0.04, z], [x, 0, z], [x, reach / 2 + 0.04, z]], 0.015);
  }
}

function rigging() {
  for (const [x, tall] of [[0.42, 1.45], [-0.28, 1.75]]) {
    spar("oak", [[x, 0, 0.2], [x, 0, tall / 2], [x, 0, tall + 0.12]], 0.03);
    sail(x + 0.03, 0.52, 0.98, (tall - 0.55) * 0.55);
    sail(x + 0.03, 0.55 + (tall - 0.55) * 0.58, 0.74, (tall - 0.55) * 0.4, 0.7, 0.12);
    for (const side of [1, -1]) spar("oak", [[x - 0.16, side * 0.3, 0.42], [x - 0.06, side * 0.14, tall * 0.55], [x, 0, tall * 0.95]], 0.006);
  }
  spar("oak", [[0.95, 0, 0.5], [1.2, 0, 0.62], [1.5, 0, 0.76]], 0.022);
  add("sail", surface([[1.45, 0, 0.75], [0.62, 0.02, 0.62], [0.44, 0, 1.4], [0.8, -0.1, 0.85]], [[0, 1, 3], [1, 2, 3], [2, 0, 3]]), 180);
}

function flag() {
  const corners = [];
  for (let i = 0; i < 12; i++) {
    const along = i / 11;
    const wave = 0.06 * sin(along * 6) * along;
    corners.push([-0.28 - 0.5 * along, wave, 1.88 - 0.03 * along], [-0.28 - 0.5 * along, wave, 1.7 + 0.07 * along]);
  }
  add("flag", surface(corners, Array.from({ length: 11 }, (_, i) => [2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2])), 180);
}

export default function build() {
  hull();
  rigging();
  flag();
  const model = new THREE.Group();
  model.name = "ship";
  const upright = new THREE.Matrix4().makeRotationX(-PI / 2);
  for (const material of MATERIALS) {
    const shape = mergeVertices(mergeGeometries(parts.get(material.name)), 1e-4).applyMatrix4(upright);
    const mesh = new THREE.Mesh(shape, material);
    mesh.name = material.name;
    model.add(mesh);
  }
  return model;
}
