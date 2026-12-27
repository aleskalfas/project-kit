/* ---- the pieces the pages share ---- */
const cited = names => h('span', { class: 'path' }, plain(names.replace(/--/g, ' › ')));
const heading = (id, title) => h('div', { class: 'heading' }, h('p', { class: 'kind' }, kindOf(id)), h('h1', {}, capital(title || label(id)), ' ', code(id), ...tags(id)));
const look = id => lookOf.has(id) && h('div', { class: 'box look-box' }, h('h2', {}, 'Needs a look'), reasons(id));
const note = (given, ...more) => h('blockquote', {}, h('p', {}, given.words), h('footer', {}, joined(more.filter(Boolean), ' · ')));
const aside = id => sketches[id].set_aside && h('div', { class: 'box' }, h('h2', {}, 'Set aside'), h('p', {}, decided(sketches[id].set_aside)));
/* a behaviour note, by its request and its place there, with why it was set aside, where it was */
function noteAt({ request, at }, ...more) {
  const given = requests[request].notes[at], made = versions.get(requests[request].made[0]), gone = made && sketches[made.sketch].notes_set_aside[given.number];
  return note(given, ...more, gone && [tag('set aside'), ' ', decided(gone)]);
}
const notesOf = (notes, absent) => (notes.length ? notes.map(each => { const given = requests[each.request].notes[each.at]; return noteAt(each, `note ${given.number}`, ['names ', links(given.elements)]); }) : none(absent));
const drawing = ({ request, at }) => [...versions.values()].filter(version => version.notes.some(each => each.request === request && each.at === at)).map(version => version.id);
const annotations = given => list(given.map(each => `${each.number}. ${each.words}`));

/* parts as they nest, each under the part whose view holds it, a storyboard's by its frames */
function partTree(parts, at = 0, depth = 0) {
  const items = [];
  while (at < parts.length && parts[at].depth >= depth) {
    const part = parts[at++], inside = [];
    if (parts[at]?.depth > depth) { const [tree, on] = partTree(parts, at, depth + 1); inside.push(tree); at = on; }
    const frame = depth === 0 && part.frame;
    items.push(h('li', {}, frame && h('span', { class: 'aside' }, `frame ${frame}: `), link(part.element, plain(part.name)), part.view && h('span', { class: 'aside' }, ' drawn by ', h('a', { href: `#${part.view}` }, part.view), ...tags(part.view)), inside));
  }
  return [h('ul', { class: 'tree' }, items), at];
}

/* ---- an element ---- */
function above(id) {
  const chain = [], seen = new Set([id]);
  for (let at = elements[id].container; at && !seen.has(at); at = elements[at]?.container) { chain.unshift(at); seen.add(at); }
  return chain;
}
const viewCard = id => h('article', { class: 'card' }, h('h3', {}, link(id, capital(views[id].shows || 'With no words for what it shows'))), viewFrame(id),
  views[id].kept?.retired && h('p', {}, 'Retired ', decided(views[id].kept.retired)), lookOf.has(id) && reasons(id));
/* those the person kept, which all hold at once, those they retired, and those nobody kept */
const isIn = { 'Its kept views': kept => kept && !kept.retired, 'Its retired views': kept => kept?.retired, 'Its views nobody kept': kept => !kept };
const viewsOf = codes => Object.entries(isIn).map(([name, is]) => [name, codes.filter(code => is(views[code].kept))]).filter(([, found]) => found.length)
  .map(([name, found]) => section(name, h('div', { class: 'cards' }, found.map(viewCard))));
/* a sketch by its latest version, and an earlier version by its own */
const place = ({ version, latest, parts }) => [link(latest ? versions.get(version).sketch : version), !latest && ' an earlier version', h('span', { class: 'aside' }, ' as ', joined(parts.map(cited)))];

