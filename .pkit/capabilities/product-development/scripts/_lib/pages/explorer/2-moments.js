/* ---- a moment, in the form of the reader's own language and region, as their browser has them ---- */
/* A file keeps a moment with its offset from UTC, so it is told on the reader's own clock, and its
   time names that clock's zone. One with no offset, which only a file changed by hand holds, is told
   by the hour written there, and said to have no zone: nothing tells whose hour it was. */
function tellerOf(parts) {
  const onTheirClock = new Intl.DateTimeFormat(undefined, { ...parts, timeZoneName: parts.hour && 'short' });
  const asWritten = new Intl.DateTimeFormat(undefined, { ...parts, timeZone: 'UTC' });
  return ({ instant, zoned }) => (zoned ? onTheirClock.format(instant) : `${asWritten.format(instant)}${parts.hour ? ' (no time zone given)' : ''}`);
}
const DAY = { year: 'numeric', month: 'short', day: 'numeric' }, TIME = { hour: 'numeric', minute: '2-digit' };
const tellDay = tellerOf(DAY), tellTime = tellerOf(TIME), tellMoment = tellerOf({ ...DAY, ...TIME });

const WRITTEN = /^(\d{4}-\d\d-\d\d)(T\d\d:\d\d:\d\d(Z|[+-]\d\d:\d\d)?)?$/;
/* what `at` writes, or null where that is no moment */
function momentOf(at) {
  const [, written, timed, zoned] = at?.match(WRITTEN) || [];
  if (!written) return null;
  const starts = new Date(written), instant = new Date(timed && !zoned ? `${at}Z` : at);
  /* some browsers read a day its month does not have, such as 31 February, as one of the next */
  const isThere = !isNaN(starts) && !isNaN(instant) && starts.toISOString().startsWith(written);
  return isThere ? { instant, timed, zoned } : null;
}

/* the day of a moment, its time, or both: where none can be read, the day is the words found there */
function day(at) {
  const moment = momentOf(at);
  return moment ? tellDay(moment) : at || '';
}
function time(at) {
  const moment = momentOf(at);
  return moment?.timed ? tellTime(moment) : '';
}
function when(at) {
  const moment = momentOf(at);
  return moment?.timed ? tellMoment(moment) : day(at);
}
