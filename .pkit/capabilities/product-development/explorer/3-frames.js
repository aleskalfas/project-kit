/* ---- live drawings, each in a closed frame of its own, there only while it is near the window ---- */
const NEAR = '400px', FAR = '3000px';
/* tells each box once it comes `within` that far of the window, or once it has left it */
const watcher = (within, comes) => new IntersectionObserver(seen => {
  for (const each of seen) if (each.isIntersecting === comes) each.target.dispatchEvent(new Event(comes ? 'near' : 'far'));
}, { rootMargin: within });
const watchers = [watcher(NEAR, true), watcher(FAR, false)];
let told = new Map();                                                  // by a frame's window, what hears of its state
addEventListener('message', event => { if (typeof event.data?.state === 'string') told.get(event.source)?.(event.data.state); });
function forgetFrames() { for (const each of watchers) each.disconnect(); told = new Map(); }

const pageOf = id => data.frames[id].join(data.shipped);
/* `opened` is told of the frame each time it is there */
function frame(id, title, ratio, opened) {
  const box = h('div', { class: 'frame', style: `--ratio:${ratio}` });
  let made = null;
  box.addEventListener('near', () => {
    if (made) return;
    made = h('iframe', { sandbox: 'allow-scripts', title });
    made.srcdoc = pageOf(id);
    box.append(made);
    opened?.(made);
  });
  box.addEventListener('far', () => { if (made) told.delete(made.contentWindow); made?.remove(); made = null; });
  for (const each of watchers) each.observe(box);
  return box;
}
const lacking = text => h('div', { class: 'frame lacking', style: `--ratio:${WIDE}` }, text);

/* a saved version of a sketch, as its file holds it */
const WIDE = 16 / 9;
const sketchFrame = id => (held(data.frames, id) ? frame(id, `Sketch: ${label(id)}`, WIDE) : lacking('This version’s page is not in the product’s files, or cannot be read.'));

/* a view, with a button for each state it declares */
function viewFrame(id) {
  const view = views[id];
  if (!held(data.frames, id)) return lacking('No saved page that places this view can be read.');
  let state = view.state || view.states[0], picked = null, opened = null;
  const buttons = view.states.map(each => h('button', { type: 'button', onclick: () => pick(each) }, plain(each)));
  const press = () => buttons.forEach((button, at) => button.setAttribute('aria-pressed', view.states[at] === state));
  const tell = () => opened.contentWindow.postMessage({ state: picked }, '*');
  const pick = each => { state = picked = each; press(); if (opened) tell(); };
  const box = frame(id, `View: ${label(id)}`, view.ratio, made => {
    opened = made;
    let first = true;
    told.set(made.contentWindow, now => {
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
  return h('div', { class: 'live' }, box, buttons.length > 0 && h('div', { class: 'states', role: 'group', 'aria-label': 'Show it' }, h('span', {}, 'Show it'), buttons));
}

/* a version of a sketch beside the one before it */
function beside(id) {
  const { sketch, at } = versions.get(id), all = sketches[sketch].versions;
  const side = (each, title) => h('figure', {}, h('figcaption', {}, h('b', {}, title), ' ', link(each)), sketchFrame(each));
  return h('div', { class: 'pair' }, side(all[at - 1].id, 'Before'), side(id, at === all.length - 1 ? 'Now' : 'After'));
}
