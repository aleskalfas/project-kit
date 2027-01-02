"""What a sketch request brought of the real thing an element shows, as the sketch explorer shows
it, as plain values (product-development DEC-020 point 5): each line its sketcher was given, those
the person dropped, and what the research model says otherwise since. All empty for an idea's
element, and for a request written before its words came from there."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib.common import ids
from _lib.common.plain_text import one_line
from _lib.real_use.places import field_places
from _lib.sketches.real_words import real_word_lines
from _lib.sketches.real_words.real_word_file import Kept, KeptOf
from _lib.sketches.real_words.real_word_since import Since


def of_element(
    element_id: str, kept: Mapping[int, KeptOf], since: Mapping[int, Since]
) -> dict[str, Any]:
    """What was brought of the real thing the element `element_id` shows, of all that a request
    `kept`, by its elements' numbers, and what is said otherwise `since`."""
    read = ids.read_numbered(element_id)
    of = kept.get(read.number) if read is not None else None
    if read is None or of is None:
        return {"lines": [], "dropped": [], "since": None}
    changed = since.get(read.number)
    return {
        "lines": [_line(each) for each in of.lines],
        "dropped": [_line(each) for each in of.dropped],
        "since": changed.said if changed is not None else None,
    }


def _line(line: Kept) -> dict[str, Any]:
    return {
        "about": field_places.SAID[line.part],
        "says": one_line(line.says),
        "asked": "",
        "beside": real_word_lines.beside(line),
    }
