/* What the drawing's closed frame tells, and what it is asked. A sketch's own scripts run in there,
   so nothing it sends is believed: each message must come from that frame, be for the picture that
   is shown, and holds only numbers within their bounds under names this page knows. The rest is
   dropped. At worst a sketch misplaces a box or hides one, and the section under it names every thing. */
const pageOf = document.querySelector('.sketch-layers-page'), stage = document.querySelector('.sketch-layers-stage');
const drawn = stage.querySelector('iframe'), known = stage.dataset.known.split(' ').filter(Boolean);
const MOST = { instances: 6, words: 60 };

const isNumber = value => typeof value === 'number' && Number.isFinite(value);
const listOf = value => (Array.isArray(value) ? value : []);
/* left, top, width and height, and more such numbers up to `long`, each a share of the frame */
const isPlace = (value, long) => Array.isArray(value) && value.length === long
  && value.every(each => isNumber(each) && each >= -1 && each <= 2) && value[2] >= 0 && value[3] >= 0;
const inSight = ([left, top, width, height]) => left < 1 && top < 1 && left + width > 0 && top + height > 0;

/* what a message says of the picture `frame`, or null where it is not fit to be used */
function checked(message, frame) {
  if (typeof message !== 'object' || message === null || message.frame !== frame) return null;
  const { ratio, size } = message;
  if (!isNumber(ratio) || ratio < .1 || ratio > 8) return null;
  if (!Array.isArray(size) || size.length !== 2 || !size.every(isNumber)) return null;
  const places = new Map(), said = Object(message.places);
  for (const element of known) {
    if (!Object.hasOwn(said, element)) continue;
    const fair = listOf(said[element]).slice(0, MOST.instances).filter(each => isPlace(each, 6) && inSight(each));
    if (fair.length) places.set(element, fair);
  }
  const words = listOf(message.words).slice(0, MOST.words).filter(each => isPlace(each, 4) && inSight(each));
  return { ratio, size, places, words };
}

const post = message => drawn.contentWindow.postMessage(message, '*');     // the frame has no address to name

const ASK_EVERY = 4000, WAIT = 2500;                                       // ms
/* hears the frame for the picture `frameNow` names, and calls `heard` with what it says, or `gone`
   once it no longer answers, as one that moved away does */
function listen(frameNow, heard, gone) {
  let last = 0, asked = 0, lost = false;
  const ask = () => post({ frame: frameNow() });
  function expect() {
    const since = performance.now();
    ask();
    setTimeout(() => { if (last < since && !lost) { lost = true; gone(); } }, WAIT);
  }
  addEventListener('message', event => {
    if (event.source !== drawn.contentWindow || event.origin !== 'null') return;
    const message = checked(event.data, frameNow());
    if (message) {
      last = performance.now();
      lost = false;
      heard(message);
    } else if (!asked) asked = setTimeout(() => { asked = 0; ask(); }, 50);  // it may still tell of another picture
  });
  drawn.addEventListener('load', expect);
  setInterval(() => { if (!document.hidden && !lost) expect(); }, ASK_EVERY);
  expect();
  return ask;
}
function openAgain() {
  const page = drawn.srcdoc;
  drawn.srcdoc = '';
  drawn.srcdoc = page;
}
