/* ---- the pieces the pages share ---- */
const cited = names => h('span', { class: 'explorer-path' }, plain(names.replace(/--/g, ' › ')));
const heading = (id, { title, above, below } = {}) => h('div', { class: 'explorer-heading' }, above, note(kindOf(id)), h('h1', { class: 'explorer-title' }, capital(title || label(id)), ' ', code(id), ...tags(id)), below);
const look = id => lookOf.has(id) && marked('Needs a look', reasons(id));
const aside = id => sketches[id].set_aside && boxed('Set aside', decided(sketches[id].set_aside));
/* a behaviour note, by its request and its place there, over `more` facts of it, with why it was set aside, where it was */
function noteAt({ request, at }, ...more) {
  const given = requests[request].notes[at], made = versions.get(requests[request].made[0]), gone = made && sketches[made.sketch].notes_set_aside[given.number];
  return [item({ name: `Note ${given.number}`, marks: gone && [' ', tag('set aside')] }, whole(given.words), gone && decided(gone)), facts(more)];
}
const notesOf = (notes, absent) => (notes.length ? items(notes.map(each => noteAt(each, ['Names', briefly(requests[each.request].notes[each.at].elements)]))) : note(absent));
const drawing = ({ request, at }) => [...versions.values()].filter(version => version.notes.some(each => each.request === request && each.at === at)).map(version => version.id);
const annotations = given => items(given.map(each => item({ name: `Annotation ${each.number}` }, whole(each.words))));
/* what a request says of each frame of its storyboard: what happens, and how each thing that matters stands */
const framesTold = given => items(given.map(each => [item({ name: `Frame ${each.number}` }, whole(each.words)),
  each.states.length > 0 && inside(items(each.states.map(({ element, words }) => thing(element, {}, whole(words)))))]));

/* the elements a request calls real, each with the real thing it shows and the models meant, what the sketcher was given of the research model, and what that says otherwise since */
const realThings = given => items(given.map(each => [thing(each.element, {}, whole(capital([each.thing, each.models].filter(Boolean).join(', '))),
  each.used_thing && fieldTells(each.used_thing), each.since && note(`Research says otherwise since: ${each.since}`)),
  each.lines.length > 0 && inside(items(each.lines.map(givenLine))),
  each.dropped.length > 0 && inside(items(each.dropped.map(line => item({ name: 'Dropped by you' }, whole(capital(line.says))))))]));

/* what a fact review left open, of the words or of the pictures, the worst first, each with the words of the sources it rests on */
const leftOpen = given => items(given.map(each => [item({ name: capital(each.said) }, whole(each.words), each.why && note(each.why), each.despite && note('Drawn all the same: ', each.despite)),
  each.quotes.length > 0 && inside(lines(each.quotes.map(({ quote, source, model }) => `“${quote}” (${[model, source].filter(Boolean).join(', ')})`)))]));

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
const partItems = placed => items(placed.map(({ part, inside: within }) => [
  thing(part.element, { name: plain(part.name) }, part.view && note('Drawn as ', link(part.view, viewNamed(keyOf(part.view))))),
  within.length > 0 && inside(partItems(within))]));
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
const viewCard = id => h('article', { class: 'explorer-card' }, thing(id, { name: viewNamed(id) }, about(id)), viewFrame(id),
  views[id].kept?.retired && h('div', {}, h('b', {}, 'Retired'), decided(views[id].kept.retired)), lookOf.has(id) && reasons(id));
/* those the person kept, which all hold at once, those they retired, and those nobody kept */
const isIn = { 'Its kept views': kept => kept && !kept.retired, 'Its retired views': kept => kept?.retired, 'Its views nobody kept': kept => !kept };
const viewsOf = codes => Object.entries(isIn).map(([name, is]) => [name, codes.filter(code => is(views[code].kept))]).filter(([, found]) => found.length)
  .map(([name, found]) => wide(name, h('div', { class: 'explorer-cards' }, found.map(viewCard))));
/* a sketch by its latest version, and an earlier version by its own */
const place = ({ version, latest, parts }) => thing(latest ? versions.get(version).sketch : version, {}, !latest && note('An earlier version'), parts.map(each => note('As ', cited(each))));

