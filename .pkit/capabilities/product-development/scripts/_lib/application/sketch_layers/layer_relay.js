/* Tells the page around a sketch's closed frame where each thing of the drawing stands
   (product-development DEC-018 point 1), and nothing else: numbers, each a share of the frame's width
   or height, and known names. It stands last in the frame's page, beside
   the sketch's own scripts, so the page around it believes none of it unchecked.

   In: `{frame}`, which frame of a storyboard to show, and `{state: {element, to}}`, a state to show a
   thing in. Out: `{frame, size, ratio, places, words}`. Of each place, its left, top, width
   and height, then a point that lies on the thing. `words` are the places of the drawing's own. */
(() => {
  const drawing = document.querySelector('[data-drawing]');
  if (!drawing || parent === window) return;
  document.documentElement.classList.add('sketch-layers-around');

  const SHAPES = 'path,rect,circle,ellipse,line,polyline,polygon,text,image,use';
  const numberOf = part => (part.dataset.element || '').match(/^el-\d+/)?.[0];
  const ownFrames = [...drawing.querySelectorAll('[data-frame]')].filter(each => !each.closest('[data-view]'));
  const EVERY = 100;                                                      // ms from one telling to the next, at the least
  let frame = null, last = '', due = 0;

  const seen = shape => !shape.closest('defs,pattern,clipPath,mask,marker,symbol')
    && (shape.checkVisibility?.({ opacityProperty: true, visibilityProperty: true })
      ?? getComputedStyle(shape).visibility !== 'hidden');
  const cut = (a, b) => ({ l: Math.max(a.l, b.l), t: Math.max(a.t, b.t), r: Math.min(a.r, b.r), b: Math.min(a.b, b.b) });
  const around = (a, b) => ({ l: Math.min(a.l, b.l), t: Math.min(a.t, b.t), r: Math.max(a.r, b.r), b: Math.max(a.b, b.b) });
  const rectOf = shape => {
    const { left, top, right, bottom } = shape.getBoundingClientRect();
    return { l: left, t: top, r: right, b: bottom };
  };
  /* what of the window an element may show in, by each clip that stands around it */
  function clipOf(element, known) {
    if (known.has(element)) return known.get(element);
    const top = element === drawing || !element.parentNode?.closest;
    let room = top ? { l: 0, t: 0, r: innerWidth, b: innerHeight } : clipOf(element.parentNode, known);
    const named = element.getAttribute('clip-path')?.match(/#([^)"']+)/)?.[1];
    const shape = named && document.getElementById(named)?.firstElementChild;
    const way = shape?.getBBox && element.getScreenCTM?.();
    if (way) {
      const { x, y, width, height } = shape.getBBox();
      const corners = [[x, y], [x + width, y], [x, y + height], [x + width, y + height]]
        .map(at => new DOMPoint(...at).matrixTransform(way));
      const across = corners.map(each => each.x), down = corners.map(each => each.y);
      room = cut(room, { l: Math.min(...across), t: Math.min(...down), r: Math.max(...across), b: Math.max(...down) });
    }
    known.set(element, room);
    return room;
  }
  function union(shapes, known) {
    let all = null;
    for (const shape of shapes) {
      if (!seen(shape)) continue;
      const r = cut(rectOf(shape), clipOf(shape, known));
      if (r.r < r.l || r.b < r.t || (r.r === r.l && r.b === r.t)) continue;
      all = all ? around(all, r) : r;
    }
    return all;
  }

  /* a point on the thing itself, as deep in what is seen of it as can be: a ring has none at its middle */
  const ACROSS = 9, MIDDLE = (ACROSS - 1) / 2;
  function pointOn(part, r) {
    const at = (i, j) => [r.l + (r.r - r.l) * (i + .5) / ACROSS, r.t + (r.b - r.t) * (j + .5) / ACROSS];
    const own = [];
    for (let j = 0; j < ACROSS; j++) for (let i = 0; i < ACROSS; i++) {
      const hit = document.elementFromPoint(...at(i, j));
      own.push(!hit || !part.contains(hit) ? 0 : hit.closest('[data-part]') === part ? 2 : 1);
    }
    let best = null, most = 0;
    for (let j = 0; j < ACROSS; j++) for (let i = 0; i < ACROSS; i++) {
      if (!own[j * ACROSS + i]) continue;
      let score = own[j * ACROSS + i] * 6 - Math.hypot(i - MIDDLE, j - MIDDLE) * .4;
      for (const [a, b] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) score += (i + a >= 0 && i + a < ACROSS && own[(j + b) * ACROSS + i + a]) || 0;
      if (score > most) { most = score; best = at(i, j); }
    }
    return best || [(r.l + r.r) / 2, (r.t + r.b) / 2];
  }

  const moving = () => (document.getAnimations?.() || []).some(each => each.playState === 'running');
  function tell() {
    const holder = ownFrames.find(each => each.dataset.frame === frame) || drawing;
    const known = new Map(), places = {};
    const share = (x, y) => [+(x / innerWidth).toFixed(4), +(y / innerHeight).toFixed(4)];
    const told = r => [...share(r.l, r.t), ...share(r.r - r.l, r.b - r.t)];
    for (const part of holder.querySelectorAll('[data-part]')) {
      const number = numberOf(part);
      const r = number && union(part.matches(SHAPES) ? [part] : part.querySelectorAll(SHAPES), known);
      if (r) (places[number] ||= []).push([...told(r), ...share(...pointOn(part, r))]);
    }
    const words = [...holder.querySelectorAll('text')].filter(each => !each.closest('[data-part]'))
      .map(each => union([each], known)).filter(Boolean).map(told);
    const { width, height } = drawing.viewBox.baseVal;
    const message = { frame, size: [innerWidth, innerHeight], ratio: height / width, places, words };
    const now = JSON.stringify(message);
    if (now !== last) { last = now; parent.postMessage(message, '*'); }
  }
  /* while something moves, again and again */
  function soon() {
    if (due) return;
    due = setTimeout(() => {
      due = 0;
      tell();
      if (moving() || drawing.querySelector('animate,animateTransform,animateMotion')) soon();
    }, EVERY);
  }

  /* what the save put there steps through the frames: back, all of them, on */
  function show(name) {
    const at = ownFrames.findIndex(each => each.dataset.frame === name);
    frame = at < 0 ? null : name;
    const [, all, on] = document.querySelectorAll('.sketch-steps button');
    if (!on) return;
    all.click();
    for (let step = 0; step <= at; step++) on.click();
  }
  addEventListener('message', event => {
    if (event.source !== parent) return;
    const asked = event.data || {};
    if ('frame' in asked && asked.frame !== frame) show(asked.frame);
    for (const part of asked.state ? drawing.querySelectorAll('[data-part]') : [])
      if (numberOf(part) === asked.state.element) part.dataset.state = asked.state.to;
    last = '';
    soon();
  });
  new MutationObserver(soon).observe(drawing, { subtree: true, attributes: true, childList: true });
  for (const kind of ['transitionrun', 'transitionend', 'animationstart', 'animationend']) drawing.addEventListener(kind, soon);
  addEventListener('resize', soon);
  soon();
})();
