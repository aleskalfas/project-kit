"""What `show` and the sketch explorer tell of what a sketch request brought of the real things its
elements take after (product-development DEC-016 point 2), from the file beside it: for each link,
what the person said to take and each line the sketcher is given, as the question that took their
yes told it. `show` tells first what it brought of each real thing it shows (DEC-020 point 5)."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import asdict, dataclass
from typing import Any

from _lib.common.model import Holdings, Record
from _lib.common.plain_text import one_line
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use.places import field_places
from _lib.real_use.takes_after import said_alike
from _lib.real_use.takes_after import takes_after_brought as brought
from _lib.records.elements import elements
from _lib.records.shaping.shaping_writes import product_of, quoted
from _lib.sketches.brings import sketch_brings_lines
from _lib.sketches.real_words import real_word_file, real_word_lines
from _lib.sketches.requests import sketch_requests as requests


@dataclass(frozen=True)
class Line:
    """A line a sketcher is given, in words: what it is `about`, a part of the thing, of which piece
    where it is of one, or the question nothing answers; what it `says`, that nothing does among it;
    the question it answers, `asked`, where one was named; and what it holds for, whose model it is,
    that it goes against what to take, how sure it is, that another which says the same was
    contested, and that it was left out, `beside`."""

    about: str
    says: str
    asked: str = ""
    beside: tuple[str, ...] = ()
    answered: bool = True


def request_lines(held: Holdings, request: Record) -> list[str]:
    """The lines `show` gives the sketch request `request` of what it brings; none where it brings
    nothing."""
    named = requests.takes_after(request.data)
    if named is None:
        return []
    given = _given(held, request)
    if given is None:
        return [f"  what it brings of real things: the file that holds it, {named}, is missing"]
    present = elements.ids_by_number(held, product_of(str(request.data["id"])))
    lines = [f"  what the sketcher is given of real things, {named}:"]
    lines += real_word_lines.shown(real_word_file.of_request(held, request.data).values(), present)
    for each in given:
        element = _element(each, present) or f"the element {each.get(brought.ELEMENT)}, not held"
        lines += [
            f"    {element} takes after {_text(each, brought.NAME)} "
            f"({_text(each, brought.USED_THING)}), {_meant(each)}",
            f"      to take: {_text(each, brought.TAKE)}",
            *(f"      - {_told(line)}" for line in _lines(each)),
        ]
    told = _judged(given)
    return [*lines, *([f"    {told}"] if told else [])]


def document(held: Holdings, request: Record) -> dict[str, Any] | None:
    """What the sketch explorer shows of what the sketch request `request` brings: each link with
    its lines, and how many of these no reviewer `judged`, or that the file which holds them is
    `missing`; None where it brings nothing for a link."""
    if requests.takes_after(request.data) is None:
        return None
    given = _given(held, request)
    if given == []:
        return None
    present = elements.ids_by_number(held, product_of(str(request.data["id"])))
    return {
        "missing": given is None,
        "judged": _judged(given or ()),
        "links": [
            {
                "element": _element(each, present),
                "thing": _text(each, brought.NAME),
                "meant": _meant(each),
                "take": _text(each, brought.TAKE),
                "lines": [asdict(line) for line in _lines(each)],
            }
            for each in given or ()
        ],
    }


def _judged(given: Iterable[Mapping[str, Any]]) -> str:
    """How many of the lines `given` no reviewer judged."""
    lines = (line for each in given for line in as_list(each.get(brought.LINES)))
    return sketch_brings_lines.judged(brought.sure_of(as_mapping(each)) for each in lines)


def _given(held: Holdings, request: Record) -> list[Mapping[str, Any]] | None:
    """What the file beside `request` holds for each link, or None where it is missing."""
    record = held.brought.get(str(request.data["id"]))
    return brought.entries(record) if record is not None else None


def _element(entry: Mapping[str, Any], present: Mapping[int, str]) -> str | None:
    """The present id of the element `entry` is of; None where the product holds no such one."""
    number = entry.get(brought.ELEMENT)
    return present.get(number) if isinstance(number, int) else None


def _meant(entry: Mapping[str, Any]) -> str:
    of = _text(entry, brought.OF)
    return f"of {of}" if of else "in general"


def _lines(entry: Mapping[str, Any]) -> Iterator[Line]:
    for line in map(as_mapping, as_list(entry.get(brought.LINES))):
        question = _text(line, brought.QUESTION)
        nothing = _text(line, brought.NOTHING)
        sure = brought.sure_of(line)
        checked = sure.told if sure is not None else ""
        if nothing:
            says = brought.SAID_NOTHING.get(nothing, nothing)
            yield Line(question, says, beside=(checked,) if checked else (), answered=False)
            continue
        part = _text(line, brought.PART)
        piece = f", of {name}" if (name := _text(line, brought.NAME)) else ""
        about = f"{field_places.SAID.get(part, part)}{piece}"
        if left_out := _text(line, brought.LEFT_OUT):
            yield Line(about, left_out, beside=(sketch_brings_lines.LEFT_OUT,))
            continue
        holds_for = _text(line, field_places.HOLDS_FOR)
        beside = (
            f"holds for: {holds_for}" if holds_for else "",
            _text(line, brought.OF),
            "goes against what to take" if line.get(brought.GOES_AGAINST) is True else "",
            checked,
            said_alike.ALSO_CONTESTED if line.get(brought.ALSO_CONTESTED) is True else "",
        )
        yield Line(
            about=about,
            says=_text(line, field_places.WORDS),
            asked=question,
            beside=tuple(filter(None, beside)),
        )


def _told(line: Line) -> str:
    """The line `line` as `show` prints it."""
    only = f" ({'; '.join(line.beside)})" if line.beside else ""
    if not line.answered:
        return f"{sketch_brings_lines.question_said(line.about)}{line.says}{only}"
    question = sketch_brings_lines.question_said(line.asked)
    return f"{question}{line.about}, {quoted(line.says)}{only}"


def _text(entry: Mapping[str, Any], key: str) -> str:
    return one_line(as_text(entry.get(key)) or "")
