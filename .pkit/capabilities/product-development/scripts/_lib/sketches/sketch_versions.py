"""What holds across the versions of a sketch, read from its data file and its requests each time
(product-development DEC-007 points 2, 4 and 5): what it serves, its question, its kind and its
slug, which its first request says for good; its behaviour notes, those of the requests its versions
fulfilled, and which of them the person set aside; the numbers its requests gave; and the name each
element's parts were first drawn under, which every later version keeps."""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator, Mapping
from datetime import datetime
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list, as_mapping
from _lib.records.shaping import shaping
from _lib.sketches import sketches
from _lib.sketches.requests import sketch_requests as requests

#: What a further showing of an element adds to its name in a part's (DEC-007 point 2).
_FURTHER = re.compile(r"-[0-9]+\Z")


def redrawn(held: Holdings, data: Mapping[str, Any]) -> Record | None:
    """The sketch the request `data` draws again, or None for a new one's, or where the location
    holds none such."""
    named = requests.redraws(data)
    return held.of_kind(ids.SKETCH_NAMESPACE).get(named) if named is not None else None


def purpose(held: Holdings, data: Mapping[str, Any]) -> Mapping[str, Any]:
    """The request that says what the request `data` draws is for, serves, answers and is named:
    itself for a new sketch, else its sketch's first; empty where the location does not hold it."""
    if requests.redraws(data) is None:
        return data
    sketch = redrawn(held, data)
    return purpose_of(held, sketch.data) if sketch is not None else {}


def purpose_of(held: Holdings, sketch: Mapping[str, Any]) -> Mapping[str, Any]:
    """The first request of the sketch `sketch`; empty where the location does not hold it."""
    first = next(iter(sketches.versions(sketch)), {})
    request = sketches.request_of(held, first)
    return request.data if request is not None else {}


def notes(
    held: Holdings, versions: Iterable[Mapping[str, Any]]
) -> Iterator[tuple[Record, Mapping[str, Any]]]:
    """Each behaviour note of the requests `versions` of a sketch fulfilled, after the request that
    holds it."""
    for version in versions:
        request = sketches.request_of(held, version)
        if request is not None:
            for note in requests.notes(request.data):
                yield request, note


def aside(
    sketch: Mapping[str, Any], before: datetime | None = None
) -> dict[int, Mapping[str, Any]]:
    """Each behaviour note of the sketch `sketch` the person set aside, by its number, with why, who
    and when; where `before` is given, those set aside before that moment."""
    kept = map(as_mapping, as_list(sketch.get(sketches.ASIDE)))
    return {
        number: each
        for each in kept
        if isinstance(number := each.get(sketches.NOTE), int)
        and (before is None or _was_before(each, before))
    }


def _was_before(entry: Mapping[str, Any], moment: datetime) -> bool:
    at = shaping.moment(entry.get(shaping.AT))
    return at is not None and at < moment


def standing_notes(held: Holdings, sketch: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """The behaviour notes of the sketch `sketch` that are not set aside, which its next version
    draws."""
    gone = aside(sketch)
    return [
        note
        for _, note in notes(held, sketches.versions(sketch))
        if note.get(requests.NUMBER) not in gone
    ]


def next_number(held: Holdings, product: str, sketch: Mapping[str, Any], key: str) -> int:
    """The number the next annotation or behaviour note, as `key` says, of the sketch `sketch` of
    `product` takes, one no request of it used, a withdrawn one among them."""
    named = str(sketch.get("id"))
    fulfilled = {
        each for version in sketches.versions(sketch) for each in sketches.FULFILS.ids(version)
    }
    used = [
        number
        for request_id, record in requests.of_product(held, product).items()
        if request_id in fulfilled or requests.redraws(record.data) == named
        for entry in map(as_mapping, as_list(record.data.get(key)))
        if isinstance(number := entry.get(requests.NUMBER), int)
    ]
    return max(used, default=0) + 1


def first_names(versions: Iterable[Mapping[str, Any]]) -> dict[int, str]:
    """The name each element's parts were first drawn under in `versions`, the earliest first, by
    the element's number, without what a further showing adds."""
    found: dict[int, str] = {}
    for version in versions:
        for part in sketches.parts(version):
            if part.element is not None:
                found.setdefault(part.element, _FURTHER.sub("", part.name))
    return found
