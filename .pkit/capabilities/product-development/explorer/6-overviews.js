/* ---- the overviews ---- */
const title = (text, ...lead) => h('div', { class: 'explorer-heading' }, h('h1', { class: 'explorer-title' }, text), lead.length > 0 && h('p', { class: 'explorer-lead' }, lead));
const needing = look => thing(look.id, {}, note(capital(look.kind)));
const looksPage = () => (data.looks.length
  ? [title('What needs a look', said('Each of these rests on something that changed since. They stand in the order `pkit product status` gives.')),
    read(h('ol', { class: 'explorer-looks' }, data.looks.map(each => h('li', { class: 'explorer-look' }, block('box', { held: h('div', { class: 'explorer-look-held' }, needing(each), reasons(keyOf(each.id))) })))))]
  : title('What needs a look', 'Nothing does.'));
const historyPage = () => (events.length ? [title('History'), read(h('div', { class: 'explorer-brief' }, timeline(events)))] : title('History', 'Nothing has happened yet.'));

const count = (many, one, several) => `${many || 'no'} ${many === 1 ? one : several}`;
function elementItem(id) {
  const it = elements[id];
  return thing(id, {}, about(id), note(`${capital(count(it.views.length, 'view', 'views'))} · ${count(it.shown_in.filter(each => each.latest).length, 'sketch', 'sketches')}`));
}
const sketchCard = id => h('article', { class: 'explorer-card' }, thing(id, {}, about(id)), sketches[id].versions.length ? sketchFrame(sketches[id].versions.at(-1).id) : lacking('It holds no version.'));
function startPage() {
  return [
    title(capital(plain(product)), 'Everything this product’s sketches are made of: its elements, the sketches that show them, and the requests they were drawn for. Every name leads to a page of its own.'),
    data.looks.length > 0 && read(marked(block('way-as-held', { address: '#looks', words: 'Needs a look' }), items(data.looks.map(needing)))),
    wide('Sketches', Object.keys(sketches).length ? h('div', { class: 'explorer-cards' }, Object.keys(sketches).map(sketchCard)) : note('Nothing has been sketched yet.')),
    section('Elements', data.tree.length ? nested(data.tree, elementItem) : note('No element is written yet.')),
    section('Requests', Object.keys(requests).length ? items(Object.keys(requests).map(id => thing(id, {}, about(id)))) : note('No sketch has been asked for yet.')),
  ];
}
