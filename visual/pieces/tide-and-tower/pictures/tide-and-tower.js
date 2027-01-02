// The first screen of "Tide and Tower": a lighthouse on its rock in a shallow night sea, seen from
// above as a player sees the board, and the title's letters standing in the water before it.
//
// The world is z up, and lies on the page by `onPage`: a place on the water is named by the page's
// own px, so what stands here can be set against the words the page lays over it. One unit is
// `UNIT` px of the page at each size, so waves and foam keep their grain on a phone.

import * as THREE from "three/webgpu";
import * as T from "three/tsl";
import { mergeGeometries, toCreasedNormals } from "three/addons/utils/BufferGeometryUtils.js";

export const pin = "three-187";

const { PI, abs, atan2, cos, exp, floor, hypot, max, min, sin, tan } = Math;
const rad = THREE.MathUtils.degToRad;

// How steeply the camera looks down.
const LOOK = rad(47);
const UP = sin(LOOK);
const AWAY = cos(LOOK);

// Colours no role of the brand stands for.
const SAND = "#e6c590";
const FOAM = "#e3ebf6";
const ROCK = ["#1f1733", "#4b3458", "#7d5c74", "#a88794"];
const SKY = ["#6a4468", "#8a7ac0", "#5a6cc0"];
const SUNLIGHT = "#ffdcc0";
const LAMPLIGHT = "#ffc069";

// What stands where, in px of the page. A word's `at` is where its baseline starts, `em` the size
// of its type, `top` how far their faces stand over the water, and `lean` tips them, so the
// near edge goes under. `shallows` raise or sink the sea's floor round a place, by `deep`.
const CAPITAL = 0.75; // how tall a capital of the title's face stands, as a share of its size
const DESKTOP = {
  unit: 100,
  isle: { at: [1000, 446], wide: 1.95, high: 0.85, trim: [52, 120] },
  tower: 0.77,
  words: [
    { at: [54, 372], em: 261, top: -0.14, thick: 0.3, bevel: 0.03, lean: 0.17 },
    { at: [285, 664], em: 101, top: 0.18, thick: 0.3, bevel: 0.02, gold: true },
    { at: [500, 668], em: 261, top: 0.42, thick: 0.55, bevel: 0.035 },
  ],
  ships: [[1362, 806, 0.5, 0.75], [1205, 888, 0.56, 0.6], [1010, 985, 0.62, 0.5], [1660, 690, 0.46, 0.8], [1850, 905, 0.55, 0.7], [-330, 900, 0.55, 0.45]],
  shallows: [[330, 800, 5, 1.4, 0.5], [330, 1200, 4.5, 3.2, 0.5], [300, 330, 4.5, 2.2, 0.45], [900, 640, 5, 1.2, 0.3], [740, 330, 2.1, 1.5, -0.16], [800, 590, 3.4, 1.2, 0.2], [1330, 610, 1.3, 1, 0.3], [965, 770, 0.6, 0.7, 0.1], [1295, 955, 0.9, 0.9, 0.14], [2000, 300, 3, 3, -0.25]],
  shelf: 2.8,
  beam: { turn: 207, pitch: 33, long: 10 },
  panes: [[1370, 270, 3.2, 4.4], [1180, 1230, 3.6, 5]],
};
const PHONE = {
  unit: 50,
  isle: { at: [292, 322], wide: 2.1, high: 1, trim: null },
  tower: 0.93,
  words: [
    { at: [15, 270], em: 104, top: -0.17, thick: 0.3, bevel: 0.03, lean: 0.23 },
    { at: [24, 346], em: 52, top: 0.18, thick: 0.28, bevel: 0.02, gold: true },
    { at: [17, 470], em: 108, top: 0.4, thick: 0.52, bevel: 0.032 },
  ],
  ships: [[322, 748, 0.6, 0.72], [212, 806, 0.64, 0.6], [88, 874, 0.7, 0.5], [520, 690, 0.6, 0.75], [-150, 800, 0.7, 0.5]],
  shallows: [[100, 260, 4, 3.2, 0.45], [200, 560, 6, 2.6, 0.4], [190, 1030, 6, 4, 0.5]],
  shelf: 3,
  beam: { turn: 163, pitch: 30, long: 6.5 },
  panes: [[330, 200, 3.2, 4.4], [280, 1380, 3.6, 5.2]],
};

