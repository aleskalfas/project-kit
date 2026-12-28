/* ---- the pieces the pages share ---- */
const cited = names => h('span', { class: 'path' }, plain(names.replace(/--/g, ' › ')));
const heading = (id, title) => h('div', { class: 'heading' }, h('p', { class: 'kind' }, kindOf(id)), h('h1', {}, capital(title || label(id)), ' ', code(id), ...tags(id)));
const look = id => lookOf.has(id) && h('div', { class: 'box look-box' }, h('h2', {}, 'Needs a look'), reasons(id));
const aside = id => sketches[id].set_aside && h('div', { class: 'box' }, h('h2', {}, 'Set aside'), decided(sketches[id].set_aside));
/* a behaviour note, by its request and its place there, over `more` facts of it, with why it was set aside, where it was */
function noteAt({ request, at }, ...more) {
  const given = requests[request].notes[at], made = versions.get(requests[request].made[0]), gone = made && sketches[made.sketch].notes_set_aside[given.number];
  return [item({ name: `Note ${given.number}`, marks: gone && [' ', tag('set aside')] }, whole(given.words), gone && decided(gone)), facts(more)];
}
const notesOf = (notes, absent) => (notes.length ? items(notes.map(each => noteAt(each, ['Names', briefly(requests[each.request].notes[each.at].elements)]))) : none(absent));
const drawing = ({ request, at }) => [...versions.values()].filter(version => version.notes.some(each => each.request === request && each.at === at)).map(version => version.id);
const annotations = given => items(given.map(each => item({ name: `Annotation ${each.number}` }, whole(each.words))));

/* parts as they nest, each under the part whose view holds it */
function inTree(parts) {
  const roots = [], above = [];
  for (const part of parts) {
    while (above.length && above.at(-1).part.depth >= part.depth) above.pop();
    const placed = { part, inside: [] };
    (above.at(-1)?.inside || roots).push(placed);
    above.push(placed);
  }
  return roots;
}
const partItems = placed => items(placed.map(({ part, inside }) => [
  thing(part.element, { name: plain(part.name) }, part.view && line('Drawn as ', link(part.view, viewNamed(keyOf(part.view))))),
  inside.length > 0 && partItems(inside)]));
/* a storyboard's parts by its frames */
function partTree(parts) {
  const frames = new Map();
  for (const placed of inTree(parts)) frames.set(placed.part.frame, [...(frames.get(placed.part.frame) || []), placed]);
  return [...frames].map(([frame, placed]) => (frame ? group(`Frame ${frame}`, partItems(placed)) : partItems(placed)));
}

/* ---- an element ---- */
function above(id) {
  const chain = [], seen = new Set([id]);
  for (let at = elements[id].container; at && !seen.has(at); at = elements[at]?.container) { chain.unshift(at); seen.add(at); }
  return chain;
}
const viewCard = id => h('article', { class: 'card' }, thing(id, { name: viewNamed(id) }, about(id)), viewFrame(id),
  views[id].kept?.retired && h('div', { class: 'decided' }, h('b', {}, 'Retired'), decided(views[id].kept.retired)), lookOf.has(id) && reasons(id));
/* those the person kept, which all hold at once, those they retired, and those nobody kept */
const isIn = { 'Its kept views': kept => kept && !kept.retired, 'Its retired views': kept => kept?.retired, 'Its views nobody kept': kept => !kept };
const viewsOf = codes => Object.entries(isIn).map(([name, is]) => [name, codes.filter(code => is(views[code].kept))]).filter(([, found]) => found.length)
  .map(([name, found]) => section(name, h('div', { class: 'cards' }, found.map(viewCard))));
/* a sketch by its latest version, and an earlier version by its own */
const place = ({ version, latest, parts }) => thing(latest ? versions.get(version).sketch : version, {}, !latest && line('An earlier version'), parts.map(each => line('As ', cited(each))));

