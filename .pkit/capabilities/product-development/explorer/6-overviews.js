/* ---- the overviews ---- */
const title = text => h('div', { class: 'heading' }, h('h1', {}, text));
const lead = words => h('p', { class: 'lead' }, words);
const looksPage = () => [title('What needs a look'), data.looks.length
  ? [lead(said('Each of these rests on something that changed since. They stand in the order `pkit product status` gives.')), h('ol', { class: 'looks' }, data.looks.map(each => h('li', {}, h('h2', {}, `${capital(each.kind)}: `, link(each.id)), reasons(keyOf(each.id)))))]
  : lead('Nothing does.')];
const historyPage = () => [title('History'), events.length ? timeline(events) : lead('Nothing has happened yet.')];

const rows = (tree, deep) => tree.flatMap(({ id, inside }) => {
  const it = elements[id], shown = it.shown_in.filter(each => each.latest).length;
  return [h('tr', {}, h('td', { style: `padding-left:${deep * 22 + 8}px` }, link(id)), h('td', {}, it.purpose), h('td', {}, it.views.length || '–'), h('td', {}, shown || '–')), ...rows(inside, deep + 1)];
});
const sketchCard = id => h('article', { class: 'card' }, h('h3', {}, link(id)), sketches[id].versions.length ? sketchFrame(sketches[id].versions.at(-1).id) : lacking('It holds no version.'), h('p', {}, sketches[id].question));
function startPage() {
  return [
    title(capital(plain(product))),
    lead('Everything this product’s sketches are made of: its elements, the sketches that show them, and the requests they were drawn for. Every name leads to a page of its own.'),
    data.looks.length > 0 && h('div', { class: 'box look-box' }, h('h2', {}, h('a', { href: '#looks' }, 'Needs a look')), list(data.looks.map(each => [`${capital(each.kind)}: `, link(each.id)]))),
    section('Sketches', Object.keys(sketches).length ? h('div', { class: 'cards' }, Object.keys(sketches).map(sketchCard)) : none('Nothing has been sketched yet.')),
    section('Elements', data.tree.length ? h('table', {}, h('thead', {}, h('tr', {}, ['Element', 'What it is for', 'Views', 'Sketches'].map(each => h('th', { scope: 'col' }, each)))), h('tbody', {}, rows(data.tree, 0))) : none('No element is written yet.')),
    section('Requests', Object.keys(requests).length ? list(Object.keys(requests).map(id => link(id))) : none('No sketch has been asked for yet.')),
  ];
}
