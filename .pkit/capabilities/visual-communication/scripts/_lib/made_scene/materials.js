// What a saved model's file holds of its materials and their pictures.

import * as THREE from "three";
import { always, asJson, same, unheld } from "./settings.js";

const even = ({ x, y }) => Math.abs(x) === Math.abs(y);

// What the file holds of a material, each with whether it holds the value given.
const MATERIAL = {
  color: always, map: always, opacity: always, transparent: always, vertexColors: always,
  alphaTest: (_, material) => !material.transparent,
  side: (side) => side !== THREE.BackSide,
  roughness: always, roughnessMap: liesAsMetalness, metalness: always, metalnessMap: always,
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
  userData: asJson,
};

// What every material has that is no setting of its look.
const NO_LOOK = new Set(["uuid", "name", "type", "version", "defines"]);

// What the file holds of a picture, or three.js works out again, but for its colour space.
const PICTURE = {
  uuid: always, name: always, source: always, version: always, matrix: always,
  wrapS: always, wrapT: always, magFilter: always, minFilter: always,
  channel: always, offset: always, repeat: always, rotation: always,
  center: (_, { repeat, rotation }) => rotation === 0 && repeat.x === 1 && repeat.y === 1,
  flipY: (flipped, { image }) => !flipped || !image?.data,
  colorSpace: always, unpackAlignment: always,
  userData: (held) => Object.keys(held).every((key) => key === "mimeType"),
};
const PICTURE_KINDS = new Set([THREE.Texture, THREE.CanvasTexture, THREE.DataTexture]);

// The pictures glTF reads as sRGB. It reads every other as plain numbers.
const SRGB = new Set(["map", "emissiveMap", "sheenColorMap", "specularColorMap"]);

// The file holds roughness and metalness as one picture, which lies as the metalness does.
const LYING = ["channel", "offset", "repeat", "rotation", "wrapS", "wrapT", "magFilter", "minFilter"];
function liesAsMetalness(map, { metalnessMap }) {
  return !metalnessMap || LYING.every((key) => same(map[key], metalnessMap[key]));
}

// The kinds of material the file has, each made with nodes or without, by the mark three.js gives
// it, and what it is saved as.
const KINDS = [
  ["isMeshPhysicalNodeMaterial", THREE.MeshPhysicalNodeMaterial, THREE.MeshPhysicalMaterial],
  ["isMeshStandardNodeMaterial", THREE.MeshStandardNodeMaterial, THREE.MeshStandardMaterial],
  ["isMeshBasicNodeMaterial", THREE.MeshBasicNodeMaterial, THREE.MeshBasicMaterial],
  ["isMeshPhysicalMaterial", THREE.MeshPhysicalMaterial, THREE.MeshPhysicalMaterial],
  ["isMeshStandardMaterial", THREE.MeshStandardMaterial, THREE.MeshStandardMaterial],
  ["isMeshBasicMaterial", THREE.MeshBasicMaterial, THREE.MeshBasicMaterial],
].map(([mark, Kind, Saved]) => ({ mark, Kind, Saved }));
const kindOf = (material) => KINDS.find(({ mark }) => material[mark]);

// The material as the exporter reads it. One of a kind the file lacks becomes a standard one, with
// the settings the two share.
export function plain(material) {
  const kind = kindOf(material);
  if (kind) return kind.Kind === kind.Saved ? material : new kind.Saved().copy(material);
  const made = new THREE.MeshStandardMaterial({ name: material.name });
  const shared = settings(made).filter((key) => material[key] !== undefined);
  made.setValues(Object.fromEntries(shared.map((key) => [key, material[key]])));
  return made;
}

// What the file does not hold of `material`: its kind, each node that makes a part of its look in
// code, each setting that differs from the one its kind starts with, and each of a picture's.
export function materialLosses(material) {
  const kind = kindOf(material);
  const nodes = Object.keys(material).filter((key) => key.endsWith("Node") && material[key] != null);
  const first = kind ? new kind.Kind() : new THREE.MeshStandardMaterial();
  const keys = settings(kind ? material : first);
  const set = unheld(material, first, MATERIAL, keys);
  const pictures = keys
    .filter((key) => material[key]?.isTexture && !set.includes(key))
    .flatMap((key) => pictureLosses(key, material).map((part) => `${key}.${part}`));
  const other = kind ? [] : [`its kind \`${material.type}\``];
  return [...other, ...[...nodes, ...set, ...pictures].map((key) => `\`${key}\``)];
}

function pictureLosses(key, material) {
  const picture = material[key];
  const isKnown = PICTURE_KINDS.has(picture.constructor);
  const first = isKnown ? new picture.constructor() : new THREE.Texture();
  const lost = unheld(picture, first, PICTURE);
  if (!isKnown) lost.unshift("constructor");
  return holdsColours(key, material) ? lost : [...lost, "colorSpace"];
}

// Whether a reader takes the picture's numbers as three.js does. Saving roughness and metalness
// as one picture makes plain numbers of both, but not where they are one already.
function holdsColours(key, material) {
  const isSrgb = material[key].colorSpace === THREE.SRGBColorSpace;
  if (SRGB.has(key)) return isSrgb;
  const isMerged = ["roughnessMap", "metalnessMap"].includes(key) && material.roughnessMap !== material.metalnessMap;
  return !isSrgb || isMerged;
}

// The names of a material's settings. three.js keeps some under a name of its own that starts
// with `_`, and reads each by the name without it. A node is no setting.
function settings(material) {
  return Object.keys(material)
    .map((key) => key.replace(/^_/, ""))
    .filter((key) => !NO_LOOK.has(key) && !key.startsWith("is") && !key.endsWith("Node"));
}
