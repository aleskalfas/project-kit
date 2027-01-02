/* Which layer is on and which picture is shown, and the page's start. */
const layers = [...document.querySelectorAll('[data-layer].sketch-layers-layer')];
const captions = [...document.querySelectorAll('.sketch-layers-caption')], steps = [...document.querySelectorAll('[data-step]')];
const frames = captions.map(each => each.dataset.in);

function show(layer) {
  shut();
  here.layer = layer;
  pageOf.dataset.layer = layer;
  for (const each of layers) each.setAttribute('aria-pressed', String(Number(each.dataset.layer) === layer));
  laid = '';
  if (here.gone) lostTheDrawing(); else if (here.told) later();
}
function stepTo(at) {
  shut();
  here.frame = frames[at];
  here.told = null;
  delete stage.dataset.placed;
  captions.forEach((each, i) => { each.hidden = i !== at; });
  document.querySelector('.sketch-layers-at').textContent = `${at + 1} of ${frames.length}`;
  for (const each of steps) each.disabled = !(at + Number(each.dataset.step) in frames);
  past = new Map();
  placed = new Map();
  laid = '';
  if (here.gone) lostTheDrawing(); else ask?.();
}
/* back from the section: to the first picture that shows the thing, where the one shown does not */
function backTo(key) {
  const own = [...document.querySelectorAll('template[data-box], template[data-card]')]
    .filter(each => (each.dataset.box || each.dataset.card) === key).map(each => each.dataset.in);
  const inFrame = frames.length && own.length && own[0] !== '' && !own.includes(here.frame) ? frames.indexOf(own[0]) : -1;
  if (inFrame >= 0) stepTo(inFrame);
  stage.scrollIntoView({ block: 'center' });
  boxNow(key)?.focus({ preventScroll: true });
}

let ask = null;
document.documentElement.classList.add('sketch-layers-works');
for (const each of layers) each.addEventListener('click', () => show(Number(each.dataset.layer)));
for (const each of steps) each.addEventListener('click', () => stepTo(frames.indexOf(here.frame) + Number(each.dataset.step)));
if (frames.length) stepTo(0);
show(here.layer);
ask = listen(() => here.frame, told => {
  here.told = told;
  if (here.gone) { here.gone = false; laid = ''; goneNote.hidden = true; }
  later();
}, lostTheDrawing);
new ResizeObserver(() => { if (here.told && !here.gone && !matchMedia('print').matches) later(); }).observe(stage.parentNode);
