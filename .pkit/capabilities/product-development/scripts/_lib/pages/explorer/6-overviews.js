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
  return thing(id, {}, about(id), it.kind_of && note('A kind of ', link(it.kind_of)), comesBriefly(it.origin), note(`${capital(count(it.views.length, 'view', 'views'))} · ${count(it.shown_in.filter(each => each.latest).length, 'sketch', 'sketches')}`));
}
const sketchCard = id => h('article', { class: 'explorer-card' }, thing(id, {}, about(id), isAlone(sketches[id].versions.at(-1)), unread(sketches[id].versions.at(-1))), sketches[id].versions.length ? sketchFrame(sketches[id].versions.at(-1).id) : lacking('It holds no version.'));
/* the pictures the research kept, none of which is here: how many, and how to see them on the computer and away from it */
function picturesKept({ many, page }) {
  const command = h('code', {}, 'pkit product research show-pictures ', h('span', { class: 'explorer-option' }, `--product ${product}`));
  return boxed('Pictures from research', h('div', { class: 'explorer-pictures' },
    whole(`The research reports of this product keep ${count(many, 'picture', 'pictures')}.`),
    page ? block('way', { address: page, words: many === 1 ? 'See the picture' : 'See all the pictures' })
      : [whole(`To see ${many === 1 ? 'it' : 'them all on one page'}, run this on the computer:`), whole(command)],
    note(page && 'This link works on the computer. ', 'On a phone, ask the guide for the page of all pictures, and it sends it to you.')));
}
function startPage() {
  const drawn = Object.keys(sketches);
  return [
    title(capital(plain(product)), drawn.length
      ? 'Everything this product’s sketches are made of: its elements, the sketches that show them, and the requests they were drawn for. Every name leads to a page of its own.'
      : 'This product has no sketch yet. Once one is drawn, it shows here, with the elements in it and the request it was drawn for.'),
    data.pictures.many > 0 && read(picturesKept(data.pictures)),
    data.looks.length > 0 && read(marked(block('way-as-held', { address: '#looks', words: 'Needs a look' }), items(data.looks.map(needing)))),
    drawn.length > 0 && wide('Sketches', h('div', { class: 'explorer-cards' }, drawn.map(sketchCard))),
    section('Elements', data.tree.length ? nested(data.tree, elementItem) : note('No element is written yet.')),
    data.left_out.length > 0 && section('Left out on purpose', leftOut(data.left_out)),
    section('Requests', Object.keys(requests).length ? items(Object.keys(requests).map(id => thing(id, {}, about(id)))) : note('No sketch has been asked for yet.')),
  ];
}
