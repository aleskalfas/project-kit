/* What the save puts into every sketch's page (product-development DEC-007 points 2 and 7,
   DEC-008 points 2 and 6). It shows the outline: the page's parts as a tree, those inside the views
   it places among them, each lit and picked from the list or the drawing, with its element's words
   as the page holds them. It names the states the page and its views declare, steps through a
   storyboard's frames, and names on a part the state its view announces. It reads the markup the
   capability's README gives, and adds no part to it. */
(() => {
  const SVG = 'http://www.w3.org/2000/svg';
  const html = document.documentElement, drawing = document.querySelector('[data-drawing]');
  if (!drawing) return;
  const words = JSON.parse(document.querySelector('script[data-outline-words]')?.textContent || '{}');
  const onPage = selector => [...drawing.querySelectorAll(selector)].filter(e => !e.closest('[data-view]'));
  const frames = onPage('[data-frame]');

  function tag(kind, cls = '', text = '') {
    const made = document.createElement(kind);
    if (cls) made.className = cls;
    made.textContent = text;
    return made;
  }
  function mark(holder, kind, attributes, text = '') {
    const made = document.createElementNS(SVG, kind);
    for (const name in attributes) made.setAttribute(name, attributes[name]);
    made.textContent = text;
    holder.append(made);
    return made;
  }
  const drawn = drawing.viewBox.baseVal;
  html.classList.toggle('sketch-high', drawn.height > drawn.width);

  const said = element => element.textContent.trim().replace(/\s+/g, ' ');
  const numberIn = named => (named || '').match(/^el-\d+/)?.[0] || '';

  const over = mark(document.body, 'svg', { class: 'sketch-outline-over' });
  const button = tag('button', 'sketch-outline-button', 'Show outline');
  const panel = tag('div', 'sketch-outline');
  document.body.append(button, panel);

  let parts = [], picked = null, pointed = null, only = null;            // only: the one frame shown
  const shown = () => html.classList.contains('sketch-outline-shown');

  /* ---- the list ---- */

  function tell(about, head, ...held) {
    const line = tag('p');
    line.append(tag('i', '', head), ...held);
    about.append(line);
  }
  /* a button for each state `declares` names, which `holder` is to show */
  function states(about, declares, holder) {
    const names = declares?.dataset.states?.split(' ').filter(Boolean) || [];
    if (!names.length) return;
    tell(about, 'Show it', ...names.map(name => {
      const made = tag('button', 'sketch-outline-state', name.replace(/-/g, ' '));
      made.onclick = () => { holder.dataset.state = name; };
      return made;
    }));
  }
  function entry(part, inside) {
    const item = tag('li'), about = tag('div', 'sketch-outline-about'), its = words[part.number] || {};
    part.row = tag('button', 'sketch-outline-row');
    part.small = tag('small');
    part.row.append(tag('b', '', part.name), ' ', part.small);
    if (its.purpose) tell(about, 'What it is for', its.purpose);
    if (its['how-it-works']) tell(about, 'How it works', its['how-it-works']);
    for (const note of onPage('[data-note]')) {
      if ((note.dataset.elements || '').split(' ').map(numberIn).includes(part.number)) tell(about, 'Your note', said(note));
    }
    states(about, part.element.querySelector(':scope > [data-view]'), part.element);
    part.row.onclick = () => pick(part);
    part.row.onmouseenter = part.row.onfocus = () => point(part);
    part.row.onmouseleave = part.row.onblur = () => point(null);
    item.append(part.row, about);
    if (inside) item.append(inside);
    return item;
  }
  /* what holds what, and beside each other by name */
  function list(held, holder) {
    const inside = held.get(holder);
    if (!inside) return null;
    const made = tag('ul');
    inside.sort((a, b) => a.name.localeCompare(b.name, 'en', { numeric: true }));
    made.append(...inside.map(part => entry(part, list(held, part.element))));
    return made;
  }
  function build() {
    parts = [...drawing.querySelectorAll('[data-part]')]
      .filter(element => !only || only.contains(element))
      .map(element => ({ element, name: element.dataset.part, number: numberIn(element.dataset.element) }));
    const held = new Map();
    for (const part of parts) {
      const holder = part.element.parentNode.closest('[data-part], [data-frame]');
      part.depth = 0;
      for (let e = part.element.parentNode.closest('[data-part]'); e; e = e.parentNode.closest('[data-part]')) part.depth++;
      held.set(holder, [...(held.get(holder) || []), part]);
    }
    panel.replaceChildren(tag('strong', '', 'Outline'));
    states(panel, drawing, drawing);
    panel.append(list(held, null) || '');
    for (const frame of frames) {
      const its = list(held, frame);
      if (its) panel.append(tag('div', 'sketch-outline-frame', called(frame)), its);
    }
  }

  /* ---- a frame and a name on every part the drawing shows now ---- */

  /* the place a part takes in the window: what the page hides of it by a clip is left out */
  function placeOf(element) {
    let { left, top, right, bottom } = element.getBoundingClientRect();
    for (let e = element; e && e !== drawing; e = e.parentNode) {
      const clip = e.getAttribute('clip-path')?.match(/#([^)"']+)/)?.[1];
      const shape = clip && document.getElementById(clip)?.firstElementChild;
      if (!shape) continue;
      const { x, y, width, height } = shape.getBBox(), way = e.getScreenCTM();
      const corners = [[x, y], [x + width, y], [x, y + height], [x + width, y + height]].map(at => new DOMPoint(...at).matrixTransform(way));
      left = Math.max(left, Math.min(...corners.map(c => c.x)));
      right = Math.min(right, Math.max(...corners.map(c => c.x)));
      top = Math.max(top, Math.min(...corners.map(c => c.y)));
      bottom = Math.min(bottom, Math.max(...corners.map(c => c.y)));
    }
    const seen = right > left && bottom > top && (element.checkVisibility?.({ opacityProperty: true, visibilityProperty: true }) ?? true);
    return seen ? { x: left - 3, y: top - 3, width: right - left + 6, height: bottom - top + 6 } : null;
  }
  const NAME = { letter: 7.3, sides: 12, height: 19, step: 21 };
  /* a free place for a part's name: at a corner of its frame, or down its sides */
  function placeName(part, taken) {
    const { x, y, width, height } = part.box, long = part.name.length * NAME.letter + NAME.sides, right = x + width - long;
    const tries = [[x, y - NAME.height], [right, y - NAME.height], [x, y + height], [right, y + height]];
    for (let i = 0; i < 30; i++) tries.push([x, y + i * NAME.step], [right, y + i * NAME.step]);
    const space = drawing.getBoundingClientRect(), wide = Math.min(innerWidth, space.right), high = Math.min(innerHeight, space.bottom);
    const free = ([a, b]) => a >= 2 && b >= 2 && a + long < wide && b + NAME.height < high
      && !taken.some(n => a < n.x + n.width + 2 && n.x < a + long + 2 && b < n.y + n.height + 1 && n.y < b + NAME.height + 1);
    const [a, b] = tries.find(free) || tries[0];
    return { x: a, y: b, width: long, height: NAME.height };
  }
  function draw() {
    over.replaceChildren();
    if (!shown()) return;
    for (const part of parts) {
      part.box = placeOf(part.element);
      part.group = part.label = null;
      part.small.textContent = part.number + (part.box ? '' : ', not drawn yet');
      if (!part.box) continue;
      part.group = mark(over, 'g', { class: 'sketch-outline-box' });
      mark(part.group, 'rect', { class: 'sketch-outline-edge', rx: 7, ...part.box });
    }
    const taken = [];
    for (const part of parts) if (part.box) {
      part.label = placeName(part, taken);
      taken.push(part.label);
      mark(part.group, 'rect', { class: 'sketch-outline-tag', rx: 4, ...part.label });
      mark(part.group, 'text', { class: 'sketch-outline-name', x: part.label.x + 6, y: part.label.y + 14 }, part.name);
    }
    light();
  }
  function light() {
    over.classList.toggle('sketch-outline-picking', !!(picked || pointed));
    for (const part of parts) for (const shows of [part.row, part.group]) {
      shows?.classList.toggle('is-on', part === picked);
      shows?.classList.toggle('is-over', part === pointed);
    }
    for (const part of [picked, pointed]) if (part?.group) over.append(part.group);        // above the others
  }
  function point(part) { if (part !== pointed) { pointed = part; light(); } }
  function pick(part) { picked = part; draw(); part.row.scrollIntoView({ block: 'nearest' }); }

  /* the part at a place: a name first, then the innermost frame, the smallest of those */
  function partAt(x, y) {
    const holds = box => box && x >= box.x && x <= box.x + box.width && y >= box.y && y <= box.y + box.height;
    const area = part => part.box.width * part.box.height;
    return parts.find(part => holds(part.label))
      || parts.filter(part => holds(part.box)).sort((a, b) => b.depth - a.depth || area(a) - area(b))[0] || null;
  }

  function letGo() { picked = pointed = null; html.classList.remove('sketch-outline-picks'); }
  function toggle() {
    const now = html.classList.toggle('sketch-outline-shown');
    button.textContent = now ? 'Hide outline' : 'Show outline';
    letGo();
    if (now) build();
    draw();
  }
  button.addEventListener('click', toggle);
  addEventListener('resize', draw);
  addEventListener('scroll', draw, { passive: true });

  /* while the outline is shown the drawing is for picking, so its own clicks wait until it is hidden */
  const inDrawing = event => shown() && drawing.contains(event.target);
  for (const kind of ['pointerdown', 'mousedown', 'touchstart', 'pointerup', 'mouseup', 'touchend', 'click', 'dblclick']) addEventListener(kind, event => {
    if (!inDrawing(event)) return;
    event.stopImmediatePropagation();
    if (!kind.startsWith('touch')) event.preventDefault();                                 // a touch refused would give no click
    if (kind === 'click') { const part = partAt(event.clientX, event.clientY); if (part) pick(part); }
  }, true);
  addEventListener('mousemove', event => {
    if (!shown() || panel.contains(event.target)) return;
    const part = inDrawing(event) ? partAt(event.clientX, event.clientY) : null;
    point(part);
    html.classList.toggle('sketch-outline-picks', !!part);
  }, true);

  /* ---- states ---- */

  /* what holds a view names the state the view announces: here, for the views the page itself places */
  document.addEventListener('view-announces', event => {
    const part = event.target.parentNode;
    if (event.detail?.state && part.matches?.('[data-part]') && !part.closest('[data-view]')) part.dataset.state = event.detail.state;
  });
  /* a part may stand elsewhere in its new state, at once or once the movement into it has ended */
  new MutationObserver(() => setTimeout(draw, 60)).observe(drawing, { subtree: true, attributes: true, attributeFilter: ['data-state'] });
  drawing.addEventListener('transitionend', draw);

  /* ---- a storyboard's frames, one at a time ---- */

  const caption = frame => { const line = frame.querySelector('[data-caption]'); return line ? said(line).replace(/^\d+\.\s*/, '') : ''; };
  const called = frame => `Frame ${frame.dataset.frame} — ${caption(frame)}`;
  function steps() {
    const bar = tag('div', 'sketch-steps'), where = tag('span');
    const step = (text, to) => { const made = tag('button', '', text); made.onclick = to; bar.append(made); return made; };
    const show = frame => {
      only = frame;
      for (const each of frames) each.classList.toggle('sketch-steps-away', !!only && each !== only);
      where.textContent = only ? `Frame ${frames.indexOf(only) + 1} of ${frames.length} — ${caption(only)}` : 'All frames';
      all.setAttribute('aria-pressed', String(!only));
      letGo();
      if (shown()) build();
      draw();
    };
    const back = () => show(only ? frames[Math.max(0, frames.indexOf(only) - 1)] : frames.at(-1));
    const on = () => show(only ? frames[Math.min(frames.length - 1, frames.indexOf(only) + 1)] : frames[0]);
    step('← Previous', back);
    const all = step('All', () => show(null));
    step('Next →', on);
    bar.append(where);
    document.body.append(bar);
    html.classList.add('sketch-steps-shown');
    show(null);
    return { ArrowLeft: back, ArrowRight: on, Escape: () => show(null) };
  }
  const keys = { o: toggle, O: toggle, ...(frames.length ? steps() : {}) };
  document.addEventListener('keydown', event => {
    if (event.metaKey || event.ctrlKey || event.altKey || event.target.closest?.('input, textarea, select, [contenteditable]')) return;
    keys[event.key]?.();
  });

  if (location.hash === '#outline') toggle();
})();
