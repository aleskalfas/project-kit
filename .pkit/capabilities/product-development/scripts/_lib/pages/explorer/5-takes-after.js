/* ---- what an element takes after, and what of that a sketcher was given ---- */
const toTake = words => whole(`To take: “${words}”`);
const fieldTells = id => note('A field place tells of it: ', h('code', {}, `pkit product show ${id}`));
/* the real things an element takes after, each with the person's words on what to take from it */
const takenAfter = given => items(given.map(each => item(
  { to: has(each.link) ? each.link : undefined, name: capital(each.thing), marks: [each.set_aside && [' ', tag('set aside')], has(each.link) && tags(each.link)] },
  toTake(each.take), each.meant !== 'in general' && note(capital(each.meant)),
  fieldTells(each.used_thing))));

/* why such a thing needs a look: a part of it the field says otherwise of, or that is contested since, or that it was set aside, by its short name */
const ofField = ({ name, part, aside: gone }) => capital(`${name}, ${gone ? 'set aside' : part}`);
const newly = { contested: 'A review now goes against this, and did not when you last answered.', 'goes-against': 'This was newly written, and goes against what to take.', 'answers-request': 'This was newly written, and answers what a sketch request showed as not found.' };
const statement = ({ words, beside }) => [whole(`“${words}”`), beside.length > 0 && note(capital(beside.join(' · ')))];
const statements = (given, none = 'Nothing') => (given.length > 1 ? lines(given.map(statement)) : given.length ? statement(given[0]) : whole(none));
/* what was said of it over what is now, or why it was set aside over what takes its place; its id once, under the last that tells of it */
const otherwise = (each, at, all) => item({ name: ofField(each), code: all[at + 1]?.id !== each.id && h('small', { class: 'explorer-id' }, each.id) }, held(newly, each.why) && whole(newly[each.why]), facts(each.aside
  ? [['Why', each.aside.because], ['In its place', each.aside.instead || 'Nothing'], ['What stood there', each.aside.held]]
  : [['It said', each.why !== 'contested' && statements(each.before)], [each.why === 'contested' ? 'It says' : 'It now says', statements(each.now, each.no_longer ? 'Nothing, since it is no piece of the thing any more' : 'Nothing')]]));

/* a line a sketcher was given: what it is about, what it says, and below that the question it answers and whose it is */
const givenLine = ({ about: name, says, asked, beside }) => item({ name: capital(name) }, whole(capital(says)),
  asked && note(`Asked: ${asked}`), beside.length > 0 && note(capital(beside.join(' · '))));
const givenOf = ({ element, thing: name, meant, take, lines: told }) => [
  thing(element, {}, whole(`Takes after: ${name}${meant === 'in general' ? '' : `, ${meant}`}`), toTake(take)),
  told.length > 0 && inside(items(told.map(givenLine)))];
/* that the sketcher of a sketch's version did not say that it read what it was given of that */
const unread = version => version?.takes_after_unread && h('p', {}, block('warning-in-line', { words: 'Its sketcher did not say that it read what its request brings of real things.' }));
/* what a request brought of what its elements take after, and, for the version drawn for it, that */
const brought = (given, version) => (given || unread(version)) && section('What its elements take after',
  unread(version),
  given && note(given.missing ? 'The file that holds it is missing.' : `What the sketcher was given.${given.judged && ` ${capital(given.judged)}.`}`),
  given?.links.length > 0 && items(given.links.map(givenOf)));
