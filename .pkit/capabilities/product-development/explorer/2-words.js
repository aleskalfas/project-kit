/* ---- the document, and how the page speaks of what it holds ---- */
const data = JSON.parse(document.querySelector('[data-document]').textContent);
const { product, elements, requests, sketches, views, others, events } = data;
/* what the page holds a thing by: a kept view by its code, whether its own id names it or that */
const codeOf = new Map(Object.entries(views).flatMap(([code, view]) => (view.kept ? [[view.kept.id, code]] : [])));
const keyOf = id => codeOf.get(id) ?? id;
const lookOf = new Map(data.looks.map(look => [keyOf(look.id), look]));
const versions = new Map(Object.entries(sketches).flatMap(([id, sketch]) => sketch.versions.map((version, at) => [version.id, { ...version, sketch: id, at }])));
const held = (kind, id) => Object.hasOwn(kind, id);

const plain = text => String(text ?? '').replace(/-/g, ' ');
const capital = text => text.charAt(0).toUpperCase() + text.slice(1);

/* an id without the product and the words after its number, such as el-004 or sk-001 v2; a view's code whole */
const short = id => id.replace(/^.*?--/, '').replace(/^(?!vw-)([a-z]{2,3}-\d+)-.*?(?:--v(\d+))?$/, (all, numbered, version) => numbered + (version ? ` v${version}` : ''));
function label(id) {
  if (held(elements, id)) return plain(elements[id].name);
  if (held(sketches, id)) return plain(sketches[id].slug);
  if (versions.has(id)) return `${plain(sketches[versions.get(id).sketch].slug)}, version ${versions.get(id).number}`;
  if (held(requests, id)) return plain(requests[id].slug);
  if (held(views, id)) return `${views[id].element ? label(views[id].element) : 'an element not held'}${views[id].shows ? `: ${views[id].shows}` : ''}`;
  if (held(others, id)) return others[id].words || short(id);
  return id === product ? plain(id) : short(id);
}
function kindOf(id) {
  if (held(elements, id)) return 'Element';
  if (held(views, id)) return 'View';
  if (held(requests, id)) return 'Request';
  if (held(others, id)) return capital(others[id].kind);
  return capital((sketches[id] || sketches[versions.get(id)?.sketch])?.kind || 'sketch');
}
const has = id => [elements, sketches, requests, views, others].some(kind => held(kind, id)) || versions.has(id) || id === product;

const code = id => h('small', { class: 'id' }, short(id));
const tag = (text, cls = '', title = null) => h('span', { class: `tag ${cls}`, title }, text);
const whyLook = id => lookOf.get(id).reasons.join('; ').replaceAll('`', '');
const standing = id => held(views, id) && views[id].kept && tag(views[id].kept.retired ? 'retired' : 'kept');
const tags = id => [held(elements, id) && elements[id].retired && tag('retired'), held(requests, id) && requests[id].state !== 'fulfilled' && tag(plain(requests[id].state)), held(sketches, id) && sketches[id].set_aside && tag('set aside'), standing(id), lookOf.has(id) && tag('needs a look', 'look', whyLook(id))].filter(Boolean).flatMap(each => [' ', each]);

/* a link to a thing, with its number and what to know of it; or, plainly, that the files lack it */
function link(named, text) {
  const id = named && keyOf(named);
  if (!id || !has(id)) return h('span', { class: 'missing' }, id ? short(id) : 'one', ' (not held)');
  if (id === product) return h('a', { href: '#' }, text || label(id));
  return h('span', { class: 'link' }, h('a', { href: `#${id}` }, text || label(id)), ' ', code(id), ...tags(id));
}
const links = ids => joined(ids.map(id => link(id)));
const serving = id => id && (id === product ? 'the product as a whole' : [link(id), ` ${kindOf(id).toLowerCase()}`]);

/* a moment as its file writes it, to the minute, in the place it was written */
const day = at => (at || '').slice(0, 10);
const when = at => [day(at), (at || '').slice(11, 16)].filter(Boolean).join(' ');

/* who decided a thing, when and why */
const decided = ({ by, at, why }) => [when(at), by && `by ${by}`, why && `why: ${why}`].filter(Boolean).join(' · ');

/* words a command says, each id between backticks a link where the page holds it */
const said = words => words.split('`').map((each, at) => (at % 2 ? (has(keyOf(each)) ? link(each) : h('code', {}, each)) : each));
const reasons = id => list(lookOf.get(id).reasons.map(said), 'reasons');