function elementPage(id) {
  const it = elements[id], drawnIn = it.shown_in.length > 0;
  return [
    heading(id, { above: above(id).length > 0 && h('div', { class: 'explorer-chain' }, joined(above(id).map(each => block('way', { address: `#${each}`, words: label(each) })), ' › ')) }),
    read(look(id), facts([['What it is for', worded(it.purpose, it.purpose_from)], ['How it works', worded(it.how_it_works, it.how_it_works_from)],
      ['Acts on', acting(it.acts_on)], ['Acted on by', acting(it.acted_on_by)], ['Where it comes from', cameFrom(it.origin)],
      ['A kind of', one(it.kind_of)], ['Its kinds', briefly(it.kinds)], ['In place of', one(it.in_place_of)],
      ['Replaced in a kind by', briefly(it.replaced_by)], ['Left out of', briefly(it.left_out_by)], ['Built by itself', it.not_built && 'No, only its kinds are'],
      ['Contained by', one(it.container)], ['Contains', !it.parts && briefly(it.contains)],
      ['Mark', it.mark === 'scene' ? 'scene, what is shown around the product' : 'product, a piece of what the product is'],
      ['Stands for', it.stands_for_id ? one(it.stands_for_id) : it.stands_for], ['Was called', it.former_names.length > 0 && items(it.former_names.map(each => item({ name: capital(plain(each)) })))]])),
    partsOfKind(it),
    it.takes_after.length > 0 && section('What it takes after', takenAfter(it.takes_after)),
    it.views.length ? viewsOf(it.views)
      : section('Its views', note(drawnIn ? 'No view draws it alone. The sketches below show it inside the view of another element.' : 'No sketch has drawn it yet.')),
    section('Shown by', drawnIn ? items(it.shown_in.map(place)) : note('No sketch shows it.')),
    section('Behaviour notes that name it', it.notes.length ? items(it.notes.map(each => noteAt(each, ['Asked in', one(each.request)], ['Drawn in', briefly(drawing(each))],
      ['Also names', briefly(requests[each.request].notes[each.at].elements.filter(named => named !== id))]))) : note('No note names it.')),
    it.asked_in.length > 0 && section('Asked for in', items(it.asked_in.map(each => thing(each, {}, about(each))))),
    it.named_by.length > 0 && section('Shaping points and product choices that name it', items(it.named_by.map(each => thing(each, {}, kindLine(each))))),
    history(id),
  ];
}

/* ---- a sketch, its latest version or an earlier one ---- */
/* that a sketch of how something was stands here with nothing of what it rests on, and how to see that */
const aloneHere = id => read(note('This is the drawing alone. What the sketch rests on shows beside it on a page of its own, which this opens on the computer: ', h('code', {}, `pkit product sketch show ${id}`), '. On a phone, ask the guide for it.'));
const isAlone = version => requests[version?.request]?.how_it_was && note('The drawing alone: its page says how to see what it rests on.');
function sketchPage(id, at) {
  const it = sketches[id], version = it.versions[at], latest = at === it.versions.length - 1;
  if (!version) return [heading(id), note('It holds no version.'), history(id)];
  const request = requests[version.request];
  return [
    latest ? [heading(id), read(look(id), aside(id))]
      : heading(version.id, { below: note('An earlier version, as it was saved then. ', link(id, 'The sketch now')) }),
    read(facts([['Question', it.question], ['Shows', request?.shows], ['Held against research', request?.review?.said], ['Its pictures', version.pictures_review?.said], ['Asked to change', request?.again?.asks], ['Serves', serving(it.serves)],
      ['Drawn for', one(version.request)], ['Drawn by', version.sketcher], ['Drawn at', when(version.at)],
      ['Not opened by the check', !version.opened && version.not_opened_because], ['Its page', h('code', {}, version.file)]])),
    request?.how_it_was && aloneHere(id),
    sketchFrame(version.id),
    request?.real.length > 0 && section('What in it is real', realThings(request.real)),
    request?.review?.findings.length > 0 && section('What its fact review left open', leftOpen(request.review.findings)),
    version.pictures_review?.findings.length > 0 && section('What was found in its pictures', leftOpen(version.pictures_review.findings)),
    version.pictures_review?.not_seen.length > 0 && section('What of it nobody looked at', lines(version.pictures_review.not_seen)),
    brought(request?.takes_after, version),
    request?.frames.length > 0 && section('What was to happen, frame by frame', framesTold(request.frames)),
    at > 0 && wide(latest ? 'The version before, beside the one now' : 'The version before, beside this one', beside(version.id)),
    h('div', { class: 'explorer-two' },
      section('What it shows', version.parts.length ? partTree(version.parts) : note('It marks no part.')),
      h('div', { class: 'explorer-side' },
        section('Behaviour notes', notesOf(version.notes, 'It has no notes.')),
        version.annotations.length > 0 && section('Annotations', annotations(version.annotations.map(number => request?.annotations.find(each => each.number === number) || { number, words: '' }))),
        section('Versions', items([...it.versions].reverse().map(each => thing(each.id, { name: `Version ${each.number}` }, note(when(each.at)), each.request && note('For the request ', link(each.request)))))))),
    history(id),
  ];
}

