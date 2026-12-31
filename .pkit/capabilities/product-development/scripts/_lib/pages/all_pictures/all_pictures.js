/* The one script of the page of all pictures: it searches and filters them, and opens the picture a
   link names. All else on the page works without it, by the fields `page_choices.py` writes, which
   it ticks as a person would. It writes counts as text, and no word as markup or as an address. */

const all = (what, within = document) => [...within.querySelectorAll(what)];
const one = (what, within = document) => within.querySelector(what);

/* --- words --------------------------------------------------------------------------------- */

/* The words of what somebody wrote, whatever their case and accents. */
const wordsOf = (said) => said.normalize('NFD').replace(/\p{M}|['’]/gu, '').toLowerCase()
  .split(/[^\p{L}\p{N}]+/u).filter(Boolean);

/* How an English plural ends, and its word then. */
const PLURALS = [
  [/ies$/, 'y'], [/(s|x|z|ch|sh|o)es$/, '$1'], [/ves$/, 'f'], [/ves$/, 'fe'], [/([^s])s$/, '$1'],
];

/* The words `word` may be the plural of. Three letters are the least a word keeps, so that `gas`
   stays whole. */
const singulars = (word) => PLURALS.filter(([ending]) => ending.test(word))
  .map(([ending, last]) => word.replace(ending, last)).filter((each) => each.length > 2);

const andSingulars = (words) => new Set(words.flatMap((word) => [word, ...singulars(word)]));

/* What a picture is found by: each word said of it, and each two or three that stand together, as
   one, since `hand wheel` is written `handwheel` too. */
function foundBy(said) {
  const phrases = said.split(' | ').map(wordsOf);
  const joined = phrases.flatMap((words) => words.flatMap((_, at) => [2, 3]
    .filter((many) => at + many <= words.length)
    .map((many) => words.slice(at, at + many).join(''))));
  return { words: [...andSingulars(phrases.flat())], joined: andSingulars(joined) };
}

/* Whether a picture is found by `word`, as a part of a word or as words joined. A plural finds the
   word itself, alone or at the end of a longer one. */
const isIn = ({ words, joined }, word) => words.some((each) => each.includes(word))
  || [word, ...singulars(word)].some((each) => joined.has(each))
  || singulars(word).some((each) => words.some((longer) => longer.endsWith(each)));

/* A label, or its numbers alone, is looked for whole. */
const LABEL = /^(?:pic-)?(\d+-\d+-\d+)$/i;

/* What tells whether a picture answers all that was `asked`. */
function asks(asked) {
  const given = asked.split(/\s+/).filter(Boolean);
  const labels = given.map((each) => LABEL.exec(each)?.[1]).filter(Boolean);
  const words = given.filter((each) => !LABEL.test(each)).flatMap(wordsOf);
  if (!labels.length && !words.length) return null;
  return (picture) => labels.every((each) => picture.label === `pic-${each}`)
    && words.every((each) => isIn(picture.by, each));
}

/* --- the page ------------------------------------------------------------------------------ */

const views = one('.all-pictures-views');
const finder = one('.all-pictures-finder');
const search = one('input', finder);
const filters = all('select', finder);
const clear = one('button', finder);
const none = document.getElementById('all-pictures-none');
const topics = all('.all-pictures-topic');
const reports = all('.all-pictures-report').map((held) => ({
  held, many: one('.all-pictures-of-many', held), count: all('.all-pictures-tile', held).length,
}));
const pictures = all('.all-pictures-tile').map((tile) => {
  const opens = one('input', tile), report = tile.closest('.all-pictures-report');
  return {
    tile,
    opens,
    report,
    label: opens.id.slice('open-'.length),
    by: foundBy(tile.dataset.words),
    of: {
      topic: [tile.closest('.all-pictures-topic').dataset.topic],
      report: [report.dataset.report],
      shown: [tile.dataset.shown],
      models: (tile.dataset.models ?? '').split(' '),
    },
  };
});

const said = (number) => (number === 1 ? '1 picture' : `${number} pictures`);

/* Show the pictures that answer what was asked and every filter, wherever they stand, or, with
   nothing asked, the page as it was. */
function find() {
  const answers = asks(search.value), wanted = filters.filter((each) => each.value);
  const finding = answers !== null || wanted.length > 0;
  const held = new Map(reports.map((each) => [each.held, 0]));
  let found = 0;
  for (const picture of pictures) {
    const fits = (answers === null || answers(picture))
      && wanted.every((each) => picture.of[each.name].includes(each.value));
    picture.tile.hidden = !fits;
    if (fits) {
      found += 1;
      held.set(picture.report, held.get(picture.report) + 1);
    } else if (picture.opens.checked) forgetOpen();
  }
  for (const report of reports) {
    const many = held.get(report.held);
    report.held.hidden = many === 0;
    report.many.textContent = finding ? `${many} of ${said(report.count)}` : '';
  }
  for (const topic of topics) topic.hidden = !all('.all-pictures-report:not([hidden])', topic).length;
  views.classList.toggle('all-pictures-finding', finding);
  clear.hidden = !finding;
  one('.all-pictures-found', finder).textContent = answer(finding, found, answers, wanted);
}

/* What the search came to, in words, with what to try where that is nothing. */
function answer(finding, found, answers, wanted) {
  if (!finding) return `Searches ${pictures.length === 1 ? 'the one picture' : `all ${said(pictures.length)}`}`;
  if (found) return `Found ${found} of ${said(pictures.length)}`;
  const fewer = answers ? ' Try fewer words, or another word for the same thing.' : '';
  return `Nothing found.${fewer}${wanted.length ? ' Or choose fewer filters.' : ''}`;
}

function forget() {
  search.value = '';
  for (const each of filters) each.value = '';
  find();
}

/* Bring a small picture to the top, so that the large one stands in sight right under it. */
const show = (tile) => tile.scrollIntoView({ block: 'start' });

/* The small picture whose large one stands open. */
let last = null;

/* Have no picture open, and none of their fields ticked: while one is, the keyboard's Tab stops at
   that one alone, and would pass by the pictures of the report that stands open. */
function forgetOpen() {
  none.checked = false;
  if (last) one('input', last).checked = false;
  last = null;
}

/* Close the open picture, and lead back to it small. */
function close() {
  const closed = last;
  forgetOpen();
  if (!closed) return;
  one('input', closed).focus({ preventScroll: true });
  show(closed);
}

document.addEventListener('change', ({ target }) => {
  if (target === none) close();
  else if (target.name === 'all-pictures-picture') {
    last = target.closest('.all-pictures-tile');
    show(last);
  } else if (target.name === 'all-pictures-view') {
    forgetOpen();
    scrollTo(0, 0);
  }
});

document.addEventListener('keydown', ({ key, target }) => {
  if (key === 'Escape' && last && target !== search) close();
});

/* Open the picture the page's address names, such as `#pic-1-2-14`, whatever was asked before. */
function follow() {
  const picture = pictures.find((each) => each.label === location.hash.slice(1));
  if (!picture) return;
  forget();
  one('input', picture.tile.closest('.all-pictures-topic')).checked = true;
  one('details', picture.report).open = true;
  picture.opens.checked = true;
  last = picture.tile;
  requestAnimationFrame(() => show(last));
}

/* A viewer that was handed the page as text would follow a link to a place on it to an address of
   the viewer's own. Naming the place on the page itself stays here everywhere. */
document.addEventListener('click', (event) => {
  const link = event.target.closest('a[href^="#"]');
  const place = link && document.getElementById(link.hash.slice(1));
  if (!place) return;
  event.preventDefault();
  if (location.hash === link.hash) place.scrollIntoView();
  else location.hash = place.id;
});

search.addEventListener('input', find);
for (const each of filters) each.addEventListener('change', find);
clear.addEventListener('click', () => { forget(); search.focus(); });
addEventListener('hashchange', follow);

one('.all-pictures-no-script').hidden = true;
finder.hidden = false;
find();
follow();
