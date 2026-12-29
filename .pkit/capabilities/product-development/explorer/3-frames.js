/* ---- live drawings, each in a closed frame of its own, there only while it is near the window ---- */
const NEAR = '400px', FAR = '3000px';
/* tells each box once it comes `within` that far of the window, or once it has left it */
const watcher = (within, comes) => new IntersectionObserver(seen => {
  for (const each of seen) if (each.isIntersecting === comes) each.target.dispatchEvent(new Event(comes ? 'near' : 'far'));
}, { rootMargin: within });
const watchers = [watcher(NEAR, true), watcher(FAR, false)];
/* By a frame's window, what hears its messages. A closed frame has no origin of its own, and this page,
   opened from a file, has none either: so no message between them can name who may read it, and each
   is sent to `'*'`. What holds instead is the window: a message goes only to the frame or to the page
   around it, is heard only from the window expected, and holds no more than a state's name, an
   element's number or that Escape was pressed. */
let told = new Map();
addEventListener('message', event => told.get(event.source)?.(event.data));
function forgetFrames() { for (const each of watchers) each.disconnect(); told = new Map(); }

const pageOf = id => data.frames[id].join(data.shipped);
function closed(title, page) {
  const made = h('iframe', { class: 'explorer-drawing', sandbox: 'allow-scripts', title });
  made.srcdoc = page;
  return made;
}
/* `page` gives the text of what it shows, and `opened` is told of the frame, each time it is there */
function frame(title, ratio, page, opened) {
  const box = h('div', { class: 'explorer-frame', style: `--explorer-ratio:${ratio}` });
  let made = null;
  box.addEventListener('near', () => {
    if (made) return;
    made = closed(title, page());
    box.append(made);
    opened?.(made);
  });
  box.addEventListener('far', () => { if (made) told.delete(made.contentWindow); made?.remove(); made = null; });
  for (const each of watchers) each.observe(box);
  return box;
}
const WIDE = 16 / 9;
const lacking = text => h('div', { class: 'explorer-frame explorer-frame-lacking', style: `--explorer-ratio:${WIDE}` }, text);

/* a view, with a button for each state it declares */
function viewFrame(id) {
  const view = views[id];
  if (!held(data.frames, id)) return lacking('No page that holds this view can be read.');
  let state = view.state || view.states[0], picked = null, opened = null;
  const buttons = view.states.map(each => h('button', { class: 'explorer-state', type: 'button', onclick: () => pick(each) }, plain(each)));
  const press = () => buttons.forEach((button, at) => button.setAttribute('aria-pressed', view.states[at] === state));
  const tell = () => opened.contentWindow.postMessage({ state: picked }, '*');
  const pick = each => { state = picked = each; press(); if (opened) tell(); };
  const box = frame(`View: ${label(id)}`, view.ratio, () => pageOf(id), made => {
    opened = made;
    let first = true;
    told.set(made.contentWindow, message => {
      const now = message?.state;
      if (typeof now !== 'string') return;
      const late = first && picked !== null && picked !== now;         // picked before the frame was there to hear it
      first = false;
      if (late) { tell(); return; }
      state = now || view.states[0];
      picked = picked === null ? null : state;
      press();
    });
  });
  box.addEventListener('far', () => { opened = null; });
  press();
  return h('div', { class: 'explorer-live' }, box, buttons.length > 0 && h('div', { class: 'explorer-states', role: 'group', 'aria-label': 'Show it' }, note('Show it'), buttons));
}
