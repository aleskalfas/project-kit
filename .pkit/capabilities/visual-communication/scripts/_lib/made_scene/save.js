// Saves a model made in three.js as one glTF file (visual-communication DEC-101 point 3).

import * as THREE from "three";
import { GLTFExporter } from "three/addons/exporters/GLTFExporter.js";

const always = () => true;
const even = ({ x, y }) => Math.abs(x) === Math.abs(y);

// What the file holds of a material, each with whether it holds the value given. Anything else a
// material sets is named as lost, so a property a later three.js adds is never dropped in silence.
const HELD = {
  color: always, map: always, opacity: always, transparent: always, vertexColors: always,
  alphaTest: (_, material) => !material.transparent,
  side: (side) => side !== THREE.BackSide,
  roughness: always, roughnessMap: always, metalness: always, metalnessMap: always,
  normalMap: always, normalScale: even, bumpMap: always, bumpScale: always,
  aoMap: always, aoMapIntensity: always,
  emissive: always, emissiveMap: always, emissiveIntensity: always,
  clearcoat: always, clearcoatMap: always,
  clearcoatRoughness: always, clearcoatRoughnessMap: always,
  clearcoatNormalMap: always, clearcoatNormalScale: ({ x, y }) => x === y,
  sheen: (sheen) => sheen === 1, sheenColor: always, sheenColorMap: always,
  sheenRoughness: always, sheenRoughnessMap: always,
  iridescence: always, iridescenceMap: always, iridescenceIOR: always,
  iridescenceThicknessMinimum: always, iridescenceThicknessMaximum: always,
  iridescenceThicknessMap: always,
  anisotropy: always, anisotropyRotation: always, anisotropyMap: always,
  transmission: always, transmissionMap: always, thickness: always, thicknessMap: always,
  attenuationDistance: always, attenuationColor: always, ior: always, dispersion: always,
  specularIntensity: always, specularIntensityMap: always,
  specularColor: always, specularColorMap: always,
};

// What every material has that is no setting of its look.
const NO_LOOK = new Set(["uuid", "name", "type", "version", "defines", "userData"]);

// The model as base64, and each material the file does not hold whole, with what it loses.
export async function save() {
  const { default: build } = await import("/code.js");
  if (typeof build !== "function") throw new Error("the model's file exports no default function");
  const model = await build();
  if (!model?.isObject3D) throw new Error("the model's function returns no object of three.js");
  const lost = [];
  const saved = new Map();
  const kept = (material, mesh) => {
    if (!saved.has(material)) {
      saved.set(material, plain(material));
      const parts = losses(material, saved.get(material));
      const unnamed = `a material with no name on \`${mesh.name || "a mesh with no name"}\``;
      if (parts.length) lost.push({ material: material.name || unnamed, parts });
    }
    return saved.get(material);
  };
  model.traverse((each) => {
    if (!each.isMesh) return;
    const many = Array.isArray(each.material);
    each.material = many ? each.material.map((one) => kept(one, each)) : kept(each.material, each);
  });
  model.updateMatrixWorld(true);
  const data = await new GLTFExporter().parseAsync(model, { binary: true });
  return { data: await window.pkit.base64(data), lost };
}

// Whether the file has a material of its kind: three.js's standard one, its physical one or its
// unlit one, each also made with nodes.
const isStandard = (one) => one.isMeshStandardMaterial || one.isMeshStandardNodeMaterial;
const isUnlit = (one) => one.isMeshBasicMaterial || one.isMeshBasicNodeMaterial;

// The material as the exporter reads it. One of a kind the file lacks becomes a standard one, with
// the settings the two share.
function plain(material) {
  if (material.isMeshStandardMaterial || material.isMeshBasicMaterial) return material;
  if (material.isMeshPhysicalNodeMaterial) return new THREE.MeshPhysicalMaterial().copy(material);
  if (material.isMeshStandardNodeMaterial) return new THREE.MeshStandardMaterial().copy(material);
  if (material.isMeshBasicNodeMaterial) return new THREE.MeshBasicMaterial().copy(material);
  const made = new THREE.MeshStandardMaterial({ name: material.name });
  const shared = settings(made).filter((key) => material[key] !== undefined);
  made.setValues(Object.fromEntries(shared.map((key) => [key, material[key]])));
  return made;
}

// What the file does not hold of `material`: its kind, each node that makes a part of its look in
// code, and each setting that differs from the one `made`'s kind starts with.
function losses(material, made) {
  const kind = isStandard(material) || isUnlit(material) ? [] : [`its kind \`${material.type}\``];
  const nodes = Object.keys(material).filter((key) => key.endsWith("Node") && material[key] != null);
  const first = new made.constructor();
  const set = settings(first).filter((key) => {
    const value = material[key];
    if (value === undefined || same(value, first[key])) return false;
    return !HELD[key]?.(value, material);
  });
  return [...kind, ...[...nodes, ...set].map((key) => `\`${key}\``)];
}

// The names of a material's settings. three.js keeps some under a name of its own that starts
// with `_`, and reads each by the name without it. A node is no setting.
function settings(material) {
  return Object.keys(material)
    .map((key) => key.replace(/^_/, ""))
    .filter((key) => !NO_LOOK.has(key) && !key.startsWith("is") && !key.endsWith("Node"));
}

const same = (one, other) => one === other || Boolean(one?.equals && other?.equals && one.equals(other));
