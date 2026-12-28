/* ---- making the page's pieces: text is always set as text, never read as markup ---- */
const h = (tag, given, ...inside) => {
  const made = document.createElement(tag);
  for (const [name, value] of Object.entries(given || {})) {
    if (value === undefined || value === null || value === false) continue;
    if (name.startsWith('on')) made.addEventListener(name.slice(2), value);
    else made.setAttribute(name, value === true ? '' : value);
  }
  made.append(...inside.flat(Infinity).filter(each => each !== null && each !== undefined && each !== false && each !== ''));
  return made;
};
const section = (title, ...inside) => h('section', {}, h('h2', {}, title), ...inside);
const joined = (items, between = ', ') => items.flatMap((each, at) => (at ? [between, each] : [each]));
const none = text => h('p', { class: 'note' }, text);

/* the one form of a thing in a list: its short name, which leads `to` its page from anywhere on the
   item, with its `marks`; its code; and below them, quiet, what more to know, a line for each */
const item = ({ to, before, name, marks, code: known }, ...lines) => h('div', { class: 'item' },
  h('p', { class: 'name' }, before, to !== undefined ? h('a', { href: `#${to}` }, h('b', {}, name), marks) : [h('b', {}, name), marks]),
  lines, known);
const line = (...inside) => h('p', { class: 'line' }, inside);
const cut = text => text && h('p', { class: 'line cut' }, text);         // where the whole stands on the thing's own page
const whole = text => h('p', { class: 'whole' }, text);
const items = made => h('ul', { class: 'items' }, made.map(each => h('li', {}, each)));
const group = (title, inside) => h('div', { class: 'group' }, h('h3', {}, title), inside);
/* things that contain each other, each `made` by its id over those inside it */
const nested = (tree, made) => items(tree.map(({ id, inside }) => [made(id), inside.length > 0 && nested(inside, made)]));

/* a list of facts, each a name and what it holds; one that holds nothing is left out */
const facts = pairs => h('dl', { class: 'facts' }, pairs.filter(([, held]) => held && held.length !== 0).map(([name, held]) => h('div', {}, h('dt', {}, name), h('dd', {}, held))));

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
  const marked = (words, which, tag) => words.map((word, at) => (which[at] && word.trim() ? h(tag, {}, word) : word));
  return beforeAndNow(before && marked(a, changed[0], 'del'), now && marked(b, changed[1], 'ins'));
}
const beforeAndNow = (before, now) => h('div', { class: 'before-now' }, [['Before', before], ['After', now]].map(([title, held]) => h('div', {}, h('h4', {}, title), h('p', {}, held || 'nothing'))));