export default async function build({ frame, overhang, title, colour, model }) {
  const set = frame.width < 700 ? PHONE : DESKTOP;
  const wide = frame.width / set.unit;
  const high = frame.height / set.unit;
  const beside = overhang / set.unit;
  // The place whose picture falls on the page at `x`, `y`, standing `z` over the water.
  const onPage = (x, y, z = 0) => new THREE.Vector3(x / set.unit - wide / 2, -(y / set.unit + z * AWAY) / UP, z);

  const sea = { from: -wide / 2 - beside - 0.6, near: -high / UP - 2.5, cellX: 0.02, cellY: 0.023 };
  sea.across = Math.ceil((wide + 2 * beside + 1.2) / sea.cellX);
  sea.down = Math.ceil((1.6 - sea.near) / sea.cellY);

  const look = looks(colour);
  const scene = new THREE.Scene();
  const show = (geometry, material) => scene.add(new THREE.Mesh(geometry, material));

  const centre = onPage(...set.isle.at);
  const rock = island(centre, set, set.unit);
  show(rock, look.rock(centre));
  // What the water laps at: each thing's triangles, and how far up the page its foam is hidden.
  const wet = [{ geometry: rock }];

  const tower = dressed(await model("shared/lighthouse/lighthouse.glb", { cream: "text-primary", plum: "family.red.fill" }), look);
  stand(tower, new THREE.Vector3(centre.x, centre.y, set.isle.high - 0.02), set.tower, 0);
  scene.add(tower);
  const lamp = new THREE.Vector3(centre.x, centre.y, set.isle.high - 0.02 + 5.39 * set.tower);

  for (const [x, y, size, turn] of set.ships) {
    const ship = dressed(await model("shared/ship/ship.glb", { flag: "accent" }), look);
    stand(ship, onPage(x, y), size, PI + turn);
    // Its shadow would fall on the floor far below, and look like a thing of its own.
    ship.traverse((each) => { each.visibleToShadowRays = false; });
    scene.add(ship);
    ship.updateMatrixWorld(true);
    const hull = ship.getObjectByName("hull");
    wet.push({ geometry: hull.geometry.clone().applyMatrix4(hull.matrixWorld) });
  }

  if (title) {
    const words = wordsOf(title);
    const typeSize = tallest(words[0][0]) / CAPITAL;
    for (const [i, letters] of words.entries()) {
      const word = set.words[i];
      const { geometry, sinks } = carved(letters, { ...word, size: word.em / typeSize / set.unit }, onPage);
      show(geometry, word.gold ? look.gold : look.letter);
      wet.push({ geometry, sinks });
    }
  }

  const { floorOf, surface, foam } = water(sea, set, centre, onPage, wet);
  show(floorOf, look.floor);
  show(surface, look.water);
  show(foam, look.foam);

  // What light passes through: none of these casts a shadow.
  const clear = new Set([look.water, look.foam]);
  scene.traverse((each) => {
    if (each.isMesh && (clear.has(each.material) || ["glass", "bulb"].includes(each.material.name))) each.visibleToShadowRays = false;
  });

  const beam = aimed(set.beam);
  lights(scene, { lamp, beam, middle: new THREE.Vector3(0, -6, 0), panes: set.panes, onPage });

  const camera = new THREE.OrthographicCamera(-wide / 2, wide / 2, high / 2, -high / 2, 0.1, 90);
  const middle = onPage(frame.width / 2, frame.height / 2);
  camera.up.set(0, 0, 1);
  camera.position.copy(middle).add(new THREE.Vector3(0, -AWAY, UP).multiplyScalar(40));
  camera.lookAt(middle);

  const shining = { lamp, beam, long: set.beam.long, wide, high, beside };
  return { scene, camera, exposure: 1.3, contrast: 1.35, saturation: 1.13, finish: (seen) => graded(shone(seen, shining)) };
}

// ---- Chance that repeats, and noise made of it

function chance(seed) {
  let state = seed + 1;
  return () => {
    state = (state + 0x6d2b79f5) | 0;
    let mixed = Math.imul(state ^ (state >>> 15), 1 | state);
    mixed = (mixed + Math.imul(mixed ^ (mixed >>> 7), 61 | mixed)) ^ mixed;
    return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296;
  };
}

