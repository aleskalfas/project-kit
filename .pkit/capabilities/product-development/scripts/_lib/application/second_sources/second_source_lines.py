"""How `research second-sources` tells what it found: each thing with what uses it, the questions
whose answers stand on one website alone, and the part of an exploration that would look for
another; then what was looked for before, in a line for each thing; and how many facts nobody
checked. It never tells what a source says."""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from textwrap import indent

from _lib.application.second_sources import second_source_words as words
from _lib.application.second_sources.second_source_facts import Fact
from _lib.application.second_sources.second_source_searches import Offer, Search, SoughtBefore
from _lib.application.second_sources.second_source_uses import Used
from _lib.common.phrasing import count, joined
from _lib.common.plain_text import one_line

Names = Mapping[str, str]
PlaceNames = Mapping[int, str]


def of(
    offer: Offer,
    used: Mapping[str, Used],
    names: Names,
    places: PlaceNames,
    *,
    with_words: bool,
) -> Iterator[str]:
    """What there is to look for again, by the name of each used thing, by its id, and of each
    field place, by its number; `with_words`, what each researcher is given too."""
    if offer.searches:
        facts = count(sum(len(each.facts) for each in offer.searches), "fact", "facts")
        stand = "stands" if facts.startswith("1 ") else "stand"
        yield f"{facts} that something of yours rests on {stand} on one website alone:"
    for each in offer.searches:
        yield ""
        yield from _search(each, used[each.thing], names, places)
        if with_words:
            yield "  Give its researcher this as its part, word for word:"
            yield indent(words.of(each, names[each.thing], places), "    ")
    if offer.more:
        yield ""
        yield (
            f"{count(offer.more, 'more fact stands', 'more facts stand')} so. Look for these "
            f"first, and run this again."
        )
    if offer.searches:
        yield ""
        searches = count(len(offer.searches), "search", "searches")
        yield (
            f"To look for all of these takes {searches}, one for each thing, each of at most "
            f"{words.PAGES} pages. Each may find nothing. Nothing was started, and nothing was "
            f"spent."
        )
        if not with_words:
            yield "With --words, this command also gives what each researcher is told."
    if offer.sought_before:
        yield ""
        yield "Looked for again already, and not offered again:"
        yield from (f"- {_before(each, names, places)}" for each in offer.sought_before)


def unchecked(by_place: Mapping[str, int]) -> Iterator[str]:
    """How many facts nobody checked, so that nobody can say on how many websites they stand."""
    for place_id, number in by_place.items():
        yield (
            f"{count(number, 'fact', 'facts')} of these things at `{place_id}` nobody has checked, "
            f"so on how many websites they stand is not known: `pkit product place judge "
            f"{place_id} --as-it-stands` has them checked."
        )


def _search(search: Search, used: Used, names: Names, places: PlaceNames) -> Iterator[str]:
    yield f"{_named(search.thing, names)}: {_uses(used, names)}."
    for each in search.facts:
        yield f"- {words.question_of(each, places)} {_stands(each)}"
    if search.exploration is not None:
        yield f"  To look: part `{search.part}` of `{search.exploration}`."
    else:
        yield (
            f"  To look: part `{search.part}`. No exploration brought its source, so agree one "
            f"first: `pkit product new-exploration`."
        )


def _uses(used: Used, names: Names) -> str:
    said = joined(list(dict.fromkeys(each.said for each in used.uses)))
    if used.piece_of is None:
        return said
    return f"a piece of {_named(used.piece_of, names)}, and of that one {said}"


def _stands(fact: Fact) -> str:
    if not fact.sites:
        return "Only in a source that is no website."
    if len(fact.sites) == 1:
        return f"Only on {fact.sites[0]}."
    return f"Only on {joined(fact.sites)}, which say it in the same words."


def _before(before: SoughtBefore, names: Names, places: PlaceNames) -> str:
    asked = joined(_once([words.question_of(each, places) for each in before.facts]))
    reports = joined([f"`{each}`" for each in before.reports])
    if before.waits and before.anything:
        came = f"{reports} says what came of it, and waits for you to read it"
    elif before.anything:
        came = f"still on one website alone, after {reports}"
    else:
        came = f"{reports} found nothing else"
    return f"{_named(before.thing, names)}: {asked} {came[0].upper()}{came[1:]}."


def _once(said: Sequence[str]) -> list[str]:
    return list(dict.fromkeys(said))


def _named(thing_id: str, names: Names) -> str:
    return f"{one_line(names[thing_id])} (`{thing_id}`)"
