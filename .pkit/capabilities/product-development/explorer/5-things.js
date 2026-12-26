/* ---- the pieces the pages share ---- */
const cited = names => h('span', { class: 'path' }, plain(names.replace(/--/g, ' › ')));
const heading = (id, title) => h('div', { class: 'heading' }, h('p', { class: 'kind' }, kindOf(id)), h('h1', {}, capital(title || label(id)), ' ', code(id), ...tags(id)));
const look = id => lookOf.has(id) && h('div', { class: 'box look-box' }, h('h2', {}, 'Needs a look'), reasons(id));
const note = (given, ...more) => h('blockquote', {}, h('p', {}, given.words), h('footer', {}, joined(more.filter(Boolean), ' · ')));
const notesOf = (request, absent) => (request?.notes.length ? request.notes.map(given => note(given, `note ${given.number}`, ['names ', links(given.elements)])) : none(absent));
const annotations = given => list(given.map(each => `${each.number}. ${each.words}`));

/* parts as they nest, each under the part whose view holds it, a storyboard's by its frames */
function partTree(parts, at = 0, depth = 0) {
  const items = [];
  while (at < parts.length && parts[at].depth >= depth) {
    const part = parts[at++], inside = [];
    if (parts[at]?.depth > depth) { const [tree, on] = partTree(parts, at, depth + 1); inside.push(tree); at = on; }
    const frame = depth === 0 && part.frame;
    items.push(h('li', {}, frame && h('span', { class: 'aside' }, `frame ${frame}: `), link(part.element, plain(part.name)), part.view && h('span', { class: 'aside' }, ' drawn by ', h('a', { href: `#${part.view}` }, part.view)), inside));
  }
  return [h('ul', { class: 'tree' }, items), at];
}

/* ---- an element ---- */
function above(id) {
  const chain = [], seen = new Set([id]);
  for (let at = elements[id].container; at && !seen.has(at); at = elements[at]?.container) { chain.unshift(at); seen.add(at); }
  return chain;
}
const viewCard = id => h('article', { class: 'card' }, h('h3', {}, link(id, capital(views[id].shows || 'With no words for what it shows'))), viewFrame(id));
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
    section('Its views', it.views.length ? h('div', { class: 'cards' }, it.views.map(viewCard))
      : none(drawnIn ? 'No view draws it alone. The sketches below show it inside the view of another element.' : 'No sketch has drawn it yet.')),
    section('Shown by', drawnIn ? list(it.shown_in.map(place)) : none('No sketch shows it.')),
    section('Behaviour notes that name it', it.notes.length ? it.notes.map(({ request, at }) => {
      const given = requests[request].notes[at], also = given.elements.filter(each => each !== id), made = requests[request].made;
      return note(given, ['asked in ', link(request)], made.length > 0 && ['drawn in ', links(made)], also.length > 0 && ['also names ', links(also)]);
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
    heading(latest ? id : version.id), latest && look(id),
    !latest && h('p', { class: 'note' }, 'An earlier version, as it was saved then. ', link(id, 'The sketch now')),
    facts([['Question', request ? request.question : it.question], ['Serves', serving(it.serves)],
      ['Drawn for', version.request && link(version.request)], ['Drawn by', [version.sketcher, when(version.at)].filter(Boolean).join(', ')],
      ['Not opened by the check', !version.opened && version.not_opened_because], ['Its page', h('code', {}, version.file)]]),
    sketchFrame(version.id),
    at > 0 && section(latest ? 'The version before, beside the one now' : 'The version before, beside this one', beside(version.id)),
    h('div', { class: 'two' },
      section('What it shows', version.parts.length ? partTree(version.parts)[0] : none('It marks no part.')),
      h('div', {},
        section('Behaviour notes', notesOf(request, 'It has no notes.')),
        version.annotations.length > 0 && section('Annotations', annotations(version.annotations.map(number => request?.annotations.find(each => each.number === number) || { number, words: '' }))),
        section('Versions', list([...it.versions].reverse().map(each => [link(each.id, `Version ${each.number}`), ` ${when(each.at)}`, each.request && [', for the request ', link(each.request)]]))))),
    history(id),
  ];
}

/* ---- a view ---- */
function viewPage(id) {
  const it = views[id];
  return [
    heading(id), viewFrame(id),
    facts([['A view of', link(it.element)], ['What it shows', it.shows], ['Drawn for', it.request && link(it.request)], ['Drawn following', links(it.follows)], ['Changed from', links(it.changed_from)]]),
    section('Where it stands', list(it.places.map(({ version, part }) => [link(version), h('span', { class: 'aside' }, ' as ', cited(part))]))),
  ];
}

/* ---- a request ---- */
function requestPage(id) {
  const it = requests[id];
  return [
    heading(id),
    it.state === 'open' && h('div', { class: 'box' }, 'Nothing has been drawn for it yet.'),
    facts([['Asks for', `a ${it.kind}`], ['Question', it.question], ['Serves', serving(it.serves)], ['What was drawn', links(it.made)]]),
    section('What to draw', list(it.elements.map(each => link(each))), it.brings.length > 0 && [h('h3', {}, 'Which brings with it'), list(it.brings.map(each => link(each)))]),
    it.annotations.length > 0 && section('Annotations asked for', annotations(it.annotations)),
    section('Behaviour notes', notesOf(it, 'No note was given with it.')),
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
