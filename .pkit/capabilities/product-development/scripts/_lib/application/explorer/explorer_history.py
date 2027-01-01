"""What happened to a product's elements, sketch requests, sketches and kept views, as the sketch
explorer shows it: each thing with who, when and why, as far as its file says, in the order of time,
which each file keeps to the second (product-development DEC-007 point 6; DEC-008 point 3). A change
to an element, and to the words or the name of a kept view, stands with what stood before it and
what stood after. Each is worked out from the files and never stored."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from datetime import datetime, timezone
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.records import kinds
from _lib.records.elements import acts_on, elements, kind_of
from _lib.records.shaping import shaping
from _lib.sketches import sketch_versions, sketches
from _lib.sketches.kept_views import kept_views
from _lib.sketches.kept_views.kept_views import View
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.saving import sketch_folder

#: What can happen, beside a state an element, a request, a sketch or a kept view was put in, which
#: is told by its name.
WRITTEN = "written"
CHANGED = "changed"
ASKED = "asked"
ASKED_AGAIN = "asked-again"
STARTED = "started"
DRAWN = "drawn"
CONFIRMED = "confirmed"
BROKEN = "broken"
NOTE_SET_ASIDE = "note-set-aside"
CORRECTED = "corrected"

#: Where a thing stands whose file gives no moment that can be read: after all that do.
_UNDATED = datetime.max.replace(tzinfo=timezone.utc)

Event = dict[str, Any]


def of_product(held: Holdings, product: str) -> list[Event]:
    """Everything that happened to the elements, the requests, the sketches and the kept views of
    `product`, the earliest first. Of what happened in one second, an element comes before the
    request that names it, a request before the sketch drawn for it, and a sketch before the view
    kept from it."""
    found = [
        *(*_elements(held, product), *_requests(held, product)),
        *(*_sketches(held, product), *_views(held, product)),
    ]
    return sorted(found, key=lambda event: shaping.moment(event[shaping.AT]) or _UNDATED)


def _event(what: str, about: str, entry: Mapping[str, Any], *concerns: str, **more: Any) -> Event:
    """What happened to `about`, as `entry` keeps who, when and why, and each other thing it
    `concerns`."""
    return {
        "what": what,
        "about": about,
        "by": as_text(entry.get("by")),
        shaping.AT: as_text(entry.get(shaping.AT)),
        shaping.WHY: as_text(entry.get(shaping.WHY)),
        "concerns": list(dict.fromkeys((about, *concerns))),
        **more,
    }


# --- an element -----------------------------------------------------------------------------------


def _elements(held: Holdings, product: str) -> Iterator[Event]:
    for element_id, record in elements.of_product(held, product).items():
        for state in shaping.states(record.data):
            what = WRITTEN if state.name == elements.ACTIVE else state.name
            yield _event(what, element_id, state.entry)
        for at, entry in enumerate(elements.history(record.data)):
            changes = [
                {
                    "field": key,
                    "was": _said(held, key, as_mapping(entry.get(elements.BEFORE)).get(key)),
                    "now": _said(held, key, _after(record.data, at, key)),
                }
                for key in map(str, as_list(entry.get(elements.CHANGED)))
            ]
            containers = [
                each
                for change in changes
                if change["field"] == elements.CONTAINER
                for each in (change["was"], change["now"])
                if each
            ]
            yield _event(CHANGED, element_id, entry, *containers, changes=changes)


def _after(data: Mapping[str, Any], at: int, key: str) -> object:
    """What the element `data` held under `key` once the change its history keeps at `at` was made:
    what the next change to it found, or what it holds now."""
    for entry in elements.history(data)[at + 1 :]:
        if key in as_list(entry.get(elements.CHANGED)):
            return as_mapping(entry.get(elements.BEFORE)).get(key)
    return elements.name_of(data) if key == elements.NAME else data.get(key)


def _said(held: Holdings, key: str, value: object) -> str | None:
    """`value`, which an element held under `key`, in words, a container by its present id; None
    where it held nothing."""
    if value is None:
        return None
    if key == elements.CONTAINER:
        named = next(iter(kinds.CONTAINER.ids({key: value})), None)
        record = held.element(named) if named is not None else None
        return str(record.data["id"]) if record is not None else named
    if key == elements.STANDS_FOR:
        return elements.stood_said(as_mapping(value))
    if key in kind_of.KEYS:
        return kind_of.said(key, value)
    if key == acts_on.ACTS_ON:
        return acts_on.said(value)
    return str(value)


# --- a request, a sketch and a kept view ----------------------------------------------------------


def _requests(held: Holdings, product: str) -> Iterator[Event]:
    for request_id, record in requests.of_product(held, product).items():
        data = record.data
        states = shaping.states(data)
        made = [each for state in states for each in requests.MADE_IN.ids(state.entry)]
        concerns = [*_named_by(held, data), *requests.REDRAWS.ids(data), *made]
        again = requests.redraws(data) is not None
        asked_for = data.get(requests.ASKS if again else requests.QUESTION)
        for state in states:
            if state.name == requests.OPEN:
                asked = {**state.entry, shaping.WHY: asked_for}
                yield _event(ASKED_AGAIN if again else ASKED, request_id, asked, *concerns)
            elif state.name != requests.FULFILLED:  # What fulfilled it is told as the drawing.
                yield _event(state.name, request_id, state.entry, *concerns)
        for start in requests.starts(data):
            sketcher = as_text(start.get(requests.SKETCHER))
            yield _event(STARTED, request_id, start, *concerns, sketcher=sketcher)


def _named_by(held: Holdings, data: Mapping[str, Any]) -> list[str]:
    """The elements the request `data` names, to draw, to change, in a note or in a frame, by their
    present ids."""
    named = [*kinds.DRAWS.ids(data), *requests.drawn_anew(data)]
    for note in requests.notes(data):
        named += kinds.INVOLVES.ids(note)
    for frame in requests.frames(data):
        for each in requests.element_states(frame):
            named += requests.STANDS_IN.ids(each)
    return _held_of(held, named)


def _held_of(held: Holdings, named: list[str]) -> list[str]:
    """The present ids of the elements `named` that the location holds."""
    records = (held.element(each) for each in named)
    return [str(record.data["id"]) for record in records if record is not None]


def _sketches(held: Holdings, product: str) -> Iterator[Event]:
    of_number = elements.by_number(held, product)
    for sketch_id, record in sketches.of_product(held, product).items():
        yield from _decided(held, sketch_id, record.data)
        purpose = sketch_versions.purpose_of(held, record.data)
        for version in sketches.versions(record.data):
            shown = (of_number.get(part.element or 0) for part in sketches.parts(version))
            entry = {
                "by": version.get(requests.SKETCHER),
                shaping.AT: version.get(shaping.AT),
                shaping.WHY: purpose.get(requests.QUESTION),
            }
            yield _event(
                DRAWN,
                sketch_id,
                entry,
                *sketches.FULFILS.ids(version),
                *(str(each.data["id"]) for each in shown if each is not None),
                version=ids.version_cited(sketch_id, version.get(requests.NUMBER, "")),
            )


def _decided(held: Holdings, sketch_id: str, data: Mapping[str, Any]) -> Iterator[Event]:
    """What the person decided of the sketch `data` since it was drawn, a behaviour note of it set
    aside among it."""
    yield from _of_a_drawing(sketch_id, data)
    notes = {
        note.get(requests.NUMBER): (str(request.data["id"]), note)
        for request, note in sketch_versions.notes(held, sketches.versions(data))
    }
    for number, entry in sketch_versions.aside(data).items():
        request_id, note = notes.get(number, (sketch_id, {}))
        yield _event(
            NOTE_SET_ASIDE,
            sketch_id,
            entry,
            request_id,
            *_held_of(held, kinds.INVOLVES.ids(note)),
            note=number,
            words=as_text(note.get(requests.WORDS)),
        )


def _of_a_drawing(about: str, data: Mapping[str, Any], *concerns: str) -> Iterator[Event]:
    """What the person decided of the sketch or the kept view `data`, found on the page by `about`:
    each state they put it in, that it still holds, and that a change broke it."""
    for state in shaping.states(data):
        yield _event(state.name, about, state.entry, *concerns)
    for entry in map(as_mapping, as_list(data.get(sketches.CONFIRMATIONS))):
        because = {**entry, shaping.WHY: entry.get(sketches.BECAUSE)}
        yield _event(CONFIRMED, about, because, *concerns)
    for mark in sketches.marks_of_a_break(data):
        yield _event(BROKEN, about, mark, *concerns)


def _views(held: Holdings, product: str) -> Iterator[Event]:
    """What happened to each kept view, found by its code, which concerns its element and the sketch
    it was kept from."""
    for code, view in kept_views.of_product(held, product).items():
        came_from = as_text(view.data.get(kept_views.CAME_FROM)) or ""
        concerns = (view.id.element, came_from.rpartition("--v")[0])
        yield from _of_a_drawing(code, view.data, *concerns)
        yield from _corrections(view, *concerns)


def _corrections(view: View, *concerns: str) -> Iterator[Event]:
    """Each time the words or the short name of `view` were corrected, the latest first."""
    now: dict[str, Any] = {sketch_folder.SHOWS: view.shows, kept_views.SHORT: view.id.short}
    for entry in reversed(as_list(view.data.get(kept_views.CORRECTIONS))):
        before = as_mapping(as_mapping(entry).get(elements.BEFORE))
        changes = [
            {"field": key, "was": as_text(before[key]), "now": now[key]}
            for key in now
            if key in before
        ]
        yield _event(CORRECTED, view.code, as_mapping(entry), *concerns, changes=changes)
        now |= before