const slopes = new Map();
function perlin(x, y, seed = 0) {
  if (!slopes.has(seed)) {
    const next = chance(seed * 7919 + 17);
    slopes.set(seed, Float32Array.from({ length: 65536 }, () => next() * 2 * PI));
  }
  const held = slopes.get(seed);
  const [left, low] = [floor(x), floor(y)];
  const [u, v] = [x - left, y - low];
  const ease = (t) => t * t * t * (t * (t * 6 - 15) + 10);
  const pull = (i, j) => {
    const angle = held[((left + i) & 255) * 256 + ((low + j) & 255)];
    return cos(angle) * (u - i) + sin(angle) * (v - j);
  };
  const [a, b] = [ease(u), ease(v)];
  return 1.5 * ((pull(0, 0) * (1 - a) + pull(1, 0) * a) * (1 - b) + (pull(0, 1) * (1 - a) + pull(1, 1) * a) * b);
}

function rough(x, y, octaves, seed = 0) {
  let sum = 0;
  for (let i = 0; i < octaves; i++) sum += perlin(x * 2 ** i, y * 2 ** i, seed + i) / 2 ** i;
  return sum;
}

function ease(from, to, x) {
  const t = min(1, max(0, (x - from) / (to - from)));
  return t * t * (3 - 2 * t);
}

// ---- Materials, worked out at each point

