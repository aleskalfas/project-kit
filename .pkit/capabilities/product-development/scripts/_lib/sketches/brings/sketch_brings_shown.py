"""What `show` tells of what a sketch request brought of the real things its elements take after
(product-development DEC-016 point 2), from the file beside it: for each link, what the person said
to take and each line the sketcher is given, as the question that took their yes told it."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from typing import Any

from _lib.common.model import Holdings, Record
from _lib.common.plain_text import one_line
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use.places import field_places
from _lib.real_use.takes_after import takes_after_brought as brought
from _lib.records.elements import elements
from _lib.records.shaping.shaping_writes import product_of, quoted
from _lib.sketches.brings import sketch_brings_lines
from _lib.sketches.requests import sketch_requests as requests


def request_lines(held: Holdings, request: Record) -> list[str]:
    """The lines `show` gives the sketch request `request` of what it brings; none where it brings
    nothing."""
    named = requests.takes_after(request.data)
    if named is None:
        return []
    request_id = str(request.data["id"])
    record = held.brought.get(request_id)
    if record is None:
        return [f"  what its elements take after: the file that holds it, {named}, is missing"]
    present = elements.ids_by_number(held, product_of(request_id))
    lines = [f"  what the sketcher is given of what its elements take after, {named}:"]
    for each in brought.entries(record):
        number = each.get(brought.ELEMENT)
        element = present.get(number) if isinstance(number, int) else None
        of = _text(each, brought.OF)
        lines += [
            f"    {element or f'the element {number}, not held'} takes after "
            f"{_text(each, brought.NAME)} ({_text(each, brought.USED_THING)}), "
            f"{f'of {of}' if of else 'in general'}",
            f"      to take: {_text(each, brought.TAKE)}",
            *(f"      - {line}" for line in _lines(each)),
        ]
    return lines


def _lines(entry: Mapping[str, Any]) -> Iterator[str]:
    for line in map(as_mapping, as_list(entry.get(brought.LINES))):
        question = sketch_brings_lines.question_said(_text(line, brought.QUESTION))
        nothing = _text(line, brought.NOTHING)
        if nothing:
            yield f"{question}{brought.SAID_NOTHING.get(nothing, nothing)}"
            continue
        part = _text(line, brought.PART)
        piece = f", of {name}" if (name := _text(line, brought.NAME)) else ""
        holds_for = _text(line, field_places.HOLDS_FOR)
        beside = [f"holds for: {holds_for}"] if holds_for else []
        beside += [of] if (of := _text(line, brought.OF)) else []
        only = f" ({'; '.join(beside)})" if beside else ""
        words = quoted(_text(line, field_places.WORDS))
        yield f"{question}{field_places.SAID.get(part, part)}{piece}, {words}{only}"


def _text(entry: Mapping[str, Any], key: str) -> str:
    return one_line(as_text(entry.get(key)) or "")
