/* ---- the line of time ---- */
const fields = { name: 'name', purpose: 'what it is for', 'how-it-works': 'how it works', container: 'container', mark: 'mark', 'stands-for': 'what it stands for', 'acts-on': 'what it acts on', 'kind-of': 'what it is a kind of', 'in-place-of': 'what it stands in place of', 'leaves-out': 'what it leaves out', 'not-built-by-itself': 'whether it is built by itself', shows: 'what it shows' };
const isAgain = event => versions.get(event.version)?.at > 0;
/* what happened, in words that end with the thing it happened to, and that thing */
const happened = {
  written: event => ['Element written', event.about],
  changed: event => {
    const [{ field }, ...more] = event.changes;
    if (more.length) return ['Element changed', event.about];
    if (field === 'name') return ['Element renamed', event.about];
    if (field === 'container') return ['Element moved in the tree', event.about];
    return [`${capital(fields[field] || plain(field))} changed`, event.about];
  },
  asked: event => ['Sketch asked for', event.about],
  'asked-again': event => ['Sketch asked to be drawn again', event.about],
  started: event => [`${event.sketcher || 'A sketcher'} started on the request`, event.about],
  withdrawn: event => ['Request withdrawn', event.about],
  retired: event => [`${kindOf(event.about)} retired`, event.about],
  kept: event => ['View kept', event.about],
  corrected: event => [event.changes.length === 1 ? `View corrected, ${fields[event.changes[0].field]}` : 'View corrected', event.about],
  drawn: event => [`${kindOf(event.about)} drawn${isAgain(event) ? ' again' : ''}`, event.version],
  confirmed: event => [`${kindOf(event.about)} said to hold still`, event.about],
  broken: event => [`${kindOf(event.about)} marked as broken by a change`, event.about],
  'taken-up': event => [`${kindOf(event.about)} taken up again`, event.about],
  'note-set-aside': event => [`Behaviour note ${event.note} set aside`, event.about],
};
const sayingOf = event => (happened[event.what] || (each => [`${kindOf(each.about)} now ${plain(each.what)}`, each.about]))(event);

/* what these hold names other elements by their ids, so each is a way there */
const namesElements = new Set(['acts-on', 'kind-of', 'in-place-of', 'leaves-out']);
function changed({ field, was, now }) {
  if (field === 'container') return beforeAndNow(was && link(was), now && link(now));
  if (namesElements.has(field)) return beforeAndNow(was && said(was), now && said(now));
  return field === 'name' ? compared(plain(was), plain(now)) : compared(was || '', now || '');
}
/* each change apart, under what it changed where there are several */
const changes = all => all.map(each => [all.length > 1 && h('h4', { class: 'explorer-changed' }, capital(fields[each.field] || plain(each.field))), changed(each)]);
const shownOf = event => [event.changes && changes(event.changes), event.what === 'drawn' && isAgain(event) && block('fold-wide', { says: 'The version before, beside this one', held: beside(event.version) })];
/* a sketch is asked for and drawn to answer its question, or again to change something, and all else is done for the reason given */
const purposes = { asked: 'to answer', drawn: 'to answer', 'asked-again': 'to change' };
const whyOf = event => event.why && h('div', { class: 'explorer-why' }, note(`${capital(purposes[event.what] || 'why')}: ${event.why}`));
const whoOf = event => note([time(event.at), event.by && `by ${event.by}`].filter(Boolean).join(' · '));
function entry(event) {
  const [happens, to] = sayingOf(event);
  return h('li', { class: 'explorer-event' }, thing(to, { before: `${happens}: ` }, event.words && note(`“${event.words}”`), whoOf(event), whyOf(event)), shownOf(event));
}

/* elements written one after another in a day, by one hand, are told as one entry */
function entries(all) {
  const runs = [];
  for (const event of all) {
    const last = runs.at(-1)?.[0];
    if (last?.what === 'written' && event.what === 'written' && last.by === event.by) runs.at(-1).push(event); else runs.push([event]);
  }
  return runs.map(run => (run.length === 1 ? entry(run[0])
    : h('li', { class: 'explorer-event' }, item({ name: `${run.length} elements written` }, whoOf(run[0])), briefly(run.map(each => each.about)))));
}
function timeline(all) {
  const days = [];
  for (const event of all) {
    if (days.at(-1)?.day !== day(event.at)) days.push({ day: day(event.at), events: [] });
    days.at(-1).events.push(event);
  }
  return h('div', {}, days.map(each => [h('h3', { class: 'explorer-day' }, each.day || 'No day given'), h('ol', { class: 'explorer-events' }, entries(each.events))]));
}
const history = id => section('History', timeline(events.filter(event => event.concerns.includes(id))));