function elementPage(id) {
  const it = elements[id], drawnIn = it.shown_in.length > 0;
  return [
    above(id).length > 0 && h('p', { class: 'chain' }, joined(above(id).map(each => link(each)), ' › ')),
    heading(id), look(id),
    facts([['What it is for', it.purpose || 'Not written yet'], ['How it works', it.how_it_works || 'Not written yet'],
      ['Contained by', it.container && link(it.container)], ['Contains', links(it.contains)],
      ['Mark', it.mark === 'scene' ? 'scene, what is shown around the product' : 'product, a piece of what the product is'],
      ['Stands for', it.stands_for_id ? link(it.stands_for_id) : it.stands_for], ['Was called', it.former_names.map(plain).join(', ')]]),
    it.views.length ? viewsOf(it.views)
      : section('Its views', none(drawnIn ? 'No view draws it alone. The sketches below show it inside the view of another element.' : 'No sketch has drawn it yet.')),
    section('Shown by', drawnIn ? list(it.shown_in.map(place)) : none('No sketch shows it.')),
    section('Behaviour notes that name it', it.notes.length ? it.notes.map(each => {
      const also = requests[each.request].notes[each.at].elements.filter(named => named !== id), drawn = drawing(each);
      return noteAt(each, ['asked in ', link(each.request)], drawn.length > 0 && ['drawn in ', links(drawn)], also.length > 0 && ['also names ', links(also)]);
    }) : none('No note names it.')),
    it.asked_in.length > 0 && section('Asked for in', list(it.asked_in.map(each => link(each)))),
    it.named_by.length > 0 && section('Shaping points and product choices that name it', list(it.named_by.map(each => [link(each), ` ${kindOf(each).toLowerCase()}`]))),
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
      ['Drawn for', version.request && link(version.request)], ['Drawn by', [version.sketcher, when(version.at)].filter(Boolean).join(', ')],
      ['Not opened by the check', !version.opened && version.not_opened_because], ['Its page', h('code', {}, version.file)]]),
    sketchFrame(version.id),
    at > 0 && section(latest ? 'The version before, beside the one now' : 'The version before, beside this one', beside(version.id)),
    h('div', { class: 'two' },
      section('What it shows', version.parts.length ? partTree(version.parts)[0] : none('It marks no part.')),
      h('div', {},
        section('Behaviour notes', notesOf(version.notes, 'It has no notes.')),
        version.annotations.length > 0 && section('Annotations', annotations(version.annotations.map(number => request?.annotations.find(each => each.number === number) || { number, words: '' }))),
        section('Versions', list([...it.versions].reverse().map(each => [link(each.id, `Version ${each.number}`), ` ${when(each.at)}`, each.request && [', for the request ', link(each.request)]]))))),
    history(id),
  ];
}

/* ---- a view ---- */
function viewPage(id) {
  const it = views[id], kept = it.kept, stands = [...it.places.map(({ version, part }) => [version, part]), ...it.held_in.map(({ view, part }) => [view, part])];
  return [
    heading(id), look(id), kept?.retired && h('div', { class: 'box' }, h('h2', {}, 'Retired'), h('p', {}, decided(kept.retired))), viewFrame(id),
    facts([['A view of', link(it.element)], ['What it shows', it.shows], ['What nobody described', it.undescribed.join(', ')], ['Drawn for', it.request && link(it.request)], ['Drawn following', links(it.follows)], ['Changed from', links(it.changed_from)],
      ['Followed by', links(it.followed_by)], ['Changed into', links(it.changed_into)],
      ['Kept as', kept && h('code', {}, kept.id)], ['Kept from', kept?.came_from && (has(kept.came_from) ? link(kept.came_from) : h('code', {}, kept.came_from))],
      ['No new sketch may place it', kept?.barred && said(kept.barred)]]),
    section('Where it stands', stands.length ? list(stands.map(([at, part]) => [link(at), h('span', { class: 'aside' }, ' as ', cited(part))])) : none('Nothing here places it.')),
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
const answered = each => [held(answeredOf, each.of) ? answeredOf[each.of](each) : each.of, each.holds ? ': the drawing still holds' : ': the drawing changes'];
const again = ({ version, changed, afresh, answers, new_style }) => section('What changes', list([
  ...changed.map(each => [link(each.element), `: ${each.words} `, h('span', { class: 'aside' }, 'from ', joined(each.from.map(view => link(view))))]),
  ...afresh.map(each => [link(each), ', drawn afresh']),
  ['Every other view of ', link(version), new_style ? ' may be drawn anew, in the product’s style as it was then' : ' stays as it is'],
]), answers.length > 0 && [h('h3', {}, 'What had changed since the sketch was drawn'), list(answers.map(answered))]);
function requestPage(id) {
  const it = requests[id];
  return [
    heading(id),
    it.state === 'open' && h('div', { class: 'box' }, 'Nothing has been drawn for it yet.'),
    facts([['Asks for', `a ${it.kind}`], ['Draws again', it.again && link(it.again.version)], ['Asked to change', it.again?.asks], ['Question', it.question], ['Serves', serving(it.serves)], ['What was drawn', links(it.made)]]),
    it.again && again(it.again),
    section('What to draw', list(it.elements.map(each => link(each))), it.brings.length > 0 && [h('h3', {}, 'Which brings with it'), list(it.brings.map(each => link(each)))]),
    it.field_pictures.length > 0 && section('Field pictures the sketcher sees', list(it.field_pictures.map(each => [h('code', {}, each.id), `: ${each.words}`])), h('p', { class: 'aside' }, 'They are here to study, and never shown on this page.')),
    it.annotations.length > 0 && section('Annotations asked for', annotations(it.annotations)),
    section('Behaviour notes', notesOf(it.notes.map((given, at) => ({ request: id, at })), it.again ? 'It adds none to those the sketch has.' : 'No note was given with it.')),
    it.made.length > 0 && section('What came of it', it.made.map(sketchFrame)),
    history(id),
  ];
}

/* ---- a record of another kind, as far as the sketches touch it ---- */
function otherPage(id) {
  const it = others[id], serves = ([, each]) => each.serves === id;
  const served = [...Object.entries(requests).filter(serves), ...Object.entries(sketches).filter(serves)].map(([each]) => each);
  return [
    heading(id), look(id),
    facts([['State', it.state], ['Concerns', links(it.concerns)], ['Served by', links(served)], ['Everything it says', h('code', {}, `pkit product show ${id}`)]]),
  ];
}
