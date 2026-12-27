/* ---- the line of time ---- */
const fields = { name: 'name', purpose: 'what it is for', 'how-it-works': 'how it works', container: 'container', mark: 'mark', 'stands-for': 'what it stands for', shows: 'what it shows' };
const isAgain = event => versions.get(event.version)?.at > 0;
const happened = {
  written: event => ['Element written: ', link(event.about)],
  changed: event => {
    const [change, ...more] = event.changes;
    if (!more.length && change.field === 'name') return ['Element renamed: ', link(event.about)];
    if (!more.length && change.field === 'container') return ['Element moved in the tree: ', link(event.about)];
    return [capital(joined(event.changes.map(each => fields[each.field] || plain(each.field)), ' and ').join('')), ' changed: ', link(event.about)];
  },
  asked: event => ['Sketch asked for: ', link(event.about)],
  'asked-again': event => ['Sketch asked to be drawn again: ', link(event.about)],
  started: event => [`${event.sketcher || 'A sketcher'} started on the request `, link(event.about)],
  withdrawn: event => ['Request withdrawn: ', link(event.about)],
  retired: event => [`${kindOf(event.about)} retired: `, link(event.about)],
  kept: event => ['View kept: ', link(event.about)],
  corrected: event => ['View corrected, ', joined(event.changes.map(each => fields[each.field]), ' and '), ': ', link(event.about)],
  drawn: event => [`${kindOf(event.about)} drawn${isAgain(event) ? ' again' : ''}: `, link(event.version)],
  confirmed: event => [`${kindOf(event.about)} said to hold still: `, link(event.about)],
  broken: event => [`${kindOf(event.about)} marked as broken by a change: `, link(event.about)],
  'taken-up': event => [`${kindOf(event.about)} taken up again: `, link(event.about)],
  'note-set-aside': event => [`Behaviour note ${event.note} set aside, “${event.words || ''}”: `, link(event.about)],
};
const sayingOf = event => (happened[event.what] || (each => [`${kindOf(each.about)} now ${plain(each.what)}: `, link(each.about)]))(event);

function changed({ field, was, now }) {
  if (field === 'container') return beforeAndNow(was && link(was), now && link(now));
  return field === 'name' ? compared(plain(was), plain(now)) : compared(was || '', now || '');
}
const shownOf = event => [event.changes?.map(changed), event.what === 'drawn' && isAgain(event) && h('details', {}, h('summary', {}, 'The version before, beside this one'), beside(event.version))];
/* a sketch is asked for and drawn to answer its question, or again to change something, and all else is done for the reason given */
const purposes = { asked: 'to answer', drawn: 'to answer', 'asked-again': 'to change' };
const whyOf = event => event.why && `${purposes[event.what] || 'why'}: ${event.why}`;
const entry = (event, words, shown) => h('li', {}, h('p', {}, words), h('p', { class: 'who' }, [event.at?.slice(11, 16), event.by && `by ${event.by}`, whyOf(event)].filter(Boolean).join(' · ')), shown);

/* elements written one after another in a day, by one hand, are told as one entry */
function entries(all) {
  const runs = [];
  for (const event of all) {
    const last = runs.at(-1)?.[0];
    if (last?.what === 'written' && event.what === 'written' && last.by === event.by) runs.at(-1).push(event); else runs.push([event]);
  }
  return runs.map(run => (run.length === 1 ? entry(run[0], sayingOf(run[0]), shownOf(run[0]))
    : entry(run[0], [`${run.length} elements written: `, links(run.map(each => each.about))])));
}
function timeline(all) {
  const days = [];
  for (const event of all) {
    if (days.at(-1)?.day !== day(event.at)) days.push({ day: day(event.at), events: [] });
    days.at(-1).events.push(event);
  }
  return h('div', { class: 'timeline' }, days.map(each => [h('h3', {}, each.day || 'No day given'), h('ol', {}, entries(each.events))]));
}
const history = id => section('History', timeline(events.filter(event => event.concerns.includes(id))));
