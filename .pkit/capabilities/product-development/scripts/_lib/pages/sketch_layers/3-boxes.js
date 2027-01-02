/* The boxes over the drawing and the lines to their things. Each box is a copy of the template the
   page holds for its thing and picture. Boxes stay where they are while a thing moves, and only the
   lines follow, until a box comes to lie over its thing. */
const SVG = 'http://www.w3.org/2000/svg', FINGER = 44;
const MOST_BOXES = 10;                                                     // in one picture: more lines than that tangle
const NARROW = 600, FINE = 8, COARSE = 12;                                 // px: a phone tries fewer places, to be quick
const ROOM = 240, LATELY = 4000;                                           // px above and below; ms a thing's path counts

const layered = (kind, name) => {
  const made = kind === 'svg' ? document.createElementNS(SVG, 'svg') : document.createElement(kind);
  made.setAttribute('class', `sketch-layers-${name}`);
  if (name !== 'boxes') made.setAttribute('aria-hidden', 'true');
  stage.append(made);
  return made;
};
const lines = layered('svg', 'lines'), holder = layered('div', 'boxes'), measure = layered('div', 'measure');
const list = document.querySelector('.sketch-layers-list'), goneNote = document.querySelector('.sketch-layers-gone');

const here = { frame: null, layer: 2, told: null, gone: false, picked: null, near: new Set() };
let placed = new Map(), past = new Map(), laid = '', due = 0, settle = 0;

/* the template of a box or a card for `key` in the picture shown, or else in any */
function templateOf(what, key) {
  const of = [...document.querySelectorAll(`template[data-${what}]`)].filter(each => each.dataset[what] === key);
  return of.find(each => each.dataset.in === (here.frame ?? '')) || of[0];
}
const templatesNow = () => [...document.querySelectorAll('template[data-box]')].filter(each => each.dataset.in === (here.frame ?? ''));
function boxOf(template, form) {
  const made = template.content.firstElementChild.cloneNode(true);
  made.dataset.form = form;
  return made;
}

const toPx = ([left, top, width, height], { wide, high }) => ({ l: left * wide, t: top * high, r: (left + width) * wide, b: (top + height) * high });
const clamp = share => Math.max(0, Math.min(1, share));
function size() {
  const wide = stage.parentNode.clientWidth;
  return { wide, high: Math.round(wide * here.told.ratio) };
}
/* the point of a thing that its line leads to, of its drawings the one `at` */
function pointOf(element, { wide, high }, at = placed.get(element)?.to ?? 0) {
  const all = here.told.places.get(element), [, , , , x, y] = all[at] || all[0];
  return { x: clamp(x) * wide, y: clamp(y) * high };
}
/* where each drawing of a thing stood lately, so that a box keeps out of its way */
function lately(element) {
  const was = past.get(element) || [], now = was.at(-1)?.rects || [];
  return now.map((_, at) => was.map(each => each.rects[at]).filter(Boolean)
    .reduce((a, b) => ({ l: Math.min(a.l, b.l), t: Math.min(a.t, b.t), r: Math.max(a.r, b.r), b: Math.max(a.b, b.b) })));
}

function later() {
  if (!due) due = requestAnimationFrame(() => { due = 0; follow(); });
}
function follow() {
  const room = size(), { wide, high } = room, { told } = here, now = performance.now();
  /* what was measured at another size than the frame has now does not say where things stand */
  if (Math.abs(told.size[0] - wide) > 1 || Math.abs(told.size[1] - high) > 1) {
    Object.assign(drawn.style, { width: `${wide}px`, height: `${high}px` });
    return;
  }
  for (const [element, places] of told.places) {
    const was = (past.get(element) || []).filter(each => now - each.at < LATELY);
    past.set(element, [...was, { at: now, rects: places.map(each => toPx(each, room)) }].slice(-60));
  }
  const is = [here.layer === 0, wide, high, here.frame, ...[...told.places.keys()].sort()].join();
  if (is !== laid) {
    laid = is;
    past = new Map([...past].map(([element, was]) => [element, was.slice(-1)]));
    arrange();
    return;
  }
  const inTheWay = [...placed].some(([element, { box }]) => {
    if (!told.places.has(element)) return true;
    const to = pointOf(element, room), from = nearest(box, to);
    return past.get(element).at(-1).rects.some(r => meets(box, r))
      || [...placed.values()].some(other => other.box !== box && runsThrough(from, to, other.box));
  });
  if (inTheWay && !settle) settle = setTimeout(() => { settle = 0; arrange(); }, 250);
  drawLines();
}

function formsOf(template, wide) {
  return [['full', Math.min(160, wide * .44)], ['full', Math.min(230, wide * .6)], ['name', 0], ['sign', 0]].map(([kind, most]) => {
    const made = boxOf(template, kind);
    if (most) made.style.maxWidth = `${most}px`;
    measure.append(made);
    return { kind, made };
  });
}
/* the boxes worth their room most, first: what asks for a look, then as the page holds them */
const byWorth = templates => [...templates].sort((a, b) => asksForALook(b) - asksForALook(a));
const asksForALook = template => Number('look' in template.content.firstElementChild.dataset);

