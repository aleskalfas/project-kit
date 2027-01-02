// The lighthouse of "Tide and Tower", as a model any 3D scene may show. It stands on y = 0, its
// door faces +z, and it is about 7 units tall. Its stripes are the materials `cream` and `plum`.
// Saved with: pkit visual save-model visual/assets/lighthouse/lighthouse.js shared/lighthouse/lighthouse.glb

import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { mergeGeometries, mergeVertices, toCreasedNormals } from "three/addons/utils/BufferGeometryUtils.js";

export const pin = "three-187";

const { PI, cos, sin } = Math;
const TURN = 2 * PI;

// How finely a round part is cut.
const ROUND = 72;

const painted = (name, color, more = {}) =>
  new THREE.MeshPhysicalMaterial({ name, color, roughness: 0.42, clearcoat: 0.25, clearcoatRoughness: 0.2, ...more });
const metal = (name, color, roughness) => new THREE.MeshPhysicalMaterial({ name, color, metalness: 1, roughness });
const lit = (name, color, emissiveIntensity) =>
  new THREE.MeshPhysicalMaterial({ name, color, emissive: color, emissiveIntensity });

const MATERIALS = [
  painted("cream", "#fff0d4"),
  painted("plum", "#7c2f4e"),
  painted("night", "#2b3a78"),
  painted("stone", "#8d7790", { roughness: 0.6, clearcoat: 0 }),
  painted("oak", "#a8643c", { roughness: 0.36 }),
  metal("brass", "#e0ab55", 0.26),
  metal("copper", "#c9784c", 0.3),
  lit("bulb", "#ffd486", 40),
  lit("window", "#ffb950", 5.5),
  new THREE.MeshPhysicalMaterial({ name: "glass", color: "#fff4e0", transmission: 1, roughness: 0.03, ior: 1.02 }),
];

// Built standing along z, then turned upright at the end.
const parts = new Map();
const at = (x = 0, y = 0, z = 0) => new THREE.Matrix4().makeTranslation(x, y, z);
const about = (angle) => new THREE.Matrix4().makeRotationZ(angle);
const tipped = (angle) => new THREE.Matrix4().makeRotationX(angle);
const through = (...moves) => moves.reduce((made, move) => made.clone().multiply(move), new THREE.Matrix4());
const steps = (from, to, count) => Array.from({ length: count }, (_, i) => from + ((to - from) * i) / (count - 1));

function add(material, geometry, place, crease = 40) {
  let shape = geometry.index ? geometry.toNonIndexed() : geometry;
  if (place) shape.applyMatrix4(place);
  for (const name of Object.keys(shape.attributes)) if (name !== "position") shape.deleteAttribute(name);
  shape.computeVertexNormals();
  shape = toCreasedNormals(shape, THREE.MathUtils.degToRad(crease));
  if (!parts.has(material)) parts.set(material, []);
  parts.get(material).push(shape);
}

// A round part turned from its profile, `[radius, height]` from its foot up.
function turned(material, profile, place, { round = ROUND, crease = 35 } = {}) {
  const lathe = new THREE.LatheGeometry(profile.map(([radius, height]) => new THREE.Vector2(radius, height)), round);
  add(material, lathe.applyMatrix4(tipped(PI / 2)), place, crease);
}

const rod = (material, radius, height, place, round = 10) =>
  turned(material, [[0, 0], [radius, 0.004], [radius, height - 0.004], [0, height]], place, { round });
const ring = (material, radius, thick, height) =>
  add(material, new THREE.TorusGeometry(radius, thick, 10, ROUND), at(0, 0, height), 180);
const block = (material, size, place, bevel = 0.015) =>
  add(material, new RoundedBoxGeometry(...size, 2, bevel), place, 50);
const bent = (material, points, thick) =>
  add(material, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(points.map((p) => new THREE.Vector3(...p))), 24, thick, 8), null, 180);

const arch = (width, height, depth) => {
  const shape = new THREE.Shape().moveTo(-width / 2, 0).lineTo(width / 2, 0).lineTo(width / 2, height - width / 2);
  shape.absarc(0, height - width / 2, width / 2, 0, PI).closePath();
  return new THREE.ExtrudeGeometry(shape, { depth, bevelEnabled: false, curveSegments: 16 }).applyMatrix4(tipped(PI / 2));
};

const FOOT = 0.34;
const NECK = 4.25;
const radiusAt = (z) => 0.98 - 0.36 * ((z - FOOT) / (NECK - FOOT)) ** 0.8;

function wall() {
  turned("stone", [[0, 0], [1.18, 0], [1.18, 0.08], [1.14, 0.12], [1.1, 0.3], [1.04, FOOT], [0.9, FOOT]]);
  const joints = steps(FOOT, NECK, 7);
  for (let i = 0; i < 6; i++) {
    const [low, high] = [joints[i], joints[i + 1]];
    const face = steps(low + 0.025, high - 0.025, 8).map((z) => [radiusAt(z), z]);
    turned(i % 2 ? "cream" : "plum", [[radiusAt(low) - 0.03, low], ...face, [radiusAt(high) - 0.03, high]], null, { crease: 60 });
  }
}

