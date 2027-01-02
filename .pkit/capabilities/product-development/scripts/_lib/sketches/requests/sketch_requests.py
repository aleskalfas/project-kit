"""A product's sketch requests, worked out each time they are read (product-development DEC-007
point 5): a request's state, open, withdrawn or fulfilled; what it serves; the elements it brings,
its elements' branches; its annotations and behaviour notes, each by its number; what it says of
each frame of a storyboard; the field pictures it names (DEC-010 point 9); whether it shows how it
was or an idea, and which elements are real (DEC-015 point 1); the file it names of what its
elements take after (DEC-016 point 2); the sketch it draws again, where it does, and its answer to
each reason that sketch needs a look; the elements it asks to be changed or drawn afresh (DEC-008
point 4); its starts, each a sketcher started on it; the requests that name an element, whether to
draw it or in a note; and each reference a request keeps, wherever it lies in it. What a request
that redraws leaves to its sketch's earlier ones is `sketch_versions`'."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.records import kinds
from _lib.records.elements import elements, taken_over
from _lib.records.references import Reference, Refs, under
from _lib.records.shaping import shaping

#: The keys a sketch request keeps its parts under.
KIND = "kind"
SKETCH_SLUG = "sketch-slug"
SERVES = "serves"
PRODUCT = "product"
QUESTION = shaping.QUESTION
FIELD_PICTURES = "field-pictures"
ANNOTATIONS = "annotations"
NOTES = "behaviour-notes"
FRAMES = "frames"
ELEMENT_STATES = "states"
NUMBER = "number"
WORDS = "words"
STARTS = "starts"
SKETCHER = "sketcher"
SERVED = "served"
BROUGHT = "brought"
TAKEN_OVER_BY = "taken-over-by"
TAKEN_FROM = "from"
STYLE = "style"
FINGERPRINTS = "fingerprints"
PLACE = "place"

#: The keys of a field picture a request names (DEC-010 point 9): its id, beside the person's
#: `words` for what to take from it, and, for one that waits for it, their word that it may be used.
PICTURE = "picture"
MAY_BE_USED = "may-be-used"

#: What a request says it shows, how it was or an idea (DEC-015 point 1), and the keys of each
#: element that is `real` in the first: the real thing it shows, by a plain name or, where a
#: field place holds it, as that place's used thing, beside the `models` meant.
SHOWS = "shows"
HOW_IT_WAS = "how-it-was"
AN_IDEA = "an-idea"
REAL = "real"
THING = "thing"
USED_THING = "used-thing"

#: The key under which a request names the file beside it that holds what it brings of the real
#: things its elements take after (DEC-016 point 2).
TAKES_AFTER = "takes-after"

#: The keys of what a request says of an element's drawing: each to be changed, with words and the
#: views to start `from`. And of a start, each kept view the sketcher may look at, with its `use`:
#: to place as it is, where it fits, or only to draw from (DEC-008 points 4 and 8).
CHANGED = "changed"
FROM = "from"
OFFERED = "views"
USE = "use"
TO_PLACE = "place"
TO_DRAW_FROM = "draw-from"

#: The keys of a request that draws a sketch again: what the person asks to change, in their words;
#: the answers to the reasons the sketch needs a look, each saying what it is `of`, the answer, and
#: the fingerprint of it as it stood; and whether it is in the product's style as it now stands.
ASKS = "asks"
LOOKS = "looks"
OF = "of"
ANSWER = shaping.ANSWER
STANDS = "stands"
RETIRED = "retired"
VIEW = "view"
BROKEN = "broken"
MARK = "mark"

#: What each reason to look at a drawing is told by, beside what it is `of`: an element's number, a
#: retired view's code, or the number of the person's mark. What it serves needs nothing more.
TOLD_BY = {WORDS: NUMBER, PLACE: NUMBER, RETIRED: VIEW, BROKEN: MARK}
NEW_STYLE = "new-style"

#: The person's answers to a reason: the drawing changes for it, or it still holds.
CHANGES = "changes"
HOLDS = "holds"

#: What a request asks for (DEC-007 points 1 and 7).
SKETCH = "sketch"
STORYBOARD = "storyboard"
KINDS = (SKETCH, STORYBOARD)

#: A request's states.
OPEN = "open"
WITHDRAWN = "withdrawn"
FULFILLED = "fulfilled"

#: What the state of a fulfilled request names: the version of a sketch a save made from it.
MADE_IN = Refs("made-in", {"sketch": ids.SKETCH_NAMESPACE}, "The sketch it made.", single=True)
VERSION = "version"

#: The sketch a request draws again, with its `version` beside it, and the element one is changed.
REDRAWS = Refs("redraws", {"redraws": ids.SKETCH_NAMESPACE}, "The sketch to redraw.", single=True)
CHANGES_ONE = Refs(
    "change", {"element": ids.ELEMENT_NAMESPACE}, "The element to change.", single=True
)

#: The element a storyboard's request says the state of, in a frame.
STANDS_IN = Refs(
    "frame", {"element": ids.ELEMENT_NAMESPACE}, "The element whose state it says.", single=True
)

#: The element a request calls real.
IS_REAL = Refs("real", {"element": ids.ELEMENT_NAMESPACE}, "The element that is real.", single=True)


def of_product(held: Holdings, product: str) -> dict[str, Record]:
    """The sketch requests of `product`, by their ids, in id order."""
    return held.of_product(product, ids.SKETCH_REQUEST_NAMESPACE)


def open_ones(held: Holdings, product: str) -> dict[str, Record]:
    """The sketch requests of `product` that are open, by their ids, in id order."""
    return {
        request_id: record
        for request_id, record in of_product(held, product).items()
        if state(record.data) == OPEN
    }


def state(data: Mapping[str, Any]) -> str | None:
    """The name of the latest state of the request `data`, or None where it keeps none."""
    latest = shaping.latest(data)
    return latest.name if latest is not None else None


def served(data: Mapping[str, Any]) -> str | None:
    """The id the request `data` serves, a shaping point's, a variation's or its product's own, or
    None where it names none."""
    serves = as_mapping(data.get(SERVES))
    named = next(iter(kinds.SERVES.ids(serves)), None)
    return named or serves.get(PRODUCT)


def brought(held: Holdings, product: str, data: Mapping[str, Any]) -> dict[str, Record]:
    """The elements the request `data` of `product` brings: those it names to draw, each with every
    element it contains, and every part it takes over from a more general one, as the tree now
    stands (DEC-021 point 4)."""
    return taken_over.branches(held, product, kinds.DRAWS.ids(data))


def annotations(data: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """The annotations the request `data` asks for, in their order."""
    return [as_mapping(each) for each in as_list(data.get(ANNOTATIONS))]


def notes(data: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """The behaviour notes the request `data` holds, in their order."""
    return [as_mapping(each) for each in as_list(data.get(NOTES))]


def frames(data: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """What the request `data` says of each frame of its storyboard, in the frames' order: its
    number, the person's words for what happens there, and the state of each element that
    matters."""
    return [as_mapping(each) for each in as_list(data.get(FRAMES))]


def element_states(frame: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """The state of each element that matters in `frame`, each an element with the person's
    words."""
    return [as_mapping(each) for each in as_list(frame.get(ELEMENT_STATES))]


def field_pictures(data: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """The field pictures the request `data` names, each with the person's words for what to take
    from it."""
    return [as_mapping(each) for each in as_list(data.get(FIELD_PICTURES))]


def shows(data: Mapping[str, Any]) -> str | None:
    """What the request `data` says it shows, `HOW_IT_WAS` or `AN_IDEA`, or None for one written
    before anyone was asked."""
    said = data.get(SHOWS)
    return said if said in (HOW_IT_WAS, AN_IDEA) else None


def real(data: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """Each element the request `data` calls real, with the real thing it shows and the models
    meant, as the file holds them, in their order. `sketch_real_things` reads them with the
    names its product has for them."""
    return [as_mapping(each) for each in as_list(data.get(REAL))]


def takes_after(data: Mapping[str, Any]) -> str | None:
    """The name of the file beside the request `data` that holds what it brings of the real things
    its elements take after, or None where it brings nothing."""
    return as_text(data.get(TAKES_AFTER))


def redraws(data: Mapping[str, Any]) -> str | None:
    """The id of the sketch the request `data` draws again, or None for a new one's."""
    return next(iter(REDRAWS.ids(data)), None)


