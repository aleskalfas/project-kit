"""The lines a product's sketch requests take in the read-only commands, `show` and `status`
(product-development DEC-007 point 5; DEC-002 point 11): the open requests of a product, each with
what it asks for and whether a sketcher was started on it; and one request, with what it serves, its
question, the version it redraws and what changes of it, the elements it names and those they bring,
what it shows, how it was, with each real thing, or an idea, its field pictures, its annotations and
behaviour notes, those a sketch drawn again brings among them, what it says of each frame, its
states and each start of a sketcher; and the requests that name one element, each with its behaviour
notes and its frames that do. Each is worked out from the files and never stored, and returned as
lines for the command to print."""

from __future__ import annotations

from collections.abc import Collection, Mapping
from typing import Any

from _lib.common import ids, layout
from _lib.common.model import Holdings, Record
from _lib.common.phrasing import count as _count
from _lib.common.phrasing import line as _line
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use.places.field_places import Around
from _lib.records import kinds
from _lib.records.elements import element_lines, elements, taken_over
from _lib.records.shaping import shaping
from _lib.sketches import sketch_versions, sketches
from _lib.sketches.requests import sketch_element_words, sketch_real_things
from _lib.sketches.requests import sketch_requests as requests


def open_lines(held: Holdings, product: str, indent: str) -> list[str]:
    """The lines that list the open sketch requests of `product`; none where it has none."""
    found = requests.open_ones(held, product)
    if not found:
        return []
    lines = [f"{indent}open sketch requests:"]
    for request_id, record in found.items():
        data = record.data
        begun = requests.starts(data)
        last = (
            f"{begun[-1].get(requests.SKETCHER, '')} started {begun[-1].get(shaping.AT, '')}"
            if begun
            else "no sketcher started yet"
        )
        purpose = sketch_versions.purpose(held, data)
        again = f"{_redraws(data)}, asking {_asks(data)}; " if requests.redraws(data) else ""
        lines.append(
            f"{indent}  {request_id}  a {purpose.get(requests.KIND, '')}: {_question(purpose)}  "
            f"({again}serves {requests.served(purpose)}; {last})"
        )
    return lines


def request_lines(held: Holdings, request_id: str, record: Record, read_by: Around) -> list[str]:
    """The lines `show` gives the sketch request `record`: everything it asks for, its states and
    its starts. `read_by` is what its product keeps of its field, which names the real things it
    shows."""
    data = record.data
    named = ids.named(request_id)
    product = named.product if named is not None and named.product else ""
    purpose = sketch_versions.purpose(held, data)
    lines = [
        f"{request_id}  a request for a {purpose.get(requests.KIND, '')}, "
        f"{shaping.called(requests.state(data))}",
        *(_again(held, data) if requests.redraws(data) else _named(data)),
        *_drawn_anew(data),
        *purpose_lines(held, purpose),
        *shown_lines(data, read_by),
        "  elements to draw:",
    ]
    asked = kinds.DRAWS.ids(data)
    lines += [f"    {_drawn(held, data, each)}" for each in asked]
    contained = [
        element for element in requests.brought(held, product, data) if element not in asked
    ]
    lines.append("  which bring with them:" if contained else "  which bring no other element")
    taken = taken_over.parts_taken(held, product, asked)
    lines += [
        f"    {_drawn(held, data, each)}"
        + (f"  (taken over from {taken[each]})" if each in taken else "")
        for each in contained
    ]
    lines += _in_others_words(held, product, data)
    if pictures := requests.field_pictures(data):
        lines.append("  field pictures the sketcher sees:")
        lines += [f"    {_picture(each)}" for each in pictures]
    annotations = requests.annotations(data)
    lines.append("  annotations:" if annotations else "  annotations: none asked for")
    lines += [f"    {_numbered(each)}" for each in annotations]
    notes = [*_brought(held, data), *requests.notes(data)]
    lines.append("  behaviour notes:" if notes else "  behaviour notes: none")
    for note in notes:
        lines.append(f"    {_numbered(note)}")
        lines.append(f"      names {', '.join(kinds.INVOLVES.ids(note))}")
    lines += frame_lines(data)
    lines.append("  states, the latest last:")
    lines += [f"    {_state(each)}" for each in shaping.states(data)]
    starts = requests.starts(data)
    lines.append("  sketchers started, the latest last:" if starts else "  sketchers started: none")
    for start in starts:
        kept = _count(len(as_list(start.get(requests.BROUGHT))), "element", "elements")
        lines.append(
            f"    {start.get(requests.SKETCHER, '')}{element_lines.because(start)}, with the words "
            f"of {kept} as they stood{_offered(start)}"
        )
    return lines