// The gallery round the lamp room, on its brackets, with its rail.
function gallery() {
  turned("night", [[0.6, 0], [0.66, 0.04], [0.68, 0.12], [0.86, 0.3], [0.94, 0.33], [0.94, 0.42], [0.9, 0.45], [0.3, 0.45]], at(0, 0, NECK));
  const deck = NECK + 0.45;
  for (let i = 0; i < 12; i++) {
    block("brass", [0.03, 0.2, 0.05], through(about((TURN * i) / 12), at(0, -0.76, NECK + 0.17), tipped(-0.82)), 0.008);
  }
  for (let i = 0; i < 18; i++) {
    const angle = (TURN * i) / 18;
    rod("brass", 0.016, 0.36, at(0.87 * cos(angle), 0.87 * sin(angle), deck));
  }
  ring("brass", 0.87, 0.022, deck + 0.36);
  ring("brass", 0.87, 0.012, deck + 0.19);
  turned("night", [[0.55, 0], [0.55, 0.2], [0.58, 0.22], [0.58, 0.27], [0.3, 0.27]], at(0, 0, deck));
  return deck + 0.27;
}

function lampRoom(sill) {
  turned("glass", [[0.47, sill], [0.47, sill + 0.8]]);
  for (let i = 0; i < 8; i++) {
    const angle = (TURN * (i + 0.5)) / 8;
    rod("brass", 0.022, 0.8, at(0.49 * cos(angle), 0.49 * sin(angle), sill));
  }
  ring("brass", 0.49, 0.018, sill + 0.4);
  turned("bulb", [[0.02, 0.08], [0.13, 0.14], [0.2, 0.3], [0.22, 0.42], [0.18, 0.56], [0.1, 0.7], [0.02, 0.74]], at(0, 0, sill), { round: 36, crease: 180 });
  turned("copper", [[0.68, 0.8], [0.7, 0.83], [0.66, 0.88], [0.58, 0.95], [0.5, 1.08], [0.36, 1.26], [0.16, 1.42], [0.08, 1.5], [0.07, 1.6]], at(0, 0, sill), { crease: 50 });
  for (let i = 0; i < 12; i++) {
    const angle = (TURN * i) / 12;
    const seam = [[0.69, 0.865], [0.59, 0.955], [0.51, 1.085], [0.37, 1.265], [0.17, 1.425]];
    bent("copper", seam.map(([r, z]) => [r * cos(angle), r * sin(angle), sill + z]), 0.014);
  }
  turned("brass", [[0.02, 1.56], [0.09, 1.62], [0.12, 1.7], [0.09, 1.78], [0.02, 1.82], [0.012, 2.15], [0, 2.15]], at(0, 0, sill), { round: 24, crease: 60 });
}

// A lit window in the wall, `turn` round from the door's side, with its frame, its bars and its sill.
function lightAt(height, turn, width = 0.24, tall = 0.42) {
  const place = through(about(turn), at(0, -radiusAt(height + tall / 2) + 0.05, height), tipped(-0.09));
  add("brass", arch(width + 0.1, tall + 0.09, 0.09), through(place, at(0, 0, -0.045)), 30);
  add("window", arch(width, tall, 0.102), place, 30);
  block("night", [0.022, 0.02, tall * 0.96], through(place, at(0, -0.105, tall / 2)), 0.004);
  block("night", [width, 0.02, 0.022], through(place, at(0, -0.105, tall / 2)), 0.004);
  block("brass", [width + 0.16, 0.13, 0.035], through(place, at(0, -0.06, -0.06)), 0.01);
}

function door() {
  const place = through(about(-0.12), at(0, -1, 0.3));
  add("brass", arch(0.56, 0.86, 0.12), place, 30);
  add("oak", arch(0.44, 0.78, 0.14), place, 30);
  for (const x of [-0.11, 0, 0.11]) block("night", [0.008, 0.01, 0.66], through(place, at(x, -0.139, 0.34)), 0.002);
  turned("brass", [[0, 0], [0.03, 0.03], [0, 0.06]], through(place, at(0.15, -0.17, 0.34)), { round: 16, crease: 180 });
  for (let i = 0; i < 3; i++) block("stone", [0.72, 0.2, 0.1], through(about(-0.12), at(0, -1.2 - 0.17 * (2 - i), 0.05 + 0.1 * i)), 0.02);
}

export default function build() {
  wall();
  lampRoom(gallery());
  lightAt(1.5, 0.28);
  lightAt(2.75, -0.34);
  lightAt(3.55, 0.35, 0.2, 0.34);
  lightAt(2.35, 1.2);
  lightAt(1.3, -1);
  door();
  const model = new THREE.Group();
  model.name = "lighthouse";
  for (const material of MATERIALS) {
    const shape = mergeVertices(mergeGeometries(parts.get(material.name)), 1e-4).applyMatrix4(tipped(-PI / 2));
    const mesh = new THREE.Mesh(shape, material);
    mesh.name = material.name;
    model.add(mesh);
  }
  return model;
}
