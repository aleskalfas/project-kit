/* ---- making the page's pieces: text is always set as text, never read as markup ---- */
/* what there is of what was given, which may nest and hold what is left out */
const present = given => [given].flat(Infinity).filter(each => each !== null && each !== undefined && each !== false && each !== '');
const h = (tag, given, ...inside) => {
  const made = document.createElement(tag);
  for (const [name, value] of Object.entries(given || {})) {
    if (value === undefined || value === null || value === false) continue;
    if (name.startsWith('on')) made.addEventListener(name.slice(2), value);
    else made.setAttribute(name, value === true ? '' : value);
  }
  made.append(...present(inside));
  return made;
};

/* ---- the plain blocks every page shares: each a copy of the template the command put here ---- */
const templates = new Map([...document.querySelectorAll('template[data-block]')].map(each => [each.dataset.block, each.content]));
/* the block `name`, with each of its places, written `{words}`, filled with what `given` holds for it */
function block(name, given) {
  const made = document.importNode(templates.get(name), true).firstElementChild;
  const placeIn = text => {
    const place = text.match(/^\{(\w+)\}$/)?.[1];
    if (place && given[place] === undefined) throw new Error(`the block ${name} is given no ${place}`);
    return place;
  };
  for (const holder of [made, ...made.querySelectorAll('*')]) {        // listed before anything goes in, so no given word is read as a place
    for (const { name: attribute, value } of [...holder.attributes]) if (placeIn(value)) holder.setAttribute(attribute, given[placeIn(value)]);
    for (const text of [...holder.childNodes].filter(each => each.nodeType === Node.TEXT_NODE)) if (placeIn(text.data)) text.replaceWith(...present(given[placeIn(text.data)]));
  }
  return made;
}
const note = (...words) => block('note', { words });
const boxed = (title, ...held) => block('box', { held: [boxHead(title), held] });
const marked = (title, ...held) => block('box-marked', { held: [boxHead(title), held] });
const boxHead = title => h('h2', { class: 'explorer-box-head' }, title);
const listing = look => made => block(look, { entries: made.map(held => block('list-entry', { held })) });
const lines = listing('list-lines');
const items = listing('list-close');                                    // of what `item` gives, which brings its own room
/* a list of facts, each a name and what it holds; one that holds nothing is left out */
function facts(pairs) {
  const rows = pairs.filter(([, held]) => held && held.length !== 0).map(([name, held]) => block('fact', { name, held: h('div', { class: 'explorer-fact' }, held) }));
  return rows.length > 0 && block('facts-beside', { rows });
}

/* what is read, and a part of a page under its heading, which is `wide` where it holds drawings */
const read = (...held) => present(held).length > 0 && h('div', { class: 'explorer-read' }, held);
const section = (title, ...inside) => h('section', { class: 'explorer-section' }, h('h2', {}, title), ...inside);
const wide = (title, ...inside) => h('section', { class: 'explorer-section explorer-section-wide' }, h('h2', {}, title), ...inside);
const joined = (items, between = ', ') => items.flatMap((each, at) => (at ? [between, each] : [each]));

/* the one form of a thing in a list: its short name, which leads `to` its page from anywhere on the
   item, with its `marks`; its code; and below them what more to know, a line for each */
function item({ to, before, name, marks, code: known }, ...more) {
  const named = [h('b', { class: 'explorer-name-words' }, name), marks], told = present(more);
  return h('div', { class: 'explorer-item' },
    h('p', { class: 'explorer-name' }, before, to !== undefined ? h('a', { class: 'explorer-name-way', href: `#${to}` }, named) : named),
    told.length > 0 && h('div', { class: 'explorer-lines' }, told), known);
}
const cut = text => text && h('div', { class: 'explorer-cut' }, note(text));   // where the whole stands on the thing's own page
const whole = text => h('p', {}, text);
const group = (title, inside) => h('div', { class: 'explorer-group' }, h('h3', { class: 'explorer-group-head' }, title), inside);
const inside = held => h('div', { class: 'explorer-inside' }, held);
/* things that contain each other, each `made` by its id over those inside it */
const nested = (tree, made) => items(tree.map(({ id, inside: within }) => [made(id), within.length > 0 && inside(nested(within, made))]));

/* ---- the words before beside the words now, what differs marked ---- */
const LONGEST_COMPARED = 400;
function compared(before, now) {
  const a = before.split(/(\s+)/), b = now.split(/(\s+)/), changed = [a.map(() => true), b.map(() => true)];
  if (a.length <= LONGEST_COMPARED && b.length <= LONGEST_COMPARED) {
    /* same[i][j]: how many words the two still have in common from there on */
    const same = Array.from({ length: a.length + 1 }, () => new Uint16Array(b.length + 1));
    for (let i = a.length - 1; i >= 0; i--) for (let j = b.length - 1; j >= 0; j--) same[i][j] = a[i] === b[j] ? same[i + 1][j + 1] + 1 : Math.max(same[i + 1][j], same[i][j + 1]);
    for (let i = 0, j = 0; i < a.length && j < b.length;) {
      if (a[i] === b[j]) { changed[0][i++] = false; changed[1][j++] = false; } else if (same[i + 1][j] >= same[i][j + 1]) i++; else j++;
    }
  }
  const shown = (words, which, tag, kind) => words.map((word, at) => (which[at] && word.trim() ? h(tag, { class: kind }, word) : word));
  return beforeAndNow(before && shown(a, changed[0], 'del', 'explorer-gone'), now && shown(b, changed[1], 'ins', 'explorer-new'));
}
const beforeAndNow = (before, now) => h('div', { class: 'explorer-before-now' }, [['Before', before], ['After', now]].map(([title, held]) => block('box', { held: [h('h4', { class: 'explorer-side-name' }, title), h('p', {}, held || 'nothing')] })));
