"""The searches for a second source that the person may be asked about in one go, one for each thing
(product-development DEC-003 point 5), each as one more part of the exploration that brought what is
known of it (DEC-005 point 4); and what was looked for again before, which is not offered again.
That is read from the reports alone: a report whose part is named as such a search is, whatever came
of it. A search that saved nothing leaves no report, so it may be offered once more."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from _lib.application.second_sources import second_source_asked as asked
from _lib.application.second_sources.second_source_facts import Fact
from _lib.common import ids, model
from _lib.common.model import Holdings
from _lib.research import notes

#: How many facts are offered at once, and how many questions one researcher is given: so many it
#: can look into within its few pages, and the name of its part still fits a file's.
FACTS = 10
QUESTIONS = 6


@dataclass(frozen=True)
class Search:
    """One search: the used `thing` it is for, by its id; the `part` of the exploration it is, by
    its name; that `exploration`, by its id, None where none brought what is known; and the facts
    it looks for elsewhere."""

    thing: str
    part: str
    exploration: str | None
    facts: tuple[Fact, ...]


@dataclass(frozen=True)
class SoughtBefore:
    """The `facts` of a `thing`, by its id, that were looked for again and still stand on one
    website alone; the `reports` that looked, by their ids; whether one of these `waits` for the
    person to read it; and whether none of them found `anything` a source says."""

    thing: str
    facts: tuple[Fact, ...]
    reports: tuple[str, ...]
    waits: bool
    anything: bool


@dataclass(frozen=True)
class Offer:
    """What the person may be asked about: the `searches`; how many facts more stand so, for a
    later time; and what was `sought_before`."""

    searches: tuple[Search, ...]
    more: int
    sought_before: tuple[SoughtBefore, ...]


def offered(held: Holdings, product: str, facts: Iterable[Fact]) -> Offer:
    """What may be offered of `facts`, those on one website alone of `product`, the nearest to
    what uses them first."""
    sought = _sought(held, product)
    before: dict[str, list[tuple[Fact, str]]] = {}
    taken: dict[str, list[Fact]] = {}
    count = more = 0
    for fact in facts:
        report = _looked_for(fact, sought)
        if report is not None:
            before.setdefault(fact.thing, []).append((fact, report))
            continue
        tokens = {_token(each) for each in taken.get(fact.thing, ())}
        if count == FACTS or len(tokens | {_token(fact)}) > QUESTIONS:
            more += 1
            continue
        taken.setdefault(fact.thing, []).append(fact)
        count += 1
    brought = _brought(held, product)
    return Offer(
        searches=tuple(_search(thing, of, brought) for thing, of in taken.items()),
        more=more,
        sought_before=tuple(_before(held, thing, of) for thing, of in before.items()),
    )


def _token(fact: Fact) -> str:
    return asked.token(fact.question, (each.id for each in fact.models))


def _search(thing: str, facts: list[Fact], brought: Mapping[str, tuple[str, ...]]) -> Search:
    """The search for `facts` of `thing`, as a part of the exploration that `brought` most of their
    sources, the earliest where several brought as many."""
    by = Counter(
        exploration
        for fact in facts
        for slug in fact.sources
        for exploration in brought.get(slug, ())
    )
    most = min(by, key=lambda each: (-by[each], each), default=None)
    tokens = dict.fromkeys(map(_token, facts))
    return Search(thing, asked.name(thing, tokens), most, tuple(facts))


def _before(held: Holdings, thing: str, found: list[tuple[Fact, str]]) -> SoughtBefore:
    reports = tuple(dict.fromkeys(report for _, report in found))
    records = [held.notes[each] for each in reports]
    return SoughtBefore(
        thing=thing,
        facts=tuple(fact for fact, _ in found),
        reports=reports,
        waits=any(notes.waits(held, each) for each in records),
        anything=any(notes.cited(each.data) for each in records),
    )


def _looked_for(fact: Fact, sought: Mapping[tuple[tuple[int, int], str], str]) -> str | None:
    """The report that looked for `fact` again, under any thing it is of, None where none did."""
    token = _token(fact)
    found = (sought.get((asked.numbers(thing), token)) for thing in fact.things)
    return next((each for each in found if each is not None), None)


def _sought(held: Holdings, product: str) -> dict[tuple[tuple[int, int], str], str]:
    """Each question `product`'s reports looked for again, by its thing and as a name writes it,
    with the latest report that did."""
    found: dict[tuple[tuple[int, int], str], str] = {}
    for report_id in _reports(held, product):
        report = ids.read_report(report_id)
        looked = asked.read(report.slug) if report is not None else None
        if looked is not None:
            found |= {(looked.thing, token): report_id for token in looked.asked}
    return found


def _brought(held: Holdings, product: str) -> dict[str, tuple[str, ...]]:
    """The explorations whose reports cite each evidence record, by its slug."""
    found: dict[str, list[str]] = {}
    for report_id, exploration in _reports(held, product).items():
        for slug in notes.cited(held.notes[report_id].data):
            found.setdefault(slug, []).append(exploration)
    return {slug: tuple(dict.fromkeys(by)) for slug, by in found.items()}


def _reports(held: Holdings, product: str) -> dict[str, str]:
    """The reports that answer an exploration of `product`, in id order, each with that
    exploration."""
    return {
        note_id: served[1]
        for note_id, note in sorted(held.notes.items())
        if model.reports_to(held, note, product) and (served := model.served_by(note)) is not None
    }
