/* ---- the list beside every page, and finding in it ---- */
const groups = document.querySelector('.explorer-groups'), find = document.querySelector('.explorer-find-words'), found = document.querySelector('.explorer-found'), main = document.querySelector('main');
const searched = id => [label(id), short(id), views[id]?.shows || '', views[id]?.kept?.id || '', ...(elements[id]?.former_names || []).map(plain), (sketches[id] || requests[id])?.question || ''].join(' ').toLowerCase();
const dot = id => lookOf.has(id) && [' ', h('i', { class: 'explorer-dot', title: `needs a look: ${whyLook(id)}` }, h('span', { class: 'explorer-unseen' }, 'needs a look'))];
/* a thing in this list, marked only where it needs a look, or struck through once retired */
function listed(id, name, ...more) {
  const made = thing(id, { name, marks: dot(id) }, ...more);
  made.dataset.find = searched(id);
  made.classList.toggle('explorer-item-old', Boolean(elements[id]?.retired || views[id]?.kept?.retired));
  return made;
}
const listedOf = kind => items(Object.keys(kind).map(id => listed(id)));
/* the views under the element each shows */
const ofNone = Object.keys(views).filter(id => !views[id].element);
const byElement = [...Object.entries(elements).map(([id, it]) => [label(id), it.views]), ['an element not held', ofNone]].filter(([, codes]) => codes.length)
  .map(([name, codes]) => group(capital(name), items(codes.map(id => listed(id, viewNamed(id), about(id))))));
for (const [name, inside, kind] of [['Elements', nested(data.tree, id => listed(id)), elements], ['Sketches', listedOf(sketches), sketches], ['Views', byElement, views], ['Requests', listedOf(requests), requests]])
  groups.append(h('section', {}, h('h2', { class: 'explorer-list-head' }, name, ' ', h('small', { class: 'explorer-list-many' }, Object.keys(kind).length)), inside));

const matches = () => [...groups.querySelectorAll('.explorer-item-found a')];
find.addEventListener('input', () => {
  const wanted = find.value.toLowerCase().split(/\s+/).filter(Boolean), finding = wanted.length > 0;
  for (const each of groups.querySelectorAll('.explorer-item')) each.classList.toggle('explorer-item-found', finding && wanted.every(word => each.dataset.find.includes(word)));
  for (const each of groups.querySelectorAll('li, section, .explorer-group')) each.hidden = finding && !each.querySelector('.explorer-item-found');
  groups.classList.toggle('explorer-finding', finding);
  found.replaceChildren(...present(finding && note(matches().length ? `${matches().length} found` : 'Nothing has that name')));
});
find.addEventListener('keydown', event => { if (event.key === 'Enter') matches()[0]?.click(); });

const overviews = { history: ['History', historyPage], looks: ['Needs a look', looksPage] };
document.querySelector('.explorer-overviews').append(...Object.entries(overviews).map(([at, [name]]) => h('a', { class: 'explorer-overview', href: `#${at}` }, name, at === 'looks' && data.looks.length > 0 && [' ', h('b', { class: 'explorer-count' }, data.looks.length)])));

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
  return [title('Nothing is here', 'The product’s files hold nothing called ', h('code', {}, at), '.'), 'Nothing is here'];
}
function show(moved) {
  forgetFrames();
  if (moved) closeList();
  const at = keyOf(address()), [shown, name] = pageAt(at), here = `#${versions.get(at)?.sketch || at}`;
  main.replaceChildren(h('div', { class: 'explorer-page' }, shown));
  document.title = `${capital(name)} · Sketch explorer`;
  for (const each of document.querySelectorAll('.explorer-list [aria-current], .explorer-overviews [aria-current]')) each.removeAttribute('aria-current');
  const current = at && document.querySelector(`.explorer-list a[href="${CSS.escape(here)}"], .explorer-overviews a[href="${CSS.escape(here)}"]`);
  if (current) { current.setAttribute('aria-current', 'page'); current.scrollIntoView({ block: 'nearest' }); }
  toPlace();
  if (moved) main.focus({ preventScroll: true });
}

/* going back returns to where the page stood, its folds as they were: this place is kept with the address, once scrolling and folding rest */
const RESTS = 200;
window.history.scrollRestoration = 'manual';
const folds = () => [...main.querySelectorAll('details')];
/* measured from the page's own top, since the list above it may be open or closed by then */
const scrolled = () => scrollY - main.offsetTop;
const keepPlace = () => window.history.replaceState({ ...window.history.state, y: scrolled(), folds: folds().map(each => each.open) }, '');
function toPlace() {
  const kept = window.history.state;
  if (kept?.folds) folds().forEach((each, at) => { each.open = kept.folds[at]; });
  scrollTo(0, kept?.y === undefined ? 0 : kept.y + main.offsetTop);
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
  closeList();
  toPlace();
}
document.querySelector('[data-skip]').addEventListener('click', event => { event.preventDefault(); main.focus(); });
onPhone.addEventListener('change', () => show(false));
show(false);
followHistory();
