// Saves a model made in three.js as one glTF file (visual-communication DEC-101 point 3).

import * as THREE from "three";
import { GLTFExporter } from "three/addons/exporters/GLTFExporter.js";

// What a plain material keeps of one made in code.
const KEPT = [
  "side", "roughness", "metalness", "clearcoat", "clearcoatRoughness", "transmission", "ior",
  "thickness", "emissiveIntensity", "opacity", "transparent", "map", "normalMap", "roughnessMap",
  "metalnessMap", "emissiveMap", "aoMap", "vertexColors",
];

// The model as base64, and each material whose colour is made in code, and so lost.
export async function save() {
  const { default: build } = await import("/code.js");
  if (typeof build !== "function") throw new Error("the model's file exports no default function");
  const model = await build();
  if (!model?.isObject3D) throw new Error("the model's function returns no object of three.js");
  const lost = new Set();
  model.traverse((each) => {
    if (!each.isMesh) return;
    const many = Array.isArray(each.material);
    const held = [each.material].flat().map((material) => plain(material, each, lost));
    each.material = many ? held : held[0];
  });
  model.updateMatrixWorld(true);
  const data = await new GLTFExporter().parseAsync(model, { binary: true });
  return { data: await window.pkit.base64(data), lost: [...lost] };
}

function plain(material, mesh, lost) {
  if (material.colorNode || material.emissiveNode) {
    lost.add(material.name || `a material with no name on \`${mesh.name || "a mesh with no name"}\``);
  }
  if (!material.isNodeMaterial) return material;
  const made = new THREE.MeshPhysicalMaterial({ name: material.name });
  for (const key of KEPT) if (material[key] !== undefined) made[key] = material[key];
  if (material.color) made.color.copy(material.color);
  if (material.emissive) made.emissive.copy(material.emissive);
  return made;
}
