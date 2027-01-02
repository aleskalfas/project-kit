/* The card of a thing, a picture or the sketch as a whole: a copy of the template the page holds for
   it. It opens over the foot of the window, leads to the sources and is led back to from there. */
const card = document.querySelector('.sketch-layers-card');
let opener = null;                                                         // what the card was opened from

const boxNow = key => [...document.querySelectorAll('.sketch-layers-box')].find(each => each.dataset.to === key);
function shut() {
  here.picked = null;
  here.near = new Set();
  card.hidden = true;
  document.body.style.paddingBottom = '';
  if (here.told && !here.gone) drawLines();
  light();
}
function leave() {
  const key = here.picked;
  shut();
  (boxNow(key) || opener)?.focus({ preventScroll: true });
}
function pick(key, from) {
  if (here.picked === key) { leave(); return; }
  const template = templateOf('card', key);
  if (!template) return;
  here.picked = key;
  if (from && !card.contains(from)) opener = from;
  card.dataset.layer = here.layer;
  card.replaceChildren(template.content.cloneNode(true));
  /* what it acts on and what acts on it, each that is drawn */
  here.near = new Set([...card.querySelectorAll('[data-near]')].map(each => each.dataset.to));
  card.hidden = false;
  card.scrollTop = 0;
  document.body.style.paddingBottom = `${card.offsetHeight}px`;
  light();
  if (here.told && !here.gone) drawLines();
  card.querySelector('.sketch-layers-card-name').focus({ preventScroll: true });
  keepInSight();
}
/* the box of the open card stays in sight above it */
function keepInSight() {
  const box = boxNow(here.picked)?.getBoundingClientRect(), edge = card.getBoundingClientRect().top - 12;
  if (box && box.bottom > edge) scrollBy({ top: Math.min(box.bottom - edge, box.top - 12) });
}

const keyOf = element => element.closest('[data-to]')?.dataset.to;
document.addEventListener('click', event => {
  const pressed = event.target.closest?.('button, a');
  if (!pressed) return;
  const { dataset } = pressed;
  if (pressed.classList.contains('sketch-layers-shut')) leave();
  else if ('state' in dataset) post({ state: { element: dataset.of, to: dataset.state } });
  else if ('again' in dataset) openAgain();
  else if ('go' in dataset) {
    event.preventDefault();
    const to = document.getElementById(pressed.hash.slice(1));
    shut();
    to.tabIndex = -1;
    to.scrollIntoView({ block: 'start' });
    to.focus({ preventScroll: true });
  } else if ('back' in dataset) {
    event.preventDefault();
    backTo(dataset.back);
  } else if (keyOf(pressed)) {
    if ('picture' in dataset && dataset.picture !== here.frame) stepTo(frames.indexOf(dataset.picture));
    pick(keyOf(pressed), pressed);
  }
});
addEventListener('keydown', event => { if (event.key === 'Escape' && here.picked !== null) leave(); });