function elementPage(id) {
  const it = elements[id], drawnIn = it.shown_in.length > 0;
  return [
    above(id).length > 0 && h('p', { class: 'chain' }, joined(above(id).map(each => h('a', { href: `#${each}` }, label(each))), ' › ')),
    heading(id), look(id),
    facts([['What it is for', it.purpose || 'Not written yet'], ['How it works', it.how_it_works || 'Not written yet'],
      ['Contained by', one(it.container)], ['Contains', briefly(it.contains)],
      ['Mark', it.mark === 'scene' ? 'scene, what is shown around the product' : 'product, a piece of what the product is'],
      ['Stands for', it.stands_for_id ? one(it.stands_for_id) : it.stands_for], ['Was called', it.former_names.length > 0 && items(it.former_names.map(each => item({ name: capital(plain(each)) })))]]),
    it.views.length ? viewsOf(it.views)
      : section('Its views', none(drawnIn ? 'No view draws it alone. The sketches below show it inside the view of another element.' : 'No sketch has drawn it yet.')),
    section('Shown by', drawnIn ? items(it.shown_in.map(place)) : none('No sketch shows it.')),
    section('Behaviour notes that name it', it.notes.length ? items(it.notes.map(each => noteAt(each, ['Asked in', one(each.request)], ['Drawn in', briefly(drawing(each))],
      ['Also names', briefly(requests[each.request].notes[each.at].elements.filter(named => named !== id))]))) : none('No note names it.')),
    it.asked_in.length > 0 && section('Asked for in', items(it.asked_in.map(each => thing(each, {}, about(each))))),
    it.named_by.length > 0 && section('Shaping points and product choices that name it', items(it.named_by.map(each => thing(each, {}, kindLine(each))))),
    history(id),
  ];
}

/* ---- a sketch, its latest version or an earlier one ---- */
function sketchPage(id, at) {
  const it = sketches[id], version = it.versions[at], latest = at === it.versions.length - 1;
  if (!version) return [heading(id), none('It holds no version.'), history(id)];
  const request = requests[version.request];
  return [
    heading(latest ? id : version.id), latest && look(id), latest && aside(id),
    !latest && h('p', { class: 'note' }, 'An earlier version, as it was saved then. ', link(id, 'The sketch now')),
    facts([['Question', it.question], ['Asked to change', request?.again?.asks], ['Serves', serving(it.serves)],
      ['Drawn for', one(version.request)], ['Drawn by', version.sketcher], ['Drawn at', when(version.at)],
      ['Not opened by the check', !version.opened && version.not_opened_because], ['Its page', h('code', {}, version.file)]]),
    sketchFrame(version.id),
    at > 0 && section(latest ? 'The version before, beside the one now' : 'The version before, beside this one', beside(version.id)),
    h('div', { class: 'two' },
      section('What it shows', version.parts.length ? partTree(version.parts) : none('It marks no part.')),
      h('div', {},
        section('Behaviour notes', notesOf(version.notes, 'It has no notes.')),
        version.annotations.length > 0 && section('Annotations', annotations(version.annotations.map(number => request?.annotations.find(each => each.number === number) || { number, words: '' }))),
        section('Versions', items([...it.versions].reverse().map(each => thing(each.id, { name: `Version ${each.number}` }, line(when(each.at)), each.request && line('For the request ', link(each.request)))))))),
    history(id),
  ];
}