def changed(data: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """Each element the request `data` asks to be changed, with its words and the views to start
    from."""
    return [as_mapping(each) for each in as_list(data.get(CHANGED))]


def drawn_anew(data: Mapping[str, Any]) -> list[str]:
    """The ids of the elements the request `data` asks to be changed or drawn afresh."""
    return [
        *(each for one in changed(data) for each in CHANGES_ONE.ids(one)),
        *kinds.AFRESH.ids(data),
    ]


def looks(data: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """Each reason to look at the sketch that the request `data` answers, with its answer."""
    return [as_mapping(each) for each in as_list(data.get(LOOKS))]


def about(look: Mapping[str, Any]) -> int | str | None:
    """What the reason that `look` answers is told by, beside what it is of."""
    return look.get(TOLD_BY.get(str(look.get(OF)), ""))


def reason_name(of: str, about: int | str | None) -> str:
    """How the person names a reason to look at a sketch or a kept view: `of` what it is, after what
    it is told by, such as `el-003:words`, `vw-002-el-003-a:retired` or `mark-1:broken`."""
    if about is None:
        return of
    if of == BROKEN:
        return f"{MARK}-{about}:{of}"
    return f"{ids.drawn_number(about) if isinstance(about, int) else about}:{of}"


def starts(data: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """Each start of a sketcher the request `data` records, the latest last."""
    return [as_mapping(each) for each in as_list(data.get(STARTS))]


def start_before(data: Mapping[str, Any], at: datetime) -> Mapping[str, Any]:
    """The latest start the request `data` records that was made by the moment `at`, which a page
    saved then was drawn from, whatever was recorded since; empty where there is none."""
    made = [
        each
        for each in starts(data)
        if (begun := shaping.moment(each.get(shaping.AT))) is not None and begun <= at
    ]
    return made[-1] if made else {}


def numbers_brought(start: Mapping[str, Any]) -> frozenset[int]:
    """The numbers of the elements the request brought when `start`, a start on it, was
    recorded."""
    given = (as_mapping(each).get(NUMBER) for each in as_list(start.get(BROUGHT)))
    return frozenset(number for number in given if isinstance(number, int))


def offered_to_place(start: Mapping[str, Any]) -> frozenset[str]:
    """The codes of the kept views the sketcher of `start` was offered to place, which nothing
    barred at that moment."""
    offered = [as_mapping(each) for each in as_list(start.get(OFFERED))]
    return frozenset(str(each.get(VIEW)) for each in offered if each.get(USE) == TO_PLACE)


def naming(held: Holdings, element_id: str) -> dict[str, Record]:
    """Each sketch request that names the element `element_id`, to draw it, in a behaviour note, in
    a frame or as real, by its id."""
    named = ids.named(element_id)
    if named is None or named.product is None:
        return {}
    return {
        request_id: record
        for request_id, record in of_product(held, named.product).items()
        if elements.concerns(record.data, element_id)
        or notes_naming(record.data, element_id)
        or frames_naming(record.data, element_id)
        or real_as(record.data, element_id)
        or ids.read_numbered(element_id) in map(ids.read_numbered, drawn_anew(record.data))
    }


def notes_naming(data: Mapping[str, Any], element_id: str) -> list[Mapping[str, Any]]:
    """The behaviour notes of the request `data` that name the element `element_id`."""
    return [note for note in notes(data) if elements.concerns(note, element_id)]


def frames_naming(data: Mapping[str, Any], element_id: str) -> list[tuple[Any, str]]:
    """The number of each frame in which the request `data` says the state of the element
    `element_id`, with the person's words for it."""
    number = ids.read_numbered(element_id)
    return [
        (frame.get(NUMBER), str(each.get(WORDS) or ""))
        for frame in frames(data)
        for each in element_states(frame)
        if number is not None and number in map(ids.read_numbered, STANDS_IN.ids(each))
    ]


def real_as(data: Mapping[str, Any], element_id: str) -> str | None:
    """The real thing the request `data` says the element `element_id` shows, by its plain name or
    its used thing's id, or None where it does not call it real."""
    number = ids.read_numbered(element_id)
    for each in real(data):
        if number is not None and number in map(ids.read_numbered, IS_REAL.ids(each)):
            return as_text(each.get(THING)) or as_text(each.get(USED_THING))
    return None


def references(data: Mapping[str, Any]) -> list[Reference]:
    """Each reference the request `data` keeps: what it serves, the sketch it draws again, the
    elements it names to draw, those it asks to be changed or drawn afresh, those each behaviour
    note names, those it says the state of in a frame, those it calls real, and the sketch a save
    made from it. What a start or an answer to a reason recorded is held by an element's number,
    and is no reference."""
    found = [
        *under(f"/{SERVES}", kinds.SERVES.references(as_mapping(data.get(SERVES)))),
        *REDRAWS.references(data),
        *kinds.DRAWS.references(data),
        *kinds.AFRESH.references(data),
    ]
    for index, one in enumerate(changed(data)):
        found += under(f"/{CHANGED}/{index}", CHANGES_ONE.references(one))
    for index, note in enumerate(notes(data)):
        found += under(f"/{NOTES}/{index}", kinds.INVOLVES.references(note))
    for index, frame in enumerate(frames(data)):
        for place, each in enumerate(element_states(frame)):
            at = f"/{FRAMES}/{index}/{ELEMENT_STATES}/{place}"
            found += under(at, STANDS_IN.references(each))
    for index, each in enumerate(real(data)):
        found += under(f"/{REAL}/{index}", IS_REAL.references(each))
    for index, entry in enumerate(as_list(data.get(shaping.STATES))):
        found += under(f"/{shaping.STATES}/{index}", MADE_IN.references(as_mapping(entry)))
    return found
