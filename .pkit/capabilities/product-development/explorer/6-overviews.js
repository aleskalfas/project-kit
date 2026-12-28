/* ---- the overviews ---- */
const title = text => h('div', { class: 'heading' }, h('h1', {}, text));
const lead = words => h('p', { class: 'lead' }, words);
const looksPage = () => [title('What needs a look'), data.looks.length
  ? [lead(said('Each of these rests on something that changed since. They stand in the order `pkit product status` gives.')), h('ol', { class: 'looks' }, data.looks.map(each => h('li', {}, thing(each.id, {}, line(capital(each.kind))), reasons(keyOf(each.id)))))]
  : lead('Nothing does.')];
const historyPage = () => [title('History'), events.length ? h('div', { class: 'brief' }, timeline(events)) : lead('Nothing has happened yet.')];

const count = (many, one, several) => `${many || 'no'} ${many === 1 ? one : several}`;
function elementItem(id) {
  const it = elements[id];
  return thing(id, {}, about(id), line(`${capital(count(it.views.length, 'view', 'views'))} · ${count(it.shown_in.filter(each => each.latest).length, 'sketch', 'sketches')}`));
}
const sketchCard = id => h('article', { class: 'card' }, thing(id, {}, about(id)), sketches[id].versions.length ? sketchFrame(sketches[id].versions.at(-1).id) : lacking('It holds no version.'));
function startPage() {
  return [
    title(capital(plain(product))),
    lead('Everything this product’s sketches are made of: its elements, the sketches that show them, and the requests they were drawn for. Every name leads to a page of its own.'),
    data.looks.length > 0 && h('div', { class: 'box look-box' }, h('h2', {}, h('a', { href: '#looks' }, 'Needs a look')), items(data.looks.map(each => thing(each.id, {}, line(capital(each.kind)))))),
    section('Sketches', Object.keys(sketches).length ? h('div', { class: 'cards' }, Object.keys(sketches).map(sketchCard)) : none('Nothing has been sketched yet.')),
    section('Elements', data.tree.length ? nested(data.tree, elementItem) : none('No element is written yet.')),
    section('Requests', Object.keys(requests).length ? items(Object.keys(requests).map(id => thing(id, {}, about(id)))) : none('No sketch has been asked for yet.')),
  ];
}
