"""What the commands that write a product's sketch requests share (product-development DEC-007 point
5): what a request serves; the elements it draws and those its behaviour notes name, none of them
retired, and each a note names among those the request brings; its annotations and its notes, each
with its number; and a start of a sketcher, refused where the page could no longer be saved, which
keeps the fingerprint of the shaping point or the variation the request serves, that of the style
the sketcher is given (DEC-008 point 4), and, for each element it brings, its words as they stand
and the fingerprints of its words and of its place, held by the element's number, so a rename makes
nothing kept here stale (DEC-008 point 7)."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping, Sequence
from typing import Any

from _lib import elements, fingerprint, ids, kinds, recording, shaping, shaping_writes
from _lib import sketch_requests as requests
from _lib.acting import Context
from _lib.model import Holdings
from _lib.reading import as_mapping
from _lib.references import Refs
from _lib.shaping_writes import quoted
from _lib.sketch_style import Style
from _lib.writes import Refused


def serving(held: Holdings, product: str, given: str) -> dict[str, Any]:
    """What a request of `product` serves, as it keeps it: the shaping point or the variation
    `given` names, or the product as a whole where `given` is its id. Raises Refused for any
    other id."""
    if given == product:
        return {requests.PRODUCT: product}
    return recording.referenced(held, product, kinds.SERVES, [given])


def drawing(held: Holdings, product: str, given: Iterable[str]) -> dict[str, Any]:
    """The elements `given` names, of `product`, as a request keeps those it draws. Raises Refused
    for one the product does not hold, or one retired."""
    return _in_tree(held, product, kinds.DRAWS, given)


def annotations(given: Sequence[str]) -> list[dict[str, Any]]:
    """The annotations `given` in words, each with its number, from 1. Raises Refused for one with
    no words."""
    return [
        {requests.NUMBER: number, requests.WORDS: _words("--annotation", each)}
        for number, each in enumerate(given, 1)
    ]


def notes(
    held: Holdings, product: str, given: Sequence[Sequence[str]], brought: Collection[str]
) -> list[dict[str, Any]]:
    """The behaviour notes `given`, each its words and then the ids of the elements it names, with
    its number, from 1. Raises Refused for one with no words or naming no element, and for an
    element the product does not hold, one retired, or one not among `brought`, those the request
    brings."""
    found: list[dict[str, Any]] = []
    for number, (said, *element_ids) in enumerate(given, 1):
        words = _words(f"--{kinds.INVOLVES.flag}", said)
        if not element_ids:
            raise Refused(
                f"the note {quoted(words)} names no element: give, after its words, the id of each "
                f"element it involves"
            )
        named = _in_tree(held, product, kinds.INVOLVES, element_ids)
        for element_id in kinds.INVOLVES.ids(named):
            if element_id not in brought:
                raise Refused(
                    f"the note {quoted(words)} names `{element_id}`, which the request does not "
                    f"bring: have it drawn too, `--elements`, or leave it out of the note"
                )
        found.append({requests.NUMBER: number, requests.WORDS: words, **named})
    return found


def _in_tree(held: Holdings, product: str, refs: Refs, given: Iterable[str]) -> dict[str, Any]:
    """The elements `given` names, as `refs` has a request keep them. Raises Refused for one
    retired, or one `recording.referenced` refuses."""
    named = recording.referenced(held, product, refs, given)
    for element_id in refs.ids(named):
        record = held.element(element_id)
        if record is not None and elements.is_retired(record.data):
            raise Refused(f"the element `{element_id}` is retired, and no new request names one")
    return named


def _words(flag: str, given: str) -> str:
    words = given.strip()
    if not words:
        raise Refused(f"`{flag}` is given with no words: write some, or leave the flag out")
    return words


def still_open(request_id: str, data: Mapping[str, Any]) -> None:
    """Refuse a request, `data`, that is no longer open."""
    state = requests.state(data)
    if state != requests.OPEN:
        raise Refused(
            f"the sketch request `{request_id}` is {shaping.called(state)}: write a new one, "
            f"`pkit product sketch request new`"
        )


def still_drawable(held: Holdings, product: str, request_id: str, data: Mapping[str, Any]) -> None:
    """Refuse a request, `data`, whose page could no longer be saved, as the element tree of
    `product` now stands: one that asks to draw an element since retired, or whose note names one
    retired or no longer among those the request brings. Names each. A retired element that only a
    branch brings refuses nothing, since the sketcher does not draw it."""
    lost = [
        f"`{element_id}` {gone}"
        for element_id in kinds.DRAWS.ids(data)
        if (gone := _gone(held, element_id))
    ]
    brought = requests.brought(held, product, data)
    for note in requests.notes(data):
        for element_id in kinds.INVOLVES.ids(note):
            gone = _gone(held, element_id)
            if gone is None and element_id not in brought:
                gone = "is no longer among the elements the request brings"
            if gone is not None:
                number = note.get(requests.NUMBER)
                lost.append(f"`{element_id}`, which behaviour note {number} names, {gone}")
    if lost:
        raise Refused(
            f"nothing drawn from the sketch request `{request_id}` could be saved any more: "
            f"{'; '.join(lost)}. Withdraw it, `pkit product sketch request withdraw {request_id}`, "
            f"and ask again, `pkit product sketch request new {product}`"
        )


def _gone(held: Holdings, element_id: str) -> str | None:
    """Why the element `element_id` can be drawn no more, or None where it can."""
    record = held.element(element_id)
    if record is None:
        return "is held no longer"
    return "is retired" if elements.is_retired(record.data) else None


def started(
    ctx: Context,
    held: Holdings,
    product: str,
    data: Mapping[str, Any],
    sketcher: str,
    style: Style,
) -> dict[str, Any]:
    """The start of `sketcher` on the request `data` of `product`, as the request keeps it: who
    recorded it and the moment, the fingerprint of the shaping point or the variation it serves,
    none for the product as a whole, that of `style`, which the sketcher is given, and each element
    it brings as it now stands. Raises Refused
    where the location no longer holds what it serves."""
    brought = requests.brought(held, product, data)
    return shaping_writes.stamped(
        ctx,
        {
            requests.SKETCHER: sketcher,
            **_served_as_it_stands(held, data),
            requests.STYLE: style.fingerprint(),
            requests.BROUGHT: [_as_it_stands(record.data) for record in brought.values()],
        },
    )


def _served_as_it_stands(held: Holdings, data: Mapping[str, Any]) -> dict[str, Any]:
    named = kinds.SERVES.ids(as_mapping(data.get(requests.SERVES)))
    if not named:
        return {}
    hit = recording.found(held, named[0], kinds.SERVES.kinds)
    taken = fingerprint.of_record(shaping.SERVED_OF[hit.kind], hit.record.data)
    return {requests.SERVED: taken.as_data()}


def _as_it_stands(data: Mapping[str, Any]) -> dict[str, Any]:
    """The element `data` as a start keeps it: its number, its purpose and how it works, which the
    page's outline shows (DEC-007 point 2), and its two fingerprints."""
    numbered = ids.read_numbered(data.get("id"))
    assert numbered is not None
    return {
        requests.NUMBER: numbered.number,
        **{key: words for key in kinds.ELEMENT.fields if (words := data.get(key))},
        requests.FINGERPRINTS: {
            requests.WORDS: fingerprint.of_record(elements.WORDS_OF, data).as_data(),
            requests.PLACE: fingerprint.of_record(elements.PLACE_OF, data).as_data(),
        },
    }
