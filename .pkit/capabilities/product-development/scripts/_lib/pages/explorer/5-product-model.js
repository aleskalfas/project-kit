/* ---- the product's own model: whose an element's words are, what acts on what, where it comes from, and what is a kind of what ---- */
const takenFrom = id => id && note('Taken over from ', link(id));
const worded = (words, from) => [words || 'Not written yet', takenFrom(from)];

/* one end of what acts on what, each element there over what the one that acts does */
const acting = acts => acts.length > 0 && items(acts.map(({ element, how, from }) => thing(element, {}, whole(capital(how)), takenFrom(from))));

/* where an element comes from: a sign, hidden from a reader of the screen, beside the words that say the same */
const sign = extent => h('span', { class: `explorer-origin explorer-origin-${extent}`, 'aria-hidden': 'true' }, extent === 'not-said' && '?');
const realThing = ({ thing: name }) => (name ? capital(name) : 'a real thing');
const afterSaid = after => (after.length > 1 ? `Takes after ${after.length} real things` : `Takes after: ${realThing(after[0])}`);
const comesSaid = { full: afterSaid, partly: after => `${afterSaid(after)}, and partly new`, invented: () => 'Invented', 'not-said': () => 'Not said yet' };
const comes = ({ extent, after }) => [sign(extent), ' ', comesSaid[extent](after)];
const afterMarks = ({ set_aside: gone, by_name: byName }) => [gone && [' ', tag('set aside')], byName && [' ', tag('known by name alone')]];
const cameFrom = origin => origin && [
  h('p', {}, comes(origin), origin.after.length === 1 && afterMarks(origin.after[0])),
  origin.after.length > 1 && items(origin.after.map(each => item({ name: realThing(each), marks: afterMarks(each) }))),
  origin.new && whole(`New in it: ${origin.new}`),
  origin.from && note('As it is said of ', link(origin.from), ', which it is a kind of')];
/* the same in a list, on one line */
const comesBriefly = origin => origin && note(origin.extent === 'not-said' ? [sign(origin.extent), ' Where it comes from is not said yet'] : comes(origin));

/* what the product leaves out on purpose, each with why */
const leftOut = given => items(given.map(each => item({ name: capital(each.thing), marks: each.set_aside && [' ', tag('set aside')] },
  whole(each.because ? `Why: ${each.because}` : 'No reason was given.'), fieldTells(each.used_thing))));

/* the parts of a kind, each with how it stands there, over its own; where those stand in the list already, how many they are */
const standsAs = part => part.from ? note('As it is in ', link(part.from)) : part.in_place_of ? note('In place of ', link(part.in_place_of)) : part.added && note('Added here');
const listedAbove = many => many > 0 && note(many === 1 ? 'Its one part is listed above, where it first stands' : `Its ${many} parts are listed above, where it first stands`);
const kindParts = parts => items(parts.map(part => [thing(part.id, {}, standsAs(part), listedAbove(part.not_repeated)), part.parts.length > 0 && inside(kindParts(part.parts))]));
const partsOfKind = it => it.parts && section('Its parts',
  it.parts.length ? kindParts(it.parts) : note('It has none.'),
  it.leaves_out.length > 0 && group('Left out here', briefly(it.leaves_out)));