function looks(colour) {
  const at = T.positionWorld;
  const facing = T.normalGeometry;
  const paint = (name) => {
    const made = name instanceof THREE.Color ? name : new THREE.Color(name);
    return T.vec3(made.r, made.g, made.b);
  };
  // Noise from 0 to 1.
  const grain = (point, scale, detail, keep = 0.55) => {
    const octaves = detail + 1;
    let whole = 0;
    for (let i = 0; i < octaves; i++) whole += keep ** i;
    return T.mx_fractal_noise_float(point.mul(scale), octaves, 2, keep, 1 / whole).mul(0.5).add(0.5);
  };
  const ramp = (where, stops) =>
    stops.slice(1).reduce((made, [to, shade], i) => {
      const from = stops[i][0];
      return T.mix(made, paint(shade), T.clamp(where.sub(from).div(to - from), 0, 1));
    }, paint(stops[0][1]));
  const bumped = (height, point, strength, step = 0.006) => {
    const here = height(point);
    const slope = T.vec3(
      height(point.add(T.vec3(step, 0, 0))).sub(here),
      height(point.add(T.vec3(0, step, 0))).sub(here),
      height(point.add(T.vec3(0, 0, step))).sub(here),
    ).div(step).mul(strength);
    return T.transformNormalToView(facing.sub(slope.sub(facing.mul(T.dot(facing, slope)))).normalize());
  };
  const made = (more) => new THREE.MeshPhysicalNodeMaterial({ side: THREE.DoubleSide, ...more });

  const painted = (shade, { roughness = 0.42, clearcoat = 0.25, uneven = 0.12, ...more } = {}) => {
    const material = made({ roughness, clearcoat, clearcoatRoughness: 0.2, ...more });
    const base = paint(shade);
    const patch = grain(at.mul(T.vec3(3, 3, 0.6)), 5, 5);
    material.colorNode = T.mix(base.mul(1 - uneven * 2.2), T.min(base.mul(1 + uneven), 1), patch);
    material.normalNode = bumped((point) => grain(point.mul(T.vec3(2, 2, 0.25)), 30, 3), at, 0.0025);
    return material;
  };
  const wooden = (dark, middle, light, scale) => {
    const material = made({ roughness: 0.36, clearcoat: 0.3, clearcoatRoughness: 0.22 });
    const rings = grain(at.mul(T.vec3(0.35, 3.2, 1.2).mul(scale)), 1.1, 6, 0.6);
    const fibre = grain(at.mul(T.vec3(0.8, 42, 8).mul(scale)), 3, 4, 0.7);
    material.colorNode = ramp(rings.mul(0.85).add(fibre.mul(0.22)), [[0.3, dark], [0.52, middle], [0.78, light]]);
    return material;
  };

  const cream = colour("text-primary");
  const deep = colour("background");
  const blue = colour("family.blue.fill");
  const teal = colour("family.green.line");
  const between = (one, other, share) => one.clone().lerp(other, share);

  const letter = painted(cream, { uneven: 0.05, emissive: new THREE.Color("#ffdcae"), emissiveIntensity: 0.18 });
  // What lies under the surface takes the water's colour, the more the deeper it lies.
  const sunk = T.smoothstep(0.02, 0.17, at.z.negate()).mul(0.8);
  const drowned = T.vec3(0.06, 0.3, 0.8);
  letter.colorNode = letter.colorNode.mul(T.mix(T.vec3(1), drowned, sunk));
  letter.emissiveNode = paint("#ffdcae").mul(0.18).mul(T.mix(T.vec3(1), drowned, sunk));
  const gold = painted(colour("accent"), { uneven: 0.08, emissive: new THREE.Color("#ff9a2a"), emissiveIntensity: 0.1 });

  // The sea's floor: shelves of colour, sand by the rock, and the brand's night where it is deepest.
  const floor = made({ roughness: 0.36, clearcoat: 0.25, clearcoatRoughness: 0.25 });
  const depth = T.uv().x.add(grain(at.mul(T.vec3(1, 3, 1)), 9, 5, 0.7).sub(0.5).mul(0.05));
  floor.colorNode = ramp(depth, [
    [0, SAND], [0.1, "#e0bd88"], [0.17, between(teal, new THREE.Color(SAND), 0.45)], [0.33, teal],
    [0.5, between(teal, blue, 0.55)], [0.67, blue], [0.84, between(blue, deep, 0.6)], [1, deep],
  ]).mul(T.vec3(0.72, 0.9, 1)).add(paint("#1a49b4").mul(T.uv().x.mul(0.07)));

  const surface = made({
    color: new THREE.Color(0.9, 0.97, 1), transmission: 1, roughness: 0, ior: 1.25, specularIntensity: 0,
    clearcoat: 1, clearcoatRoughness: 0.14, thickness: 1, attenuationDistance: Infinity,
  });

  // Foam: thick against what it laps at, then a lace that opens and thins as it drifts off.
  const foam = made({ color: new THREE.Color(FOAM), roughness: 0.6, transparent: true });
  const swirl = T.vec2(grain(at, 2.3, 2), grain(at.add(17), 2.3, 2)).sub(0.5).mul(0.5);
  const drift = at.mul(T.vec3(1, 0.8, 1)).xy.add(swirl);
  const threads = T.max(T.float(1).sub(walls(drift.mul(3.6)).mul(3.6)), T.float(0.8).sub(walls(drift.mul(8).add(7)).mul(2.6)));
  const torn = grain(at, 9, 4, 0.6).sub(0.5);
  foam.opacityNode = T.smoothstep(0.14, 0.66, T.uv().y.mul(1.15).add(threads.sub(1).mul(0.34)).add(torn.mul(0.4))).mul(0.94);

  return {
    letter,
    gold,
    floor,
    water: surface,
    foam,
    rock: (centre) => {
      const material = made({ roughness: 0.55 });
      const point = at.sub(T.vec3(centre.x, centre.y, 0));
      material.colorNode = ramp(facing.z.mul(0.6).add(grain(point, 4, 6, 0.65).mul(0.5)), [[0.2, ROCK[0]], [0.55, ROCK[1]], [0.78, ROCK[2]], [0.95, ROCK[3]]]);
      material.normalNode = bumped((p) => grain(p, 14, 7, 0.7), point, 0.02);
      return material;
    },
    // The materials of a model, by their names: its paints and woods take a grain.
    dress: { cream: (c) => painted(c, { uneven: 0.05 }), plum: painted, night: painted, flag: painted,
      stone: (c) => painted(c, { roughness: 0.6, clearcoat: 0 }),
      oak: () => wooden("#7b4430", "#b06d42", "#d69a5e", 1.4), hull: () => wooden("#4c241f", "#7c3f2c", "#a8623c", 3) },
  };
}

