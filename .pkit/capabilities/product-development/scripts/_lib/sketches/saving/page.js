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
  /* what the page itself holds in `holder`: a mark of the page's inside a view, which the check finds, is passed over */
  const onPage = (selector, holder = drawing) => [...holder.querySelectorAll(selector)].filter(e => !e.closest('[data-view]'));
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
  /* laid out as wide as the device it is opened on, whatever the page's writer put in or forgot */
  const viewport = document.querySelector('meta[name="viewport"]') || document.head.appendChild(tag('meta'));
  viewport.name = 'viewport';
  viewport.content = 'width=device-width,initial-scale=1';

  const said = element => element.textContent.trim().replace(/\s+/g, ' ');
  const numberIn = named => (named || '').match(/^el-\d+/)?.[0] || '';

  const over = mark(document.body, 'svg', { class: 'sketch-outline-over' });
  const button = tag('button', 'sketch-outline-button', 'Show outline');
  const panel = tag('div', 'sketch-outline');
  document.body.append(button, panel);

  let parts = [], picked = null, pointed = null, only = null;            // only: the one frame shown
  const shown = () => html.classList.contains('sketch-outline-shown');

  /* ---- what the drawing shows ---- */

  /* the box `shape` takes once `way` has moved it */
  function boxOf(shape, way) {
    const { x, y, width, height } = shape.getBBox();
    const corners = [[x, y], [x + width, y], [x, y + height], [x + width, y + height]].map(at => new DOMPoint(...at).matrixTransform(way));
    const across = corners.map(c => c.x), down = corners.map(c => c.y);
    return { left: Math.min(...across), right: Math.max(...across), top: Math.min(...down), bottom: Math.max(...down) };
  }
  const WHOLE = drawing.getAttribute('viewBox'), AIR = 20;                 // the air around a frame, in the drawing's units
  /* the boxes of what `frame` shows alone, its caption and what is written for it among them; none where it shows nothing */
  function boxesIn(frame) {
    const units = drawing.getScreenCTM().inverse();
    const written = onPage('[data-frame-edge], [data-caption], [data-label], [data-annotation], [data-note]', frame);
    return (onPage('[data-frame-edge]', frame).length ? written : [frame])
      .map(each => boxOf(each, units.multiply(each.getScreenCTM()))).filter(box => box.right > box.left || box.bottom > box.top);
  }
  /* fit the whole drawing to the room there is, or what the boxes of a frame shown alone take */
  function fit(boxes) {
    drawing.setAttribute('viewBox', WHOLE);
    if (boxes) {
      const left = Math.min(...boxes.map(box => box.left)) - AIR, top = Math.min(...boxes.map(box => box.top)) - AIR;
      const right = Math.max(...boxes.map(box => box.right)) + AIR, bottom = Math.max(...boxes.map(box => box.bottom)) + AIR;
      drawing.setAttribute('viewBox', [left, top, right - left, bottom - top].join(' '));
    }
    const { width, height } = drawing.viewBox.baseVal;
    html.style.setProperty('--sketch-ratio', height / width);
    html.classList.toggle('sketch-high', !boxes && height > width);
  }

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
  /* what lists a part: the part that holds it, or the page's own frame */
  function holderOf(part) {
    let holder = part.parentNode.closest('[data-part], [data-frame]');
    while (holder && !holder.matches('[data-part]') && !frames.includes(holder)) holder = holder.parentNode.closest('[data-part], [data-frame]');
    return holder;
  }
  function build() {
    parts = [...drawing.querySelectorAll('[data-part]')]
      .filter(element => !only || only.contains(element))
      .map(element => ({ element, name: element.dataset.part, number: numberIn(element.dataset.element) }));
    const held = new Map();
    for (const part of parts) {
      const holder = holderOf(part.element);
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
      const cut = boxOf(shape, e.getScreenCTM());
      left = Math.max(left, cut.left);
      right = Math.min(right, cut.right);
      top = Math.max(top, cut.top);
      bottom = Math.min(bottom, cut.bottom);
    }
    const seen = right > left && bottom > top && (element.checkVisibility?.({ opacityProperty: true, visibilityProperty: true }) ?? true);
    return seen ? { x: left - 3, y: top - 3, width: right - left + 6, height: bottom - top + 6 } : null;
  }
  const NAME = { letter: 7.3, sides: 12, height: 19, step: 21 };
  const longOf = part => part.name.length * NAME.letter + NAME.sides;
  /* the names together may hide this much of the drawing: past it, only a lit part shows its own */
  const MOST_HIDDEN = 1 / 7;
  function crowded() {
    const { width, height } = drawing.viewBox.baseVal, { a, d } = drawing.getScreenCTM();
    const names = parts.reduce((sum, part) => sum + (part.box ? longOf(part) * NAME.height : 0), 0);
    return names > width * a * height * d * MOST_HIDDEN;
  }
  /* a free place for a part's name: at a corner of its frame, or down its sides */
  function placeName(part, taken) {
    const { x, y, width, height } = part.box, long = longOf(part), right = x + width - long;
    const tries = [[x, y - NAME.height], [right, y - NAME.height], [x, y + height], [right, y + height]];
    for (let i = 0; i < 30; i++) tries.push([x, y + i * NAME.step], [right, y + i * NAME.step]);
    const room = document.body.getBoundingClientRect(), least = [room.left + 2, room.top + 2], most = [room.right - long - 2, room.bottom - NAME.height - 2];
    const free = ([a, b]) => a >= least[0] && b >= least[1] && a <= most[0] && b <= most[1]
      && !taken.some(n => a < n.x + n.width + 2 && n.x < a + long + 2 && b < n.y + n.height + 1 && n.y < b + NAME.height + 1);
    const scrolledOut = y + height < room.top || y > room.bottom;
    const [a, b] = scrolledOut ? tries[0] : tries.find(free) || tries[0].map((at, i) => Math.max(least[i], Math.min(at, most[i])));
    return { x: a, y: b, width: long, height: NAME.height };
  }
  function draw() {
    over.replaceChildren();
    if (!shown()) return;
    const room = document.body.getBoundingClientRect();
    over.setAttribute('viewBox', [room.x, room.y, room.width, room.height].join(' '));      // so its units are the window's
    for (const part of parts) {
      part.box = placeOf(part.element);
      part.group = part.label = null;
      part.small.textContent = part.number + (part.box ? '' : ', not drawn yet');
      if (!part.box) continue;
      part.group = mark(over, 'g', { class: 'sketch-outline-box' });
      mark(part.group, 'rect', { class: 'sketch-outline-edge', rx: 7, ...part.box });
    }
    const taken = [], litAlone = crowded();
    over.classList.toggle('sketch-outline-crowded', litAlone);
    for (const part of parts) if (part.box) {
      const label = placeName(part, taken);
      if (!litAlone) taken.push(part.label = label);                                       // a hidden name takes no place, and no click
      mark(part.group, 'rect', { class: 'sketch-outline-tag', rx: 4, ...label });
      mark(part.group, 'text', { class: 'sketch-outline-name', x: label.x + 6, y: label.y + 14 }, part.name);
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
  function pick(part) {
    picked = part;
    draw();
    for (const each of [part.row.nextSibling, part.row]) each.scrollIntoView({ block: 'nearest' });      // its words, and first of all its name
  }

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
  document.body.addEventListener('scroll', draw, { passive: true });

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

  const caption = frame => { const [line] = onPage('[data-caption]', frame); return line ? said(line).replace(/^\d+\.\s*/, '') : ''; };
  const called = frame => `Frame ${frame.dataset.frame} — ${caption(frame)}`;
  function steps() {
    /* what is drawn outside every frame, as the title is; what only defines, such as a clip, still serves the frame shown */
    const outside = [...drawing.children].filter(each => each.matches('g, text') && !frames.some(frame => each.contains(frame)));
    const bar = tag('div', 'sketch-steps'), where = tag('span');
    const step = (text, to) => { const made = tag('button', '', text); made.onclick = to; bar.append(made); return made; };
    let at = null;                                                       // the frame stepped to
    const alone = frame => { for (const each of [...frames, ...outside]) each.classList.toggle('sketch-steps-away', !!frame && each !== frame); };
    const show = frame => {
      at = frame;
      alone(at);
      const boxes = at ? boxesIn(at) : [];
      only = boxes.length ? at : null;                                   // one that shows nothing leaves the drawing shown whole
      if (!only) alone(null);
      fit(only && boxes);
      where.textContent = at ? `Frame ${frames.indexOf(at) + 1} of ${frames.length} — ${caption(at)}` : 'All frames';
      all.setAttribute('aria-pressed', String(!at));
      letGo();
      if (shown()) build();
      draw();
    };
    const back = () => show(at ? frames[Math.max(0, frames.indexOf(at) - 1)] : frames.at(-1));
    const on = () => show(at ? frames[Math.min(frames.length - 1, frames.indexOf(at) + 1)] : frames[0]);
    step('← Previous', back);
    const all = step('All', () => show(null));
    step('Next →', on);
    bar.append(where);
    document.body.append(bar);
    html.classList.add('sketch-steps-shown');
    show(null);
    return { ArrowLeft: back, ArrowRight: on, Escape: () => show(null) };
  }
  fit(null);
  const keys = { o: toggle, O: toggle, ...(frames.length ? steps() : {}) };
  document.addEventListener('keydown', event => {
    if (event.metaKey || event.ctrlKey || event.altKey || event.target.closest?.('input, textarea, select, [contenteditable]')) return;
    keys[event.key]?.();
    /* the drawing scrolls in the body, which a key scrolls only while it holds the focus */
    const pages = /^(Page|Home|End|ArrowUp|ArrowDown)/.test(event.key) || (event.key === ' ' && !event.target.closest?.('button'));
    if (pages && html.classList.contains('sketch-high') && !panel.contains(event.target)) document.body.focus({ preventScroll: true });
  });
  document.body.tabIndex = -1;

  if (location.hash === '#outline') toggle();
})();
