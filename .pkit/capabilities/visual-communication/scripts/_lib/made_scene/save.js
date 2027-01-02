// Saves a model made in three.js as one glTF file (visual-communication DEC-101 point 3).

import { GLTFExporter } from "three/addons/exporters/GLTFExporter.js";
import { materialLosses, plain } from "./materials.js";
import { named, objectLosses, unsaved } from "./objects.js";

// The model as base64, and each thing the file does not hold whole, with what it loses. Or why no
// file is saved of it, `refused`.
export async function save() {
  const { default: build } = await import("/code.js");
  if (typeof build !== "function") throw new Error("the model's file exports no default function");
  const model = await build();
  if (!model?.isObject3D) throw new Error("the model's function returns no object of three.js");
  const objects = [];
  model.traverse((each) => objects.push(each));
  const refused = objects.flatMap((each) => unsaved(each) ? [`${named(each)} ${unsaved(each)}`] : []);
  if (refused.length) return { refused };
  const lost = [];
  const note = (thing, parts) => parts.length && lost.push({ thing, parts });
  const saved = new Map();
  const kept = (material, mesh) => {
    if (!saved.has(material)) {
      saved.set(material, plain(material));
      const thing = material.name ? `the material \`${material.name}\`` : `a material with no name on ${named(mesh)}`;
      note(thing, materialLosses(material));
    }
    return saved.get(material);
  };
  for (const each of objects) {
    note(named(each), objectLosses(each).map((part) => `\`${part}\``));
    if (!each.isMesh) continue;
    const many = Array.isArray(each.material);
    each.material = many ? each.material.map((one) => kept(one, each)) : kept(each.material, each);
  }
  model.updateMatrixWorld(true);
  const data = await new GLTFExporter().parseAsync(model, { binary: true });
  return { data: await window.pkit.base64(data), lost };
}