/* ---- a view ---- */
function viewPage(id) {
  const it = views[id], kept = it.kept, stands = [...it.places.map(({ version, part }) => [version, part]), ...it.held_in.map(({ view, part }) => [view, part])];
  return [
    heading(id), read(look(id), kept?.retired && boxed('Retired', decided(kept.retired))), viewFrame(id),
    read(facts([['A view of', one(it.element) || link(it.element)], ['What it shows', it.shows], ['What nobody described', it.undescribed.length > 0 && lines(it.undescribed)],
      ['Drawn for', one(it.request)], ['Drawn following', briefly(it.follows)], ['Changed from', briefly(it.changed_from)],
      ['Followed by', briefly(it.followed_by)], ['Changed into', briefly(it.changed_into)],
      ['Kept as', kept && h('code', {}, kept.id)], ['Kept from', kept?.came_from && (has(kept.came_from) ? one(kept.came_from) : h('code', {}, kept.came_from))],
      ['No new sketch may place it', kept?.barred && said(kept.barred)]])),
    section('Where it stands', stands.length ? items(stands.map(([at, part]) => thing(at, {}, note('As ', cited(part))))) : note('Nothing here places it.')),
    kept && history(id),
  ];
}

/* ---- a request ---- */
const asName = id => link(id, null, 'explorer-name-way');               // which leads there from anywhere on its item
const answeredOf = {
  served: () => 'What the sketch serves',
  words: ({ element }) => ['The words of ', asName(element)],
  place: ({ element }) => ['The place of ', asName(element)],
  retired: ({ view }) => ['The view ', asName(view), ', retired'],
  broken: () => 'Your mark that a change broke it',
};
const answered = each => item({ name: held(answeredOf, each.of) ? answeredOf[each.of](each) : each.of }, note(each.holds ? 'The drawing still holds' : 'The drawing changes'));
const again = ({ version, changed, afresh, answers, new_style }) => section('What changes', items([
  ...changed.map(each => [thing(each.element, {}, whole(each.words)), each.from.length > 0 && facts([['From', briefly(each.from)]])]),
  ...afresh.map(each => thing(each, {}, note('Drawn afresh'))),
  thing(version, { before: 'Every other view of ' }, note(new_style ? 'May be drawn anew, in the product’s style as it was then' : 'Stays as it is')),
]), answers.length > 0 && group('What had changed since the sketch was drawn', items(answers.map(answered))));
function requestPage(id) {
  const it = requests[id];
  return [
    heading(id),
    read(it.state === 'open' && block('box', { held: 'Nothing has been drawn for it yet.' }),
      facts([['Asks for', `a ${it.kind}`], ['Shows', it.shows], ['Held against research', it.review?.said], ['Draws again', one(it.again?.version)], ['Asked to change', it.again?.asks], ['Question', it.question], ['Serves', serving(it.serves)], ['What was drawn', briefly(it.made)]])),
    it.again && again(it.again),
    section('What to draw', items(it.elements.map(each => thing(each, {}, inWordsOf(it.words[each], it.words_from[each])))), it.brings.length > 0 && group('Which brings with it', items(it.brings.map(each => thing(each, {}, inWordsOf(it.words[each], it.words_from[each])))))),
    it.real.length > 0 && section('What in it is real', realThings(it.real)),
    it.review?.findings.length > 0 && section('What its fact review left open', leftOpen(it.review.findings)),
    brought(it.takes_after),
    it.field_pictures.length > 0 && section('Field pictures the sketcher sees', items(it.field_pictures.map(each => item({ name: capital((each.id || 'a picture').split('--').at(-1)), code: h('small', { class: 'explorer-id' }, each.id) }, whole(each.words)))), note('They are here to study, and never shown on this page.')),
    it.frames.length > 0 && section('What happens, frame by frame', framesTold(it.frames)),
    it.annotations.length > 0 && section('Annotations asked for', annotations(it.annotations)),
    section('Behaviour notes', notesOf(it.notes.map((given, at) => ({ request: id, at })), it.again ? 'It adds none to those the sketch has.' : 'No note was given with it.')),
    it.made.length > 0 && section('What came of it', h('div', { class: 'explorer-cards' }, it.made.map(each => h('article', { class: 'explorer-card' }, thing(each, {}, isAlone(versions.get(each))), sketchFrame(each))))),
    history(id),
  ];
}

/* ---- a record of another kind, as far as the sketches touch it ---- */
function otherPage(id) {
  const it = others[id], serves = ([, each]) => each.serves === id;
  const served = [...Object.entries(requests).filter(serves), ...Object.entries(sketches).filter(serves)].map(([each]) => each);
  return [
    heading(id, { title: it.words }),
    read(look(id), facts([['State', it.state], ['Concerns', briefly(it.concerns)], ['Served by', briefly(served)], ['Everything it says', h('code', {}, `pkit product show ${it.told_by || id}`)]])),
  ];
}