// How far a point lies from the walls between scattered cells, which draws a lace.
function walls(point) {
  const scatter = (p) => T.fract(T.sin(T.vec2(T.dot(p, T.vec2(127.1, 311.7)), T.dot(p, T.vec2(269.5, 183.3)))).mul(43758.5453));
  const cell = T.floor(point);
  const inside = T.fract(point);
  const seed = (offset) => offset.add(scatter(cell.add(offset))).sub(inside);
  let nearest = T.float(9);
  let toNearest = T.vec2(0);
  let home = T.vec2(0);
  for (let j = -1; j < 2; j++) {
    for (let i = -1; i < 2; i++) {
      const offset = T.vec2(i, j);
      const to = seed(offset);
      const far = T.dot(to, to);
      const closer = far.lessThan(nearest);
      nearest = closer.select(far, nearest);
      toNearest = closer.select(to, toNearest);
      home = closer.select(offset, home);
    }
  }
  [toNearest, home] = [toNearest.toVar(), home.toVar()];
  let wall = T.float(9);
  for (let j = -2; j < 3; j++) {
    for (let i = -2; i < 3; i++) {
      const to = seed(home.add(T.vec2(i, j)));
      const apart = to.sub(toNearest);
      const size = T.dot(apart, apart);
      const halfway = T.dot(toNearest.add(to).mul(0.5), apart.div(T.sqrt(T.max(size, 1e-8))));
      wall = T.min(wall, size.lessThan(1e-4).select(T.float(9), halfway));
    }
  }
  return wall;
}

function dressed(made, look) {
  made.traverse((each) => {
    const dress = each.isMesh && look.dress[each.material.name];
    if (dress) each.material = dress(each.material.color);
  });
  return made;
}

// Stands a model, which is y up, on a place of this world.
function stand(made, place, size, turn) {
  made.matrixAutoUpdate = false;
  made.matrix = new THREE.Matrix4().makeTranslation(place.x, place.y, place.z)
    .multiply(new THREE.Matrix4().makeRotationZ(turn))
    .multiply(new THREE.Matrix4().makeRotationX(PI / 2))
    .multiply(new THREE.Matrix4().makeScale(size, size, size));
}

// ---- The title

// The title's letters, a list for each of its words.
function wordsOf({ text, letters }) {
  const left = letters.filter(({ said }) => said.trim());
  return text.split(/\s+/).map((word) => {
    const held = [];
    for (let said = ""; said.length < word.length; said += held.at(-1).said) held.push(left.shift());
    return held;
  });
}

// How tall a letter stands over its baseline, in px.
function tallest({ outline }) {
  return max(...outline.flatMap(([, ...points]) => points.filter((_, i) => i % 2)));
}

// A word cut from blocks that lie in the water, its faces up. Each block is drawn longer up the
// page than it is, so that from where the camera stands its face has the letter's own proportions.
function carved(letters, { at, size, top, thick, bevel, lean = 0 }, onPage) {
  const start = letters[0].x;
  const blocks = letters.map((letter) => {
    const shapes = letter.shapes();
    const block = new THREE.ExtrudeGeometry(shapes, {
      depth: thick / size, bevelEnabled: true, bevelSize: bevel / size, bevelThickness: bevel / size,
      bevelOffset: (-bevel * 0.6) / size, bevelSegments: 5, curveSegments: 16,
    });
    return block.translate(letter.x - start, 0, -thick / size / 2);
  });
  let geometry = mergeGeometries(blocks.map(bare));
  const place = onPage(...at, top);
  const stretch = 1 / UP / (cos(lean) + (sin(lean) * AWAY) / UP);
  geometry.applyMatrix4(
    new THREE.Matrix4().makeTranslation(place.x, place.y, top - thick / 2 - bevel)
      .multiply(new THREE.Matrix4().makeRotationX(lean))
      .multiply(new THREE.Matrix4().makeScale(size, size * stretch, size)),
  );
  geometry.computeVertexNormals();
  geometry = toCreasedNormals(geometry, rad(30));
  return { geometry, sinks: lean ? place.y - top / tan(lean) : null };
}

function bare(geometry) {
  const plain = geometry.index ? geometry.toNonIndexed() : geometry;
  for (const name of Object.keys(plain.attributes)) if (name !== "position") plain.deleteAttribute(name);
  return plain;
}

// ---- The rock and the sea

// A sheet of points, `across` by `down`, without the cells `keep` leaves out.
function sheet(across, down, points, keep) {
  const corners = [];
  for (let j = 0; j < down - 1; j++) {
    for (let i = 0; i < across - 1; i++) {
      const a = j * across + i;
      const cell = [a, a + 1, a + across + 1, a + across];
      if (!keep || keep(cell)) corners.push(cell[0], cell[1], cell[2], cell[0], cell[2], cell[3]);
    }
  }
  const made = new THREE.BufferGeometry();
  made.setAttribute("position", new THREE.BufferAttribute(points, 3));
  made.setIndex(new THREE.BufferAttribute(Uint32Array.from(corners), 1));
  made.computeVertexNormals();
  return made;
}

