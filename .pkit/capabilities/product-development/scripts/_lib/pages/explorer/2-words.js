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
const ofElement = view => (views[view].element ? label(views[view].element) : 'an element not held');
function label(id) {
  if (held(elements, id)) return plain(elements[id].name);
  if (held(sketches, id)) return plain(sketches[id].slug);
  if (versions.has(id)) return `${plain(sketches[versions.get(id).sketch].slug)}, version ${versions.get(id).number}`;
  if (held(requests, id)) return plain(requests[id].slug);
  if (held(views, id)) return `${ofElement(id)}${views[id].name ? `: ${capital(views[id].name)}` : ''}`;
  if (held(others, id)) return others[id].name || short(id);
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

const code = id => h('small', { class: 'explorer-id' }, short(id));
const tag = (text, title = null) => h('span', { class: title ? 'explorer-tag explorer-tag-look' : 'explorer-tag', title }, text);
const whyLook = id => [...lookOf.get(id).field.map(ofField), ...lookOf.get(id).reasons].join('\n').replaceAll('`', '');
const standing = id => held(views, id) && views[id].kept && tag(views[id].kept.retired ? 'retired' : 'kept');
const tags = id => [held(elements, id) && elements[id].retired && tag('retired'), held(requests, id) && requests[id].state !== 'fulfilled' && tag(plain(requests[id].state)), held(sketches, id) && sketches[id].set_aside && tag('set aside'), standing(id), lookOf.has(id) && tag('needs a look', whyLook(id))].filter(Boolean).flatMap(each => [' ', each]);

const notHeld = words => block('warning-in-line', { words: [words, ' (not held)'] });
/* a link to a thing, with its number and what to know of it; or, plainly, that the files lack it */
function link(named, text, look = 'explorer-link-way') {
  const id = named && keyOf(named);
  if (!id || !has(id)) return notHeld(id ? short(id) : 'one');
  const way = h('a', { class: look, href: id === product ? '#' : `#${id}` }, text || label(id));
  return id === product ? way : h('span', {}, way, ' ', code(id), ...tags(id));
}

/* what a list says of a thing below its name, where that says more than the name does */
const wordsOf = id => (held(elements, id) ? elements[id].purpose : held(views, id) ? views[id].shows : held(sketches, id) ? sketches[id].question : held(requests, id) ? requests[id].again?.asks || requests[id].question : null);
const inWordsOf = (words, from) => cut(from && words ? `Taken over from ${label(from)}: ${words}` : words);  // whose they are comes first, since the end is cut
const about = id => {
  const words = wordsOf(id);
  return words?.toLowerCase() !== views[id]?.name?.toLowerCase() && inWordsOf(words, elements[id]?.purpose_from);
};
/* a thing in a list, by its short name or the one `given`, over `more` to know, a line for each */
function thing(named, given = {}, ...more) {
  const id = named && keyOf(named);
  if (!id || !has(id)) return item({ name: given.name && capital(given.name), before: given.before, marks: [' ', notHeld(id ? short(id) : !given.name && 'One')] }, ...more);
  return item({ to: id === product ? '' : id, code: code(id), marks: tags(id), ...given, name: capital(given.name || label(id)) }, ...more);
}
const viewNamed = id => capital(views[id].name || 'no words for what it shows');
const briefly = ids => ids.length > 0 && items(ids.map(id => thing(id)));
const one = id => id && briefly([id]);
const kindLine = id => note(kindOf(id));
const serving = id => id && (id === product ? 'the product as a whole' : items([thing(id, {}, kindLine(id))]));

/* who decided a thing and when, and then why */
const decided = ({ by, at, why }) => [note([when(at), by && `by ${by}`].filter(Boolean).join(' · ')), why && note(`Why: ${why}`)];

/* words a command says, each id between backticks a link where the page holds it */
const said = words => words.split('`').map((each, at) => (at % 2 ? (has(keyOf(each)) ? link(each) : h('code', {}, each)) : each));
const reasons = id => [lookOf.get(id).field.length > 0 && items(lookOf.get(id).field.map(otherwise)), lookOf.get(id).reasons.length > 0 && lines(lookOf.get(id).reasons.map(said))];
