"""What the researcher of a second source is given as its part (product-development DEC-003 point 5;
DEC-005 point 4): the questions, the websites to leave out of each, how to tell a copy, and how far
to look. Nothing in it says what the first source says, which would lead the search: no statement,
no passage, no title and no address of a page."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from _lib.application.second_sources import second_source_asked as asked
from _lib.application.second_sources.second_source_facts import Fact
from _lib.application.second_sources.second_source_searches import Search
from _lib.common.phrasing import joined
from _lib.common.plain_text import one_line

#: How far one researcher looks. Nothing else ends a search that finds nothing.
SEARCHES = 6
PAGES = 10

_A_COPY = (
    "Where a page names another website, a book or anybody else as where it has this from, quote "
    "that line too, in the same excerpt. Where it names a website left out here, it is a "
    "copy: pass it over and look on."
)
_AN_END = (
    f"Make at most {SEARCHES} searches and open at most {PAGES} pages for all of this together, "
    f"then save your report. Where you found nothing, save one that says so and cites no source."
)


def of(search: Search, thing: str, place_names: Mapping[int, str]) -> str:
    """What the researcher of `search` is given, the used thing it is for named `thing`, the field
    places by their numbers."""
    questions = _by_question(search.facts)
    lines = [
        f"Look for another source on this: {one_line(thing)}, as people used it at "
        f"“{place_names.get(asked.numbers(search.thing)[0], '')}”.",
        *(
            f"{number}. {question_of(facts[0], place_names)}{_left_out(facts)}"
            for number, facts in enumerate(questions, 1)
        ),
        _A_COPY,
        _AN_END,
    ]
    return "\n".join(lines)


def question_of(fact: Fact, place_names: Mapping[int, str]) -> str:
    """The question `fact` answers, with the models it is asked of."""
    words = asked.words(fact.question, place_names)
    named = [one_line(each.name or each.id) for each in fact.models]
    return f"Of {joined(named)}: {words}" if named else words


def _by_question(facts: Sequence[Fact]) -> list[list[Fact]]:
    """`facts`, those that answer one question of the same models together."""
    found: dict[tuple[str, frozenset[str]], list[Fact]] = {}
    for each in facts:
        of_these = frozenset(model.id for model in each.models)
        found.setdefault((each.question, of_these), []).append(each)
    return list(found.values())


def _left_out(facts: Sequence[Fact]) -> str:
    sites = list(dict.fromkeys(site for each in facts for site in each.sites))
    return f" Leave out {joined(sites)}." if sites else ""
