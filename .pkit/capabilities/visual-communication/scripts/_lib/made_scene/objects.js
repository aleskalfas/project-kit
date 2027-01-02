// What a saved model may hold beside its materials: its objects and their shapes.

import * as THREE from "three";
import { always, asJson, unheld } from "./settings.js";

// The kinds of object a model is made of. A kind made from one of them, such as an instanced mesh,
// is another, since the file drops or changes what it adds.
const KINDS = new Set([THREE.Object3D, THREE.Group, THREE.Mesh]);

// What the file holds of an object, or three.js works out again.
const OBJECT = {
  uuid: always, name: always, parent: always, children: always,
  geometry: always, material: always,
  position: always, rotation: always, quaternion: always, scale: always, pivot: always,
  matrixAutoUpdate: (_, { matrix, pivot }) => !pivot && isPlacing(matrix),
  matrix: always, matrixWorld: always, matrixWorldNeedsUpdate: always,
  modelViewMatrix: always, normalMatrix: always,
  userData: asJson,
};

// And of a shape. Its groups count only where a mesh has several materials, which `unsaved` judges.
const SHAPE = {
  uuid: always, type: always, index: always, attributes: always, groups: always,
  boundingBox: always, boundingSphere: always, _transformed: always,
  userData: asJson,
};

export const named = (each) =>
  each.name ? `the \`${each.constructor.name}\` named \`${each.name}\`` : `a \`${each.constructor.name}\` with no name`;

// Why no file is saved of a model that holds `each`, or null.
export function unsaved(each) {
  if (!KINDS.has(each.constructor)) return "is no group and no mesh, and a model holds nothing else";
  if (!each.visible) return "is hidden, and the file would leave it out";
  return each.isMesh ? unsavedMesh(each) : null;
}

function unsavedMesh({ geometry, material }) {
  const attributes = Object.values(geometry.attributes);
  if (geometry.isInstancedBufferGeometry) return "has an instanced shape, which the file would hold once";
  if (Object.keys(geometry.morphAttributes).length) return "has morph targets, and a model stands still";
  if (attributes.some((one) => one.isFloat16BufferAttribute)) {
    return "has a shape in half floats, which the file would hold wrong";
  }
  const count = (geometry.index ?? geometry.attributes.position)?.count;
  if (!count) return "has an empty shape";
  if (![material].flat().every((one) => one?.isMaterial)) return "has no material";
  if (Array.isArray(material) && !isShared(geometry.groups, material, count)) {
    return "has several materials, and the groups of its shape do not give each one a part of it";
  }
  return null;
}

// Whether each group is a part of the shape with a material, and each material has a group.
function isShared(groups, materials, count) {
  const isPart = (one) => materials[one.materialIndex] && one.count > 0 && one.start + one.count <= count;
  const used = new Set(groups.map((one) => one.materialIndex));
  return groups.every(isPart) && materials.every((_, place) => used.has(place));
}

// What the file does not hold of an object, its materials aside.
export function objectLosses(each) {
  const lost = unheld(each, new each.constructor(), OBJECT);
  if (!each.isMesh) return lost;
  const first = new THREE.BufferGeometry();
  lost.push(...unheld(each.geometry, first, SHAPE, Object.keys(first)).map((key) => `geometry.${key}`));
  // A reader paints a shape's colours wherever the file holds some.
  const unused = each.geometry.attributes.color && [each.material].flat().some((one) => !one.vertexColors);
  return unused ? [...lost, "vertexColors: false"] : lost;
}

// Whether a matrix only moves, turns and scales, which is all the file's may do.
function isPlacing(matrix) {
  const [position, turn, scale] = [new THREE.Vector3(), new THREE.Quaternion(), new THREE.Vector3()];
  matrix.decompose(position, turn, scale);
  const { elements } = new THREE.Matrix4().compose(position, turn, scale);
  return matrix.elements.every((one, place) => Math.abs(one - elements[place]) <= 1e-6 * Math.max(1, Math.abs(one)));
}
