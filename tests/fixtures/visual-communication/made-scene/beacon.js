// A small beacon on a rock, the model the tests' 3D scene shows: a few plain shapes.

import * as THREE from "three";

export const pin = "three-187";

export default function build() {
  const beacon = new THREE.Group();
  const plain = (name, color, roughness) => new THREE.MeshStandardMaterial({ name, color, roughness });
  const add = (shape, material, height) => {
    const mesh = new THREE.Mesh(shape, material);
    mesh.position.y = height;
    beacon.add(mesh);
  };
  add(new THREE.CylinderGeometry(1.3, 1.6, 0.5, 24), plain("rock", "#6b6660", 0.9), 0.1);
  add(new THREE.CylinderGeometry(0.32, 0.5, 2.2, 24), plain("tower", "#f2efe8", 0.6), 1.45);
  add(new THREE.CylinderGeometry(0.4, 0.4, 0.4, 24), plain("lamp", "#f6d27a", 0.3), 2.75);
  add(new THREE.ConeGeometry(0.5, 0.4, 24), plain("roof", "#8a2f24", 0.5), 3.15);
  return beacon;
}