def naming_lines(held: Holdings, element_id: str) -> list[str]:
    """The lines that list the sketch requests that name the element `element_id`, each with its
    state, its question, each of its behaviour notes that names the element, its state in each
    frame that says it and the real thing it shows, where it is called real."""
    found = requests.naming(held, element_id)
    lines = ["  sketch requests naming it:" if found else "  sketch requests naming it: none"]
    for request_id, record in found.items():
        state = shaping.called(requests.state(record.data))
        purpose = sketch_versions.purpose(held, record.data)
        question = _line(as_text(purpose.get(requests.QUESTION)) or "")
        aside = _set_aside(held, record)
        lines.append(f"    {request_id}  {state}: {question}")
        for note in requests.notes_naming(record.data, element_id):
            words = _line(as_text(note.get(requests.WORDS)) or "")
            number = note.get(requests.NUMBER, "")
            gone = ", set aside" if number in aside else ""
            lines.append(f"      behaviour note {number}{gone}: {words}")
        for number, stands in requests.frames_naming(record.data, element_id):
            lines.append(f"      in frame {number}: {_line(stands)}")
        if (thing := requests.real_as(record.data, element_id)) is not None:
            lines.append(f"      real there: {_line(thing)}")
    return lines


def shown_lines(data: Mapping[str, Any], read_by: Around) -> list[str]:
    """The lines that say whether the request `data` shows how it was or an idea, and each real
    thing of the first, with the element that shows it (DEC-015 point 1)."""
    return [
        f"  shows: {sketch_real_things.shown(data)}",
        *(
            f"    {each.element} real: {each.said}"
            for each in sketch_real_things.of_request(data, read_by)
        ),
    ]


def frame_lines(data: Mapping[str, Any]) -> list[str]:
    """The lines that say what the request `data` tells of each frame of its storyboard; none where
    it tells of none."""
    told = requests.frames(data)
    lines = ["  what happens, frame by frame:"] if told else []
    for frame in told:
        lines.append(f"    {_numbered(frame)}")
        for each in requests.element_states(frame):
            named = ", ".join(requests.STANDS_IN.ids(each))
            lines.append(f"      {named}: {_line(as_text(each.get(requests.WORDS)) or '')}")
    return lines


def listed(held: Holdings, request: Mapping[str, Any] | None, element: Record) -> str:
    """The line the element `element` takes in a list of what `request` has drawn, or of what a
    sketch drawn for it shows, with what it is for there."""
    return element_lines.listed(
        element, sketch_element_words.of(held, request, element.data).purpose
    )


def _drawn(held: Holdings, request: Mapping[str, Any], element_id: str) -> str:
    record = held.element(element_id)
    return listed(held, request, record) if record is not None else f"{element_id}  (not held)"


def _in_others_words(held: Holdings, product: str, data: Mapping[str, Any]) -> list[str]:
    """The lines that say of each element the request `data` brings which of its words are those of
    the element it is a kind of, and what it acts on that is brought too."""
    present = elements.ids_by_number(held, product)
    found = [
        f"    {element_id}{f', in the words of {present.get(each.whose)}' if each.whose else ''}: "
        f"{_line(each.words)}"
        for element_id, record in requests.brought(held, product, data).items()
        for each in sketch_element_words.of(held, data, record.data).said
        if each.whose or each.part == sketch_element_words.ACTS
    ]
    return ["  what they have from others, and act on:", *found] if found else []


def _set_aside(held: Holdings, request: Record) -> Collection[int]:
    """The numbers of the notes set aside of the sketch `request` made a version of, if any."""
    state = shaping.latest(request.data)
    made = requests.MADE_IN.ids(state.entry) if state is not None else []
    sketch = held.of_kind(ids.SKETCH_NAMESPACE).get(made[0]) if made else None
    return sketch_versions.aside(sketch.data) if sketch is not None else ()


def _picture(entry: Mapping[str, Any]) -> str:
    """A field picture a request names, with what to take from it, and whose word it is that one
    which waited for it may be used."""
    word = as_mapping(entry.get(requests.MAY_BE_USED))
    may = f"  (may be used, said {word.get('by', '')}, {word.get(shaping.AT, '')})" if word else ""
    words = _line(as_text(entry.get(requests.WORDS)) or "")
    return f"{entry.get(requests.PICTURE, '')}: {words}{may}"


