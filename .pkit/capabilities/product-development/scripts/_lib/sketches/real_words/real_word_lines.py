"""The words in which a request for a sketch of how something was tells what it brings of each real
thing (product-development DEC-020 point 5): the refusal that names what the research model lacks;
what the question that takes the person's yes lists, the lines given, those dropped, those that may
be named and what is missing; and what `show` lists of them afterwards. Each line stands with how
sure it is, and one of a more general level with what that leaves open."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping, Sequence

from _lib.common.phrasing import count
from _lib.common.plain_text import one_line
from _lib.real_use.places import field_place_lines, field_places
from _lib.real_use.takes_after import takes_after_brought as brought
from _lib.real_use.takes_after.field_said import Said
from _lib.records.shaping.shaping_writes import quoted
from _lib.sketches.real_words.real_word import Line, OfElement, Offers
from _lib.sketches.real_words.real_word_file import Kept, KeptOf

#: The flags that name lines to bring too, and lines to drop.
ALSO_FLAG = "--real-also"
WITHOUT_FLAG = "--real-without"

#: What stands beside a line where another statement that says the same is contested.
_ALSO_CONTESTED = "another statement that says the same is contested"

#: What writes the field place a real thing stands at.
_WRITE_IT = "`pkit product place draft`"


# --- refusals -------------------------------------------------------------------------------------


def too_little(of: OfElement) -> str:
    """That the research model says too little of a real thing to draw it from, with what is missing
    and where to write it, and what may be named all the same."""
    thing = _thing(of.offers)
    if of.dropped:
        opens = f"every line that says what {thing} was is dropped, so `{of.element_id}` has none"
    else:
        opens = (
            f"the research model says too little of {thing}, which `{of.element_id}` shows, to "
            f"draw it from: {_missing(of.offers) or 'nothing that counts for the models meant'}"
        )
    back = f". {_held_back(of.offers)}" if of.offers.held_back else ""
    back += f". {_barred(of.offers)}" if of.offers.barred else ""
    may = "".join(f"\n  {each.name}  {_told(each)}" for each in of.not_given)
    named = f"\nOr name one of these, `{ALSO_FLAG} {of.element_id} <line>...`:{may}" if may else ""
    return f"{opens}{back}. Write it there first, {_WRITE_IT}, and ask again{named}"


def not_offered(element_id: str, flag: str, name: str, offers: Offers) -> str:
    """Why the line `name`, given to `flag` for `element_id`, cannot be meant."""
    thing = _thing(offers)
    why = next((said for each, said in offers.barred if each.name == name), None)
    if why is not None:
        return f"`{flag}` names `{name}` for `{element_id}`, which may not be brought, since {why}"
    may = "".join(f"\n  {each.name}  {_told(each)}" for each in offers.lines)
    back = f". {_held_back(offers)}" if offers.held_back else ""
    return (
        f"`{flag}` names `{name}` for `{element_id}`, which is no line the research model offers "
        f"of {thing}{back}. It offers:{may or ' nothing'}"
    )


# --- in the question that takes the person's yes --------------------------------------------------


def asked(every: Iterable[OfElement]) -> Iterator[str]:
    """What a request brings of each real thing, as a question lists it."""
    for of in every:
        yield (
            f"of {_thing(of.offers)}, which `{of.element_id}` shows, the sketcher is given what "
            f"the research model says, in place of the element's own words"
        )
        for each in of.lines:
            yield f"{_told(each)}, named `{each.name}`"
        for each in of.dropped:
            yield f"dropped by you, and kept as that: {_told(each)}, named `{each.name}`"
        for why in of.no_longer:
            yield f"given before, and not again: {why}"
        for why in of.undropped:
            yield f"dropped by you before, and that holds no longer: {why}"
        for each in of.not_given:
            yield f"not given, and may be, by `{ALSO_FLAG}`: {_told(each)}, named `{each.name}`"
        if of.offers.barred:
            yield _barred(of.offers)
        if of.offers.held_back:
            yield _held_back(of.offers)
        if missing := _missing(of.offers):
            yield f"missing in the research model: {missing}"


def _barred(offers: Offers) -> str:
    many = count(len(offers.barred), "more general line", "more general lines")
    whys = "; ".join(dict.fromkeys(why for _, why in offers.barred))
    return f"{many} not offered, since {whys}"


def _held_back(offers: Offers) -> str:
    lines = count(len(offers.held_back), "line", "lines")
    return f"{lines} held back, resting on a passage that addresses an AI"


def _missing(offers: Offers) -> str:
    return "; ".join(f"{field_places.SAID[part]}, {why}" for part, why in offers.missing.items())


def _thing(offers: Offers) -> str:
    return f"{field_place_lines.called(offers.thing)} (`{offers.thing.id}`)"


def _told(line: Line) -> str:
    beside = _beside(_sure(line.said), line.also_contested, line.known)
    return _with(line.part, line.words, beside)


def _beside(sure: Sequence[str], also_contested: bool, known: str) -> list[str]:
    return [*sure, *([_ALSO_CONTESTED] if also_contested else []), *([known] if known else [])]


def _sure(said: Said) -> list[str]:
    return [said.sure.told] if said.sure is not None else []


def _with(part: str, words: str, beside: Sequence[str]) -> str:
    only = f" ({'; '.join(beside)})" if beside else ""
    return f"{field_places.SAID[part]}, {quoted(words)}{only}"


# --- once it is written ---------------------------------------------------------------------------


def shown(every: Iterable[KeptOf], present: Mapping[int, str]) -> Iterator[str]:
    """What `show` lists of each real thing a request brought, each element by its `present` id."""
    for of in every:
        element = present.get(of.number, f"the element {of.number}, not held")
        meant = f", of {of.of}" if of.of else ""
        yield f"    {element} shows {of.name} ({of.thing}){meant}, in the research model's words"
        yield from (f"      - {kept(each)}" for each in of.lines)
        yield from (f"      - dropped by the person: {kept(each)}" for each in of.dropped)


def kept(line: Kept) -> str:
    """A line the file beside a request keeps, as prose tells it."""
    return _with(line.part, one_line(line.says), beside(line))


def beside(line: Kept) -> list[str]:
    """What stands beside a line kept: how sure it was, that another which says the same
    was contested, and what its level leaves open."""
    sure = brought.sure_of(line.entry)
    return _beside([sure.told] if sure is not None else [], line.also_contested, line.known)
