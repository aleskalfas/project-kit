/* Where each box goes. It knows rectangles only, in px: the picture is `wide` by `high`, and there is
   `room` above and below it for boxes. A box never lies over another, over its own thing, over a
   thing that holds no other, or over words of the drawing, and no line runs under a box. Each takes
   the largest of its forms that fits. One that none does is left out, for the list. */
const GAP = 6;                                                            // the air between two boxes
const DOT = 5;                                                            // the end of a line stays clear of the boxes too
/* what a form costs, in px of line: how much longer a line may be before the next smaller form is taken */
const FORM_COST = { full: 0, name: 170, sign: 360 }, LEFT_OUT = 900;
/* past this length, in px, each px of a line costs more: a smaller box beside its thing is read more easily than a larger one far off, whose line crosses the drawing */
const LONG = 110, LINE_COST = far => far * .7 + Math.max(0, far - LONG) * 3;
const meets = (a, b, air = 0) => a.l < b.r + air && b.l < a.r + air && a.t < b.b + air && b.t < a.b + air;
const holds = (a, b) => a.l <= b.l + 1 && a.t <= b.t + 1 && a.r >= b.r - 1 && a.b >= b.b - 1;
const areaOf = r => (r.r - r.l) * (r.b - r.t);
const hidden = (box, r) => (Math.min(box.r, r.r) - Math.max(box.l, r.l)) * (Math.min(box.b, r.b) - Math.max(box.t, r.t)) / (areaOf(r) || 1);
const wider = r => ({ l: r.l - DOT, t: r.t - DOT, r: r.r + DOT, b: r.b + DOT });
const nearest = (box, p) => ({ x: Math.max(box.l, Math.min(p.x, box.r)), y: Math.max(box.t, Math.min(p.y, box.b)) });
const side = (a, b, c) => (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x);
const crosses = (a, b, c, d) => side(a, b, c) * side(a, b, d) < 0 && side(c, d, a) * side(c, d, b) < 0;
function runsThrough(a, b, r) {
  if (Math.max(a.x, b.x) <= r.l || Math.min(a.x, b.x) >= r.r || Math.max(a.y, b.y) <= r.t || Math.min(a.y, b.y) >= r.b) return false;
  const inside = p => p.x > r.l && p.x < r.r && p.y > r.t && p.y < r.b;
  return inside(a) || inside(b) || crosses(a, b, { x: r.l, y: r.t }, { x: r.r, y: r.b })
    || crosses(a, b, { x: r.r, y: r.t }, { x: r.l, y: r.b });
}
/* the same order for the same `seed`, so a picture opened again looks the same */
function shuffled(list, seed) {
  const made = [...list];
  for (let i = made.length - 1; i > 0; i--) {
    seed = (seed * 1103515245 + 12345) % 2147483648;
    const j = seed % (i + 1);
    [made[i], made[j]] = [made[j], made[i]];
  }
  return made;
}

/* `things`: [{ id, rects, points, forms: [{ kind, w, h }] }], a thing drawn twice with two rects and
   two points, and the forms from the largest to the smallest. `step` is how far apart the places
   tried lie. Gives, by each id placed, its `form`, its `box` and `to`, the point its line leads to. */
function place(things, { words, others, wide, high, room, step }) {
  const solid = things.filter(each => !things.some(other => other !== each && each.rects.some(r => other.rects.some(o => holds(r, o)))));
  /* what the drawing names but no box speaks of is kept clear too, but not what holds a thing */
  const clear = [...words, ...others.filter(r => !things.some(each => each.rects.some(own => holds(r, own))))];
  function spot(thing, form, placed, most) {
    let best = null;
    for (let y = -room; y + form.h <= high + room; y += step) for (let x = 0; x + form.w <= wide; x += step) {
      const box = { l: x, t: y, r: x + form.w, b: y + form.h };
      let from = null, to = 0, far = Infinity;                            // of a thing drawn twice, the nearer
      thing.points.forEach((point, i) => {
        const near = nearest(box, point), away = Math.hypot(near.x - point.x, near.y - point.y);
        if (away < far) { from = near; to = i; far = away; }
      });
      const point = thing.points[to];
      let cost = FORM_COST[form.kind] + LINE_COST(far);
      if (cost >= most) continue;
      if (thing.rects.some(r => meets(box, r, 2)) || clear.some(r => meets(box, r))) continue;
      if (solid.some(each => each !== thing && each.rects.some(r => meets(box, r)))) continue;
      if (placed.some(each => meets(box, each.box, GAP) || runsThrough(from, point, wider(each.box)) || runsThrough(each.from, each.point, wider(box)))) continue;
      for (const each of placed) if (crosses(from, point, each.from, each.point)) cost += 90;
      for (const each of solid) if (each !== thing && each.rects.some(r => runsThrough(from, point, r))) cost += 40;
      for (const r of words) if (runsThrough(from, point, r)) cost += 120;
      if (box.t < 0 !== box.b <= 0 || box.b > high !== box.t >= high) cost += 30;              // half in the picture, half out of it
      for (const each of things) if (each !== thing && !solid.includes(each)) for (const r of each.rects) if (meets(box, r)) cost += 20 + 200 * hidden(box, r);
      if (cost < most) { most = cost; best = { thing, form, box, from, point, to, cost }; }
    }
    return best;
  }

  const middle = thing => thing.points[0], size = thing => Math.max(...thing.rects.map(areaOf));
  const sorted = by => [...things].sort((a, b) => by(a) - by(b));
  const orders = [
    sorted(each => middle(each).y), sorted(each => -middle(each).y), sorted(each => middle(each).x),
    sorted(size), sorted(each => -size(each)),
    ...[1, 2, 3, 4, 5, 6, 7].map(seed => shuffled(things, seed * 7919)),
  ];
  let least = Infinity, chosen = [], first = things;
  function trial(order) {
    const placed = [];
    let total = 0;
    for (const thing of order) {
      let found = null;
      for (const form of thing.forms) found = spot(thing, form, placed, found?.cost ?? LEFT_OUT) || found;
      total += found ? found.cost : LEFT_OUT;
      if (found) placed.push(found);
      if (total >= least) return;
    }
    least = total; chosen = placed; first = order;
  }
  orders.forEach(trial);
  /* those that had to shrink choose before the others, a few times over */
  for (let round = 0; round < 4; round++) {
    const fell = things.filter(each => chosen.find(one => one.thing === each)?.form.kind !== 'full'), was = least;
    for (const each of fell) trial([each, ...first.filter(other => other !== each)]);
    if (least === was) break;
  }
  return new Map(chosen.map(each => [each.thing.id, each]));
}