// The rock: cliffs that break off in steps, round a flat top for the tower.
function island(centre, { isle }, unit, seed = 3, points = 420) {
  const held = new Float32Array(points * points * 3);
  for (let j = 0; j < points; j++) {
    for (let i = 0; i < points; i++) {
      const [x, y] = [-1.5 + (3 * i) / (points - 1), -1.5 + (3 * j) / (points - 1)];
      const out = hypot(x, y);
      const round = atan2(y, x);
      const inland = 1 + 0.2 * perlin(cos(round) * 1.7 + 9, sin(round) * 1.7 + 5, seed) + 0.1 * rough(x * 3, y * 3, 3, seed + 1) - out;
      const broken = rough(x * 2.2 + 4, y * 2.2, 2, seed + 3) + perlin(x * 5, y * 5, seed + 8) * 0.35;
      const stepped = floor(broken * 4) / 4 + ease(0.55, 1, broken * 4 - floor(broken * 4)) / 4;
      let z = ease(-0.05, 0.34, inland) * 0.95 + stepped * 0.3 * ease(-0.05, 0.2, inland) * ease(0.1, 0.55, out);
      z += 0.06 * rough(x * 8, y * 8, 4, seed + 5) + 0.05 * abs(perlin(x * 4.5 + y, y * 4.5, seed + 11));
      const flat = 1 - ease(0.56, 0.72, out);
      z = (inland < 0 ? max(inland * 6, -2) : z * (1 - flat) + flat) * isle.high;
      if (isle.trim) {
        const down = -y * isle.wide * UP * unit;
        z = min(z, 1.1 - 1.15 * ease(...isle.trim, down) + 0.25 * z);
      }
      held.set([x * isle.wide + centre.x, y * isle.wide + centre.y, z], (j * points + i) * 3);
    }
  }
  return sheet(points, points, held, (cell) => max(...cell.map((corner) => held[corner * 3 + 2])) > -1.3);
}

// The sea's floor in shelves, the water over it, and the sheet the foam lies in. Each point of the
// floor and of the foam holds its depth, from 0 to 1, and how much foam gathers there, as its uv.
function water(sea, set, centre, onPage, wet) {
  const { across, down, from, near, cellX, cellY } = sea;
  const count = across * down;
  const off = distances(lapped(sea, wet), across, down).map((cells) => cells * cellX);
  const low = new Float32Array(count * 3);
  const upper = new Float32Array(count * 3);
  const held = new Float32Array(count * 2);
  const shallows = set.shallows.map(([x, y, ...rest]) => [...onPage(x, y).toArray().slice(0, 2), ...rest]);
  const shore = set.isle.wide * 1.077;
  for (let j = 0; j < down; j++) {
    for (let i = 0; i < across; i++) {
      const k = j * across + i;
      const [x, y] = [from + i * cellX, near + j * cellY];
      const out = hypot(x - centre.x, y - centre.y) / shore - 1;
      let deep = min(out / set.shelf, 9) + 0.3 * rough(x * 0.2, y * 0.2, 3, 40) * ease(0, 1.2, out * 1.5) + 0.09;
      for (const [a, b, wide, high, more] of shallows) deep += more * exp(-(((x - a) / wide) ** 2) - ((y - b) / high) ** 2);
      deep = min(0.999, max(0, deep)) * 7;
      const shelf = min(6, max(0, floor(deep) + ease(0, 0.13, deep - floor(deep)) - 1)) / 6;
      low.set([x, y, -0.26 - shelf * 0.85], k * 3);
      const swell = 0.016 * sin(x * 3.1 + y * 4.3 + 2.2 * perlin(x * 0.5, y * 0.5, 70)) + 0.022 * rough(x * 1.5, y * 2.1, 3, 71);
      const lap = 0.02 * exp(-off[k] * 2.2) * cos(off[k] * 17 + 1.5 * perlin(x, y, 77));
      upper.set([x, y, -0.035 + (swell + lap + 0.008 * perlin(x * 6, y * 8, 74)) * 0.75], k * 3);
      const ring = 0.2 * exp(-(((off[k] - 0.42 - 0.1 * perlin(x * 1.5, y * 1.5, 80)) / 0.06) ** 2));
      held.set([shelf, exp(-off[k] * 6) * 1.2 + ring], k * 2);
    }
  }
  const told = (geometry) => geometry.setAttribute("uv", new THREE.BufferAttribute(held, 2));
  return {
    floorOf: told(sheet(across, down, low)),
    surface: sheet(across, down, upper),
    foam: told(sheet(across, down, upper.map((v, i) => (i % 3 === 2 ? v + 0.004 : v)), (cell) => min(...cell.map((c) => off[c])) < 0.8)),
  };
}