function arrange() {
  const room = size(), { wide, high } = room, { told } = here;
  const shown = here.layer === 0 ? [] : templatesNow().filter(each => told.places.has(each.dataset.box));
  const boxed = byWorth(shown).slice(0, MOST_BOXES).map(template => [template, formsOf(template, wide)]);
  const things = boxed.map(([template, forms]) => {
    const id = template.dataset.box;
    return {
      id,
      rects: lately(id),
      points: told.places.get(id).map((_, at) => pointOf(id, room, at)),
      forms: forms.map(({ kind, made }) => ({ kind, w: Math.max(FINGER, Math.ceil(made.offsetWidth) + 1), h: Math.max(FINGER, Math.ceil(made.offsetHeight)) })),
    };
  });
  measure.replaceChildren();
  const ids = new Set(things.map(each => each.id));
  const others = [...told.places].filter(([element]) => !ids.has(element)).flatMap(([, places]) => places);
  const clear = { words: told.words.map(each => toPx(each, room)), others: others.map(each => toPx(each, room)) };
  placed = place(things, { ...clear, wide, high, room: ROOM, step: wide < NARROW ? COARSE : FINE });

  const top = Math.min(0, ...[...placed.values()].map(each => each.box.t - 4));
  const bottom = Math.max(high, ...[...placed.values()].map(each => each.box.b + 4));
  Object.assign(stage.style, { width: `${wide}px`, height: `${bottom - top}px` });      // in px, so that a print moves nothing
  for (const each of [drawn, lines, holder]) Object.assign(each.style, { top: `${-top}px`, width: `${wide}px`, height: `${high}px` });
  lines.setAttribute('viewBox', `0 0 ${wide} ${high}`);
  holder.replaceChildren(...shown.filter(each => placed.has(each.dataset.box)).map(each => {
    const { form, box } = placed.get(each.dataset.box), made = boxOf(each, form.kind);
    Object.assign(made.style, { left: `${box.l}px`, top: `${box.t}px`, width: `${form.w}px`, height: `${form.h}px` });
    return made;
  }));
  listed(shown.filter(each => !placed.has(each.dataset.box)));
  drawLines();
  light();
  if (here.picked !== null && !('placed' in stage.dataset)) keepInSight();  // its card was opened before its picture was
  stage.dataset.placed = '';                                              // for whoever pictures the page
}
function listed(templates) {
  list.replaceChildren(...templates.map(each => boxOf(each, 'full')));
  list.hidden = !templates.length;
}

/* where a line leaves a box that is its sign alone, which is round */
function onTheRound(box, to) {
  const x = (box.l + box.r) / 2, y = (box.t + box.b) / 2, away = Math.hypot(to.x - x, to.y - y) || 1;
  const share = Math.min(box.r - box.l, box.b - box.t) / 2 / away;
  return { x: x + (to.x - x) * share, y: y + (to.y - y) * share };
}
function drawLines() {
  const room = size(), made = [];
  const draw = (kind, name, attributes) => {
    const shape = document.createElementNS(SVG, kind);
    shape.setAttribute('class', `sketch-layers-${name}`);
    for (const each in attributes) shape.setAttribute(each, attributes[each]);
    made.push(shape);
  };
  for (const [element, { box, form }] of placed) {
    if (!here.told.places.has(element)) continue;
    const to = pointOf(element, room), from = form.kind === 'sign' ? onTheRound(box, to) : nearest(box, to);
    for (const name of ['halo', 'lead']) draw('path', name, { d: `M${from.x} ${from.y}L${to.x} ${to.y}` });
    draw('circle', 'end', { cx: to.x, cy: to.y, r: 3.5 });
  }
  for (const [element, name] of [[here.picked, 'lit'], ...[...here.near].map(each => [each, 'near'])]) {
    for (const each of here.told.places.get(element) || []) {
      const r = toPx(each, room);
      draw('rect', name, { x: r.l - 3, y: r.t - 3, width: r.r - r.l + 6, height: r.b - r.t + 6, rx: 6 });
    }
  }
  lines.replaceChildren(...made);
}
function light() {
  for (const each of document.querySelectorAll('.sketch-layers-box')) {
    each.setAttribute('aria-expanded', String(each.dataset.to === here.picked));
    each.toggleAttribute('data-near', here.near.has(each.dataset.to));
  }
}
/* the drawing left its frame: every box goes to the list */
function lostTheDrawing() {
  here.gone = true;
  goneNote.hidden = false;
  placed = new Map();
  laid = '';
  holder.replaceChildren();
  lines.replaceChildren();
  listed(here.layer === 0 ? [] : templatesNow());
  light();
}