def _offered(start: Mapping[str, Any]) -> str:
    """The kept views the sketcher of `start` was offered, by their use."""
    said = {requests.TO_PLACE: "to place", requests.TO_DRAW_FROM: "only to draw from"}
    offered = [as_mapping(each) for each in as_list(start.get(requests.OFFERED))]
    listed = [
        f"{', '.join(codes)} {how}"
        for use, how in said.items()
        if (codes := [str(e.get("view")) for e in offered if e.get(requests.USE) == use])
    ]
    return f", and the kept views {'; '.join(listed)}" if listed else ""


def _named(data: Mapping[str, Any]) -> list[str]:
    return [f"  the sketch's slug: {data.get(requests.SKETCH_SLUG, '')}"]


def _again(held: Holdings, data: Mapping[str, Any]) -> list[str]:
    """The lines that say what the request `data` asks of the version it redraws, whose page it
    names."""
    lines = [f"  {_redraws(data)}"]
    sketch = sketch_versions.redrawn(held, data)
    if sketch is not None:
        latest = sketches.latest(sketch.data).get(requests.NUMBER)
        version = data.get(requests.VERSION)
        page = layout.sketch_page_path(sketch.rel, version if version != latest else None)
        lines.append(f"  that version's page: {page}")
    lines.append(f"  asks to change: {_asks(data)}")
    for each in requests.looks(data):
        name = requests.reason_name(str(each.get(requests.OF)), requests.about(each))
        holds = each.get(requests.ANSWER) == requests.HOLDS
        said = "the drawing still holds for" if holds else "the drawing changes for"
        lines.append(f"  {said}: {name}")
    new = "the product's as it now stands" if data.get(requests.NEW_STYLE) else "that version's"
    return [*lines, "  every other view of that version stays unchanged", f"  style: {new}"]


def _drawn_anew(data: Mapping[str, Any]) -> list[str]:
    """The lines that say which elements the request `data` asks to be changed, and from which
    views, and which to be drawn afresh."""
    lines = []
    for one in requests.changed(data):
        words = _line(as_text(one.get(requests.WORDS)) or "")
        views = ", ".join(map(str, as_list(one.get(requests.FROM))))
        lines.append(f"  changed: {requests.CHANGES_ONE.said(one)}: {words}  (from {views})")
    return [*lines, *(f"  drawn afresh: {each}" for each in kinds.AFRESH.ids(data))]


def _brought(held: Holdings, data: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """The behaviour notes an open request `data` brings from the sketch it draws again."""
    sketch = sketch_versions.redrawn(held, data)
    if sketch is None or requests.state(data) != requests.OPEN:
        return []
    return sketch_versions.standing_notes(held, sketch.data)


def _redraws(data: Mapping[str, Any]) -> str:
    cited = ids.version_cited(requests.redraws(data) or "", data.get(requests.VERSION, ""))
    return f"redraws {cited}"


def _asks(data: Mapping[str, Any]) -> str:
    return _line(as_text(data.get(requests.ASKS)) or "")


def purpose_lines(held: Holdings, data: Mapping[str, Any]) -> list[str]:
    """The lines that say what the sketch whose first request is `data` serves, and its
    question."""
    return [f"  serves: {_serves(held, data)}", f"  question: {_question(data)}"]


def _state(state: shaping.State) -> str:
    """A state of a request, with who set it, or, where a save did, what it made."""
    if state.name != requests.FULFILLED:
        return f"{shaping.called(state.name)}{element_lines.because(state.entry)}"
    made = ", ".join(requests.MADE_IN.ids(state.entry))
    cited = ids.version_cited(made, state.entry.get(requests.VERSION, ""))
    return f"fulfilled by {cited} ({state.entry.get(shaping.AT, '')})"


def _question(data: Mapping[str, Any]) -> str:
    return _line(as_text(data.get(requests.QUESTION)) or "")


def _numbered(entry: Mapping[str, Any]) -> str:
    return f"{entry.get(requests.NUMBER, '')}. {_line(as_text(entry.get(requests.WORDS)) or '')}"


def _serves(held: Holdings, data: Mapping[str, Any]) -> str:
    """What the request `data` serves, with the question of the shaping point or the idea of the
    variation it names."""
    served = requests.served(data) or ""
    hit = held.find(served)
    if hit is None:
        return f"{served}, the product as a whole" if served in held.products else served
    words = as_text(hit.record.data.get(shaping.QUESTION)) or as_text(
        hit.record.data.get(shaping.IDEA)
    )
    return f"{served}, {_line(words or '')}"
