"""Whether a page can still be drawn and saved for a sketch request, as the files now stand
(product-development DEC-007 points 5 and 8; DEC-008 point 4): the request is open; each element it
asks for, each a behaviour note or a frame names, and each it calls real, still stands in what it
brings; and, where it draws a sketch again, that sketch is not set aside and has no version since. A
sketcher is started only where, too, the request answers every reason its sketch now needs a look:
one that came later is the person's to answer first. While a sketcher draws, a new reason stops
nothing, and the version it makes needs a look as soon as it is saved (DEC-008 point 7)."""

from __future__ import annotations

from collections.abc import Collection, Iterator, Mapping
from typing import Any

from _lib.common.model import Holdings
from _lib.common.writes import Refused
from _lib.records import kinds
from _lib.records.elements import elements
from _lib.records.shaping import shaping, shaping_writes
from _lib.sketches import sketch_looks, sketch_versions, sketches
from _lib.sketches.requests import sketch_requests as requests


def still_open(request_id: str, data: Mapping[str, Any]) -> None:
    """Refuse a request, `data`, that is no longer open."""
    state = requests.state(data)
    if state != requests.OPEN:
        raise Refused(
            f"the sketch request `{request_id}` is {shaping.called(state)}: write a new one, "
            f"{_asking_again(data, shaping_writes.product_of(request_id))}"
        )


def still_drawable(held: Holdings, product: str, request_id: str, data: Mapping[str, Any]) -> None:
    """Refuse a request, `data`, whose page could no longer be saved, as the files of `product` now
    stand: one that redraws a sketch set aside, or one that has a version since; one that asks to
    draw an element since retired; or one where an element to be drawn anew, called real, or named
    by a note it draws or in a frame, is retired or no longer among those it brings. Names each. A
    retired element that only a branch brings refuses nothing, since the sketcher does not draw
    it."""
    lost = [
        *_of_the_sketch(held, data),
        *(
            f"`{element_id}` {gone}"
            for element_id in kinds.DRAWS.ids(data)
            if (gone := _gone(held, element_id))
        ),
    ]
    brought = requests.brought(held, product, data)
    for element_id, what in _named_too(held, data):
        gone = not_brought(held, element_id, brought, "is no longer")
        if gone is not None:
            lost.append(f"`{element_id}`, which {what}, {gone}")
    if lost:
        raise Refused(
            f"nothing drawn from the sketch request `{request_id}` could be saved any more: "
            f"{'; '.join(lost)}. {withdraw_and_ask_again(request_id, data, product)}"
        )


def _of_the_sketch(held: Holdings, data: Mapping[str, Any]) -> Iterator[str]:
    """What became of the sketch the request `data` draws again that lets it take no version from
    it."""
    named = requests.redraws(data)
    if named is None:
        return
    sketch = sketch_versions.redrawn(held, data)
    if sketch is None:
        yield f"the sketch `{named}` is held no longer"
        return
    if sketches.is_set_aside(sketch.data):
        yield f"the sketch `{named}` is set aside"
    latest = sketches.latest(sketch.data).get(requests.NUMBER)
    if latest != data.get(requests.VERSION):
        yield (
            f"the sketch `{named}` has version {latest}, and this redraws version "
            f"{data.get(requests.VERSION)}"
        )


def _named_too(held: Holdings, data: Mapping[str, Any]) -> Iterator[tuple[str, str]]:
    """The id of each element the request `data` names beside those to draw, and what names it."""
    for element_id in requests.drawn_anew(data):
        yield element_id, "is to be drawn anew"
    sketch = sketch_versions.redrawn(held, data)
    carried = sketch_versions.standing_notes(held, sketch.data) if sketch is not None else []
    for note in (*carried, *requests.notes(data)):
        for element_id in kinds.INVOLVES.ids(note):
            yield element_id, f"behaviour note {note.get(requests.NUMBER)} names"
    for frame in requests.frames(data):
        for each in requests.element_states(frame):
            for element_id in requests.STANDS_IN.ids(each):
                yield element_id, f"frame {frame.get(requests.NUMBER)} says the state of"
    for each in requests.real(data):
        for element_id in requests.IS_REAL.ids(each):
            yield element_id, "is called real"


def all_answered(held: Holdings, product: str, request_id: str, data: Mapping[str, Any]) -> None:
    """Refuse to start a sketcher on the request `data` where the sketch it draws again needs a look
    for a reason that came after the request was written, so that no redraw ends a look the person
    has not taken (DEC-008 point 4). Names each."""
    sketch = sketch_versions.redrawn(held, data)
    if sketch is None:
        return
    later = [
        each.look.said()
        for each in sketch_looks.reasons(held, sketch.data)
        if not each.is_answered_in(data)
    ]
    if later:
        raise Refused(
            f"since the sketch request `{request_id}` was written, its sketch needs a look for "
            f"more: {'; '.join(later)}. "
            f"{withdraw_and_ask_again(request_id, data, product)}, saying of each whether the "
            f"drawing changes for it"
        )


def not_brought(
    held: Holdings, element_id: str, brought: Collection[str], is_not: str = "is not"
) -> str | None:
    """Why a request that brings `brought` cannot show the element `element_id`, or None where it
    can; `is_not` says that it is none of them."""
    record = held.element(element_id)
    if record is not None and not elements.is_retired(record.data):
        there = str(record.data["id"]) in brought
        return None if there else f"{is_not} among the elements the request brings"
    return _gone(held, element_id)


def _gone(held: Holdings, element_id: str) -> str | None:
    """Why the element `element_id` can be drawn no more, or None where it can."""
    record = held.element(element_id)
    if record is None:
        return "is held no longer"
    return "is retired" if elements.is_retired(record.data) else None


def withdraw_and_ask_again(request_id: str, data: Mapping[str, Any], product: str) -> str:
    """What a refused start leaves the person to do of the request `data`."""
    return (
        f"Withdraw it, `pkit product sketch request withdraw {request_id}`, and ask again, "
        f"{_asking_again(data, product)}"
    )


def _asking_again(data: Mapping[str, Any], product: str) -> str:
    """The command that writes a request like `data` again."""
    named = requests.redraws(data)
    if named is not None:
        return f"`pkit product sketch request redraw {named}`"
    return f"`pkit product sketch request new {product}`"
