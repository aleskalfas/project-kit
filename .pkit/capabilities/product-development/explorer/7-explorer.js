/* ---- the list beside every page, and finding in it ---- */
const groups = document.querySelector('.groups'), find = document.querySelector('#find'), found = document.querySelector('.found'), main = document.querySelector('main');
const searched = id => [label(id), short(id), views[id]?.shows || '', views[id]?.kept?.id || '', ...(elements[id]?.former_names || []).map(plain), (sketches[id] || requests[id])?.question || ''].join(' ').toLowerCase();
const dot = id => lookOf.has(id) && [' ', h('i', { class: 'dot', title: `needs a look: ${whyLook(id)}` }, h('span', { class: 'unseen' }, 'needs a look'))];
/* a thing in this list, marked only where it needs a look, or struck through once retired */
function listed(id, name, ...lines) {
  const made = thing(id, { name, marks: dot(id) }, ...lines);
  made.dataset.find = searched(id);
  made.classList.toggle('old', Boolean(elements[id]?.retired || views[id]?.kept?.retired));
  return made;
}
const listedOf = kind => items(Object.keys(kind).map(id => listed(id)));
/* the views under the element each shows */
const ofNone = Object.keys(views).filter(id => !views[id].element);
const byElement = [...Object.entries(elements).map(([id, it]) => [label(id), it.views]), ['an element not held', ofNone]].filter(([, codes]) => codes.length)
  .map(([name, codes]) => group(capital(name), items(codes.map(id => listed(id, viewNamed(id), about(id))))));
for (const [name, inside, kind] of [['Elements', nested(data.tree, id => listed(id)), elements], ['Sketches', listedOf(sketches), sketches], ['Views', byElement, views], ['Requests', listedOf(requests), requests]])
  groups.append(h('section', {}, h('h2', {}, name, ' ', h('small', {}, Object.keys(kind).length)), inside));

const matches = () => [...groups.querySelectorAll('li.match > .item a')];
find.addEventListener('input', () => {
  const wanted = find.value.toLowerCase().split(/\s+/).filter(Boolean), items = [...groups.querySelectorAll('li')];
  for (const each of items) each.classList.toggle('match', wanted.length > 0 && wanted.every(word => each.firstElementChild.dataset.find.includes(word)));
  for (const each of [...items, ...groups.querySelectorAll('section, .group')]) each.hidden = wanted.length > 0 && !each.matches('.match') && !each.querySelector('.match');
  groups.classList.toggle('finding', wanted.length > 0);
  found.textContent = !wanted.length ? '' : matches().length ? `${matches().length} found` : 'Nothing has that name';
});
find.addEventListener('keydown', event => { if (event.key === 'Enter') matches()[0]?.click(); });

const overviews = { history: ['History', historyPage], looks: ['Needs a look', looksPage] };
document.querySelector('.overviews').append(...Object.entries(overviews).map(([at, [name]]) => h('a', { href: `#${at}` }, name, at === 'looks' && data.looks.length > 0 && [' ', h('b', { class: 'count' }, data.looks.length)])));

/* ---- one page at a time, by the address after # ---- */
function address() {
  const written = location.hash.slice(1);
  try { return decodeURIComponent(written); } catch { return written; }   // a `%` that begins no letter's code
}
function pageAt(at) {
  if (!at) return [startPage(), plain(product)];
  if (held(overviews, at)) return [overviews[at][1](), overviews[at][0]];
  if (held(elements, at)) return [elementPage(at), label(at)];
  if (held(sketches, at)) return [sketchPage(at, sketches[at].versions.length - 1), label(at)];
  if (versions.has(at)) return [sketchPage(versions.get(at).sketch, versions.get(at).at), label(at)];
  if (held(views, at)) return [viewPage(at), label(at)];
  if (held(requests, at)) return [requestPage(at), label(at)];
  if (held(others, at)) return [otherPage(at), label(at)];
  return [[title('Nothing is here'), h('p', { class: 'lead' }, 'The product’s files hold nothing called ', h('code', {}, at), '.')], 'Nothing is here'];
}
function show(moved) {
  forgetFrames();
  const at = keyOf(address()), [inside, name] = pageAt(at), here = `#${versions.get(at)?.sketch || at}`;
  main.replaceChildren(h('div', {}, inside));
  document.title = `${capital(name)} · Sketch explorer`;
  for (const each of document.querySelectorAll('.list [aria-current], .overviews [aria-current]')) each.removeAttribute('aria-current');
  const current = at && document.querySelector(`.list a[href="${CSS.escape(here)}"], .overviews a[href="${CSS.escape(here)}"]`);
  if (current) { current.setAttribute('aria-current', 'page'); current.scrollIntoView({ block: 'nearest' }); }
  toPlace();
  if (moved) main.focus({ preventScroll: true });
}

/* going back returns to where the page stood, its folds as they were: this place is kept with the address, once scrolling and folding rest */
const RESTS = 200;
window.history.scrollRestoration = 'manual';
const folds = () => [...main.querySelectorAll('details')];
const keepPlace = () => window.history.replaceState({ ...window.history.state, y: scrollY, folds: folds().map(each => each.open) }, '');
function toPlace() {
  const kept = window.history.state;
  if (kept?.folds) folds().forEach((each, at) => { each.open = kept.folds[at]; });
  scrollTo(0, kept?.y || 0);
}
let resting;
function keepOnceResting() { clearTimeout(resting); resting = setTimeout(keepPlace, RESTS); }
addEventListener('scroll', keepOnceResting);
main.addEventListener('toggle', keepOnceResting, true);                // a fold's own event does not bubble
addEventListener('popstate', toPlace);                                 // a way back within one page changes no address
addEventListener('hashchange', () => { clearTimeout(resting); show(true); });
/* opens a page at its top, with a place of its own in the history even where it is the page shown now */
function goTo(id) {
  keepPlace();
  if (keyOf(address()) !== id) { location.hash = id; return; }
  window.history.pushState(null, '');
  toPlace();
}
document.querySelector('[data-skip]').addEventListener('click', event => { event.preventDefault(); main.focus(); });
onPhone.addEventListener('change', () => show(false));
show(false);
followHistory();
