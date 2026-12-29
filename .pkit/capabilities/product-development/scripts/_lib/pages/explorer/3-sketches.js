/* ---- the saved versions of the sketches: each in a frame on the page and, on a phone, large over the whole window ---- */
const sketchTitle = id => `Sketch: ${label(id)}`;

/* A sketch lays itself out by the window it has, and a box of a phone's width is as wide by its
   height as a computer's: its outline would stand beside the drawing and squeeze it. So on a phone,
   held either way, the box only shows the drawing, and the sketch is worked with large. */
const onPhone = matchMedia('(max-width: 700px), (max-height: 500px) and (pointer: coarse)');
const DRAWING_ALONE = '<style>.sketch-outline-button,.sketch-steps{display:none!important}:root{--sketch-bar:0px!important}</style>';

function preview(id) {
  const box = frame(sketchTitle(id), WIDE, () => pageOf(id) + DRAWING_ALONE);
  box.inert = true;
  return h('div', { class: 'explorer-preview', style: `--explorer-ratio:${WIDE}` }, box, h('button', { type: 'button', class: 'explorer-act', 'aria-label': `Open large: ${label(id)}`, onclick: event => openLarge(id, event.currentTarget) }, 'Open large'));
}

/* a saved version of a sketch, whose picked parts lead to their pages, or on a phone a preview that opens it large */
function sketchFrame(id) {
  if (!held(data.frames, id)) return lacking('This version’s page is not in the product’s files, or cannot be read.');
  return onPhone.matches ? preview(id)
    : frame(sketchTitle(id), WIDE, () => pageOf(id) + OFFERS_PAGES, made => told.set(made.contentWindow, openPicked));
}

/* a version of a sketch beside the one before it */
function beside(id) {
  const { sketch, at } = versions.get(id), all = sketches[sketch].versions;
  const side = (each, title) => h('figure', {}, h('figcaption', { class: 'explorer-pair-says' }, h('b', {}, title), ' ', link(each)), sketchFrame(each));
  return h('div', { class: 'explorer-pair' }, side(all[at - 1].id, 'Before'), side(id, at === all.length - 1 ? 'Now' : 'After'));
}

/* ---- large ---- */
const large = document.querySelector('.explorer-large'), largeName = large.querySelector('h2');
let shownLarge = null, openedFrom = null;
/* Runs in the sketch's own page, whose keys the page around it cannot hear. An Escape a script of
   the sketch's took for itself stays there. */
const tellEscape = () => addEventListener('keydown', event => { if (event.key === 'Escape' && !event.defaultPrevented) parent.postMessage({ escape: true }, '*'); });

/* whether the page under it is kept from scrolling */
const pageStill = still => document.documentElement.classList.toggle('explorer-still', still);
function showLarge(id) {
  largeName.textContent = capital(label(id));
  shownLarge = closed(sketchTitle(id), `${pageOf(id)}${OFFERS_PAGES}<script>(${tellEscape})()<\/script>`);
  large.append(shownLarge);
  large.showModal();
  pageStill(true);
}
/* it has a place of its own in the window's history, so that the phone's way back leaves it and not the page */
function openLarge(id, from) {
  openedFrom = from;
  keepPlace();
  showLarge(id);
  window.history.pushState({ y: scrolled(), large: id }, '');
}
/* every way out of it ends here */
large.addEventListener('close', () => {
  pageStill(false);
  shownLarge.remove();
  shownLarge = null;
  (openedFrom?.isConnected ? openedFrom : main).focus({ preventScroll: true });
  if (window.history.state?.large) window.history.back();
});
large.querySelector('button').addEventListener('click', () => large.close());
addEventListener('message', event => {
  if (!shownLarge || event.source !== shownLarge.contentWindow) return;
  if (event.data?.escape) large.close();
  else if (openPicked(event.data)) { openedFrom = main; large.close(); }    // its place in the history stays, for the way back
});
/* what is large follows the place in the window's history, on the way back, on the way forward and once loaded again */
function followHistory() {
  const id = window.history.state?.large;
  if (!id) large.close();
  else if (!large.open && held(data.frames, id)) showLarge(id);
}
addEventListener('popstate', followHistory);
