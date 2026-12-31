/* ---- what an element takes after, and what of that a sketcher was given ---- */
const toTake = words => whole(`To take: “${words}”`);
/* the real things an element takes after, each with the person's words on what to take from it */
const takenAfter = given => items(given.map(each => item(
  { to: has(each.link) ? each.link : undefined, name: capital(each.thing), marks: [each.set_aside && [' ', tag('set aside')], has(each.link) && tags(each.link)] },
  toTake(each.take), each.meant !== 'in general' && note(capital(each.meant)),
  note('A field place tells of it: ', h('code', {}, `pkit product show ${each.used_thing}`)))));

/* a line a sketcher was given: what it is about, what it says, and below that the question it answers and whose it is */
const givenLine = ({ about: name, says, asked, beside }) => item({ name: capital(name) }, whole(capital(says)),
  asked && note(`Asked: ${asked}`), beside.length > 0 && note(capital(beside.join(' · '))));
const givenOf = ({ element, thing: name, meant, take, lines: told }) => [
  thing(element, {}, whole(`Takes after: ${name}${meant === 'in general' ? '' : `, ${meant}`}`), toTake(take)),
  told.length > 0 && inside(items(told.map(givenLine)))];
/* that the sketcher of a sketch's version did not say that it read what it was given of that */
const unread = version => version?.takes_after_unread && h('p', {}, block('warning-in-line', { words: 'Its sketcher did not say that it read what the elements take after.' }));
/* what a request brought of what its elements take after, and, for the version drawn for it, that */
const brought = (given, version) => (given || unread(version)) && section('What its elements take after',
  unread(version),
  given && note(given.missing ? 'The file that holds it is missing.' : 'What the sketcher was given. No reviewer judged these lines.'),
  given?.links.length > 0 && items(given.links.map(givenOf)));