// Which cells of the sea something stands in, 1 or 0.
function lapped({ across, down, from, near, cellX, cellY }, wet) {
  const canvas = new OffscreenCanvas(across, down);
  const pen = canvas.getContext("2d", { willReadFrequently: true });
  const mask = new Uint8Array(across * down);
  for (const { geometry, sinks } of wet) {
    pen.fillStyle = "#000";
    pen.fillRect(0, 0, across, down);
    pen.fillStyle = "#fff";
    pen.beginPath();
    const points = geometry.attributes.position;
    const index = geometry.index;
    const count = index ? index.count : points.count;
    for (let i = 0; i < count; i += 3) {
      const corners = [0, 1, 2].map((k) => (index ? index.getX(i + k) : i + k));
      if (max(...corners.map((c) => points.getZ(c))) < -0.08) continue;
      corners.forEach((c, k) => pen[k ? "lineTo" : "moveTo"]((points.getX(c) - from) / cellX, (points.getY(c) - near) / cellY));
      pen.closePath();
      if (i % 3000 === 0) {
        pen.fill();
        pen.beginPath();
      }
    }
    pen.fill();
    const { data } = pen.getImageData(0, 0, across, down);
    for (let i = 0; i < mask.length; i++) {
      const y = near + floor(i / across) * cellY;
      if (data[i * 4] > 127 && (sinks == null || y > sinks)) mask[i] = 1;
    }
  }
  return mask;
}

// How many cells each cell lies from the nearest that `mask` marks (Felzenszwalb and Huttenlocher,
// "Distance Transforms of Sampled Functions").
function distances(mask, across, down) {
  const FAR = 1e9;
  const field = Float64Array.from(mask, (v) => (v ? 0 : FAR));
  const longest = max(across, down);
  const at = new Int32Array(longest);
  const edge = new Float64Array(longest + 1);
  const line = (start, step, count) => {
    const held = Float64Array.from({ length: count }, (_, i) => field[start + i * step]);
    let k = 0;
    at[0] = 0;
    edge[0] = -FAR;
    edge[1] = FAR;
    for (let q = 1; q < count; q++) {
      let meet;
      do {
        const r = at[k];
        meet = (held[q] + q * q - held[r] - r * r) / (2 * q - 2 * r);
      } while (meet <= edge[k] && --k > -1);
      k++;
      at[k] = q;
      edge[k] = meet;
      edge[k + 1] = FAR;
    }
    k = 0;
    for (let q = 0; q < count; q++) {
      while (edge[k + 1] < q) k++;
      field[start + q * step] = (q - at[k]) ** 2 + held[at[k]];
    }
  };
  for (let x = 0; x < across; x++) line(x, across, down);
  for (let y = 0; y < down; y++) line(y * across, 1, across);
  return Float32Array.from(field, Math.sqrt);
}

// ---- Light

// The way the lamp shines.
function aimed({ turn, pitch }) {
  return new THREE.Vector3(cos(rad(turn)) * cos(rad(pitch)), sin(rad(turn)) * cos(rad(pitch)), -sin(rad(pitch)));
}