/* ---- a view ---- */
function viewPage(id) {
  const it = views[id], kept = it.kept, stands = [...it.places.map(({ version, part }) => [version, part]), ...it.held_in.map(({ view, part }) => [view, part])];
  return [
    heading(id), look(id), kept?.retired && h('div', { class: 'box' }, h('h2', {}, 'Retired'), decided(kept.retired)), viewFrame(id),
    facts([['A view of', one(it.element) || link(it.element)], ['What it shows', it.shows], ['What nobody described', it.undescribed.length > 0 && h('ul', { class: 'told' }, it.undescribed.map(each => h('li', {}, each)))],
      ['Drawn for', one(it.request)], ['Drawn following', briefly(it.follows)], ['Changed from', briefly(it.changed_from)],
      ['Followed by', briefly(it.followed_by)], ['Changed into', briefly(it.changed_into)],
      ['Kept as', kept && h('code', {}, kept.id)], ['Kept from', kept?.came_from && (has(kept.came_from) ? one(kept.came_from) : h('code', {}, kept.came_from))],
      ['No new sketch may place it', kept?.barred && said(kept.barred)]]),
    section('Where it stands', stands.length ? items(stands.map(([at, part]) => thing(at, {}, line('As ', cited(part))))) : none('Nothing here places it.')),
    kept && history(id),
  ];
}

/* ---- a request ---- */
const answeredOf = {
  served: () => 'What the sketch serves',
  words: ({ element }) => ['The words of ', link(element)],
  place: ({ element }) => ['The place of ', link(element)],
  retired: ({ view }) => ['The view ', link(view), ', retired'],
  broken: () => 'Your mark that a change broke it',
};
const answered = each => item({ name: held(answeredOf, each.of) ? answeredOf[each.of](each) : each.of }, line(each.holds ? 'The drawing still holds' : 'The drawing changes'));
const again = ({ version, changed, afresh, answers, new_style }) => section('What changes', items([
  ...changed.map(each => [thing(each.element, {}, whole(each.words)), each.from.length > 0 && facts([['From', briefly(each.from)]])]),
  ...afresh.map(each => thing(each, {}, line('Drawn afresh'))),
  thing(version, { before: 'Every other view of ' }, line(new_style ? 'May be drawn anew, in the product’s style as it was then' : 'Stays as it is')),
]), answers.length > 0 && group('What had changed since the sketch was drawn', items(answers.map(answered))));
function requestPage(id) {
  const it = requests[id];
  return [
    heading(id),
    it.state === 'open' && h('div', { class: 'box' }, 'Nothing has been drawn for it yet.'),
    facts([['Asks for', `a ${it.kind}`], ['Draws again', one(it.again?.version)], ['Asked to change', it.again?.asks], ['Question', it.question], ['Serves', serving(it.serves)], ['What was drawn', briefly(it.made)]]),
    it.again && again(it.again),
    section('What to draw', items(it.elements.map(each => thing(each, {}, about(each)))), it.brings.length > 0 && group('Which brings with it', items(it.brings.map(each => thing(each, {}, about(each)))))),
    it.field_pictures.length > 0 && section('Field pictures the sketcher sees', items(it.field_pictures.map(each => item({ name: capital((each.id || 'a picture').split('--').at(-1)), code: h('small', { class: 'id' }, each.id) }, whole(each.words)))), h('p', { class: 'aside' }, 'They are here to study, and never shown on this page.')),
    it.annotations.length > 0 && section('Annotations asked for', annotations(it.annotations)),
    section('Behaviour notes', notesOf(it.notes.map((given, at) => ({ request: id, at })), it.again ? 'It adds none to those the sketch has.' : 'No note was given with it.')),
    it.made.length > 0 && section('What came of it', it.made.map(each => h('article', { class: 'card' }, thing(each), sketchFrame(each)))),
    history(id),
  ];
}

/* ---- a record of another kind, as far as the sketches touch it ---- */
function otherPage(id) {
  const it = others[id], serves = ([, each]) => each.serves === id;
  const served = [...Object.entries(requests).filter(serves), ...Object.entries(sketches).filter(serves)].map(([each]) => each);
  return [
    heading(id, it.words), look(id),
    facts([['State', it.state], ['Concerns', briefly(it.concerns)], ['Served by', briefly(served)], ['Everything it says', h('code', {}, `pkit product show ${id}`)]]),
  ];
}
