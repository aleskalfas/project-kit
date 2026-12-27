/* ---- the list beside every page, and finding in it ---- */
const groups = document.querySelector('.groups'), find = document.querySelector('#find'), found = document.querySelector('.found'), main = document.querySelector('main');
const searched = id => [label(id), short(id), views[id]?.kept?.id || '', ...(elements[id]?.former_names || []).map(plain), (sketches[id] || requests[id])?.question || ''].join(' ').toLowerCase();
const item = (id, inside = []) => h('li', { 'data-find': searched(id) },
  h('a', { href: `#${id}`, class: elements[id]?.retired || views[id]?.kept?.retired ? 'old' : '' }, h('span', {}, label(id)), lookOf.has(id) && h('i', { class: 'dot', title: `needs a look: ${whyLook(id)}` }, h('span', { class: 'unseen' }, 'needs a look')), code(id)),
  inside.length > 0 && h('ul', {}, inside));
const branch = ({ id, inside }) => item(id, inside.map(branch));
const itemsOf = kind => Object.keys(kind).map(id => item(id));
for (const [name, items, count] of [['Elements', data.tree.map(branch), Object.keys(elements).length], ['Sketches', itemsOf(sketches)], ['Views', itemsOf(views)], ['Requests', itemsOf(requests)]])
  groups.append(h('section', {}, h('h2', {}, name, ' ', h('small', {}, count ?? items.length)), h('ul', {}, items)));

const matches = () => [...groups.querySelectorAll('li.match > a')];
find.addEventListener('input', () => {
  const wanted = find.value.toLowerCase().split(/\s+/).filter(Boolean), items = [...groups.querySelectorAll('li')];
  for (const each of items) each.classList.toggle('match', wanted.length > 0 && wanted.every(word => each.dataset.find.includes(word)));
  for (const each of [...items, ...groups.querySelectorAll('section')]) each.hidden = wanted.length > 0 && !each.matches('.match') && !each.querySelector('.match');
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
  scrollTo(0, window.history.state?.y || 0);
  if (moved) main.focus({ preventScroll: true });
}

/* going back returns to where the page stood: its place is kept with the address, once scrolling rests */
const RESTS = 200;
window.history.scrollRestoration = 'manual';
let resting;
addEventListener('scroll', () => { clearTimeout(resting); resting = setTimeout(() => window.history.replaceState({ y: scrollY }, ''), RESTS); });
addEventListener('hashchange', () => { clearTimeout(resting); show(true); });
document.querySelector('[data-skip]').addEventListener('click', event => { event.preventDefault(); main.focus(); });
show(false);