// A low sun from the upper left, the lamp's beam and its glow, two soft windows of sky the water
// shows at the right, and the dusk all round.
function lights(scene, { lamp, beam, middle, panes, onPage }) {
  const far = 60;
  const way = new THREE.Vector3(0.75, -0.6, -0.95).normalize();
  const sun = new THREE.SpotLight(SUNLIGHT, 3.3 * far * far, 0, rad(18), 0, 2);
  sun.radius = far * tan(rad(2.5));
  sun.position.copy(middle).addScaledVector(way, -far);
  sun.target.position.copy(middle);

  const spot = new THREE.SpotLight(LAMPLIGHT, 10000 / (4 * PI), 0, rad(24), 0.75, 2);
  spot.radius = 0.1;
  spot.position.copy(lamp);
  spot.target.position.copy(lamp).add(beam);

  const glow = new THREE.PointLight("#ffae55", 450 / (4 * PI), 0, 2);
  glow.position.copy(lamp);

  const sky = new THREE.Vector3(0, AWAY, UP);
  for (const [x, y, wide, high] of panes) {
    const pane = new THREE.RectAreaLight("#ffeadb", 5, wide * 0.9, high * 0.9);
    const seen = onPage(x, y);
    pane.position.copy(seen).addScaledVector(sky, 16);
    pane.up.set(0, 0, 1);
    pane.lookAt(seen.clone().addScaledVector(sky, 15));
    pane.visibleToCameraRays = false;
    scene.add(pane);
  }
  for (const light of [sun, spot, glow]) {
    light.visibleToCameraRays = false;
    scene.add(light);
    if (light.target) scene.add(light.target);
  }
  scene.environment = dusk();
  scene.environmentIntensity = 0.42;
  scene.environmentRotation = new THREE.Euler(PI / 2, 0, 0);
}

// The sky round the scene, from its rim to straight overhead.
function dusk() {
  const [across, down] = [64, 32];
  const [rim, middle, top] = SKY.map((shade) => new THREE.Color(shade));
  const held = new Float32Array(across * down * 4);
  for (let j = 0; j < down; j++) {
    const up = max(0, sin(((j + 0.5) / down - 0.5) * PI));
    const shade = up < 0.5 ? rim.clone().lerp(middle, up * 2) : middle.clone().lerp(top, up * 2 - 1);
    for (let i = 0; i < across; i++) held.set([shade.r, shade.g, shade.b, 1], (j * across + i) * 4);
  }
  const made = new THREE.DataTexture(held, across, down, THREE.RGBAFormat, THREE.FloatType);
  made.mapping = THREE.EquirectangularReflectionMapping;
  made.minFilter = made.magFilter = THREE.LinearFilter;
  made.needsUpdate = true;
  return made;
}

// ---- The finish, on the drawn picture

// The lamp's beam and its glare, which the air shows: the path tracer draws no air.
function shone(seen, { lamp, beam, long, wide, high, beside }) {
  const onPicture = ({ x, y, z }) => [x, -(y * UP) - z * AWAY];
  const [lampX, lampY] = onPicture(lamp);
  const [wayX, wayY] = onPicture(beam);
  const length = hypot(wayX, wayY);
  const here = T.vec2(T.screenUV.x.sub(0.5).mul(wide + 2 * beside), T.screenUV.y.mul(high)).sub(T.vec2(lampX, lampY));
  const along = T.dot(here, T.vec2(wayX / length, wayY / length));
  const aside = T.dot(here, T.vec2(-wayY / length, wayX / length));
  const spread = T.max(along, 0).mul(0.3).add(0.2);
  const thin = T.pow(T.clamp(T.float(1).sub(along.div(long)), 0, 1), 1.15);
  const edge = aside.div(spread);
  const ray = T.smoothstep(1.15, 0.1, T.abs(edge)).mul(thin).mul(T.smoothstep(0.1, 0.9, along)).mul(0.92);
  const far = T.length(here);
  const glare = T.exp(far.mul(-2.6)).mul(0.34).add(T.exp(far.mul(-0.9)).mul(0.1));
  const light = T.vec3(1, 0.82, 0.42).mul(ray).add(T.vec3(1, 0.74, 0.42).mul(glare));
  return T.float(1).sub(T.float(1).sub(seen).mul(T.float(1).sub(light.clamp(0, 1))));
}

// A little more depth in the dark, warmth in the light, and the blues kept from shouting.
function graded(seen) {
  const weight = T.vec3(0.299, 0.587, 0.114);
  const light = T.dot(seen, weight);
  let made = T.mix(seen, seen.mul(seen).mul(T.float(3).sub(seen.mul(2))), 0.32);
  made = made.mul(T.mix(T.vec3(1), T.vec3(1.07, 1.015, 0.95), T.clamp(light.sub(0.35).mul(1.8), 0, 1)));
  const blue = T.clamp(made.z.sub(T.max(made.x, made.y)).mul(2.6), 0, 1);
  const calm = T.mix(T.vec3(T.dot(made, weight)), made, 0.74).mul(T.vec3(1, 0.9, 0.84));
  return T.mix(made, calm, blue).mul(1.06);
}
