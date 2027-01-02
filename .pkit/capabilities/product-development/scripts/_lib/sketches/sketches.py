"""A product's saved sketches, read from their data files each time (product-development DEC-007
point 6): a sketch's versions, the latest last, each with the request it fulfilled, its annotations,
and its parts, told by the numbers of the elements they show and by how each is cited (point 2;
DEC-008 point 8); whether it is set aside; the sketch a request made; the sketches that show an
element, and the views of a version that do; and each reference a data file keeps. What a sketch was
asked to show stays with its requests (`sketch_requests`, `sketch_versions`)."""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.records.references import Reference, Refs, under
from _lib.records.shaping import shaping
from _lib.sketches import sketch_marks
from _lib.sketches.requests import sketch_requests as requests

#: The keys a sketch's data file keeps its parts under, beside those a request shares.
VERSIONS = "versions"
REQUEST = "request"
OPENED = "opened"
NOT_OPENED = "not-opened-because"
READ_TAKES_AFTER = "takes-after-read"
PARTS = "parts"
NAME = "name"
WITHIN = "within"
GROUPED_IN = "grouped-in"
FRAME = "frame"
VIEW = "view"
MARKS_BESIDE = "marks-beside"
VIEWS = "views"
ELEMENTS = "elements"

#: The keys it keeps what the person decided of it under, and the state that ends a setting aside.
ASIDE = "notes-set-aside"
NOTE = "note"
CONFIRMATIONS = "confirmations"
BECAUSE = "because"
TAKEN_UP = "taken-up"

#: The keys a sketch and a kept view keep under: the person's marks of a break a change made, each
#: with its number; and, in what it rests on, the kept views and the numbers of the marks answered.
BROKEN = "broken"
ANSWERED = "marks-answered"
FINGERPRINT = "fingerprint"

#: The request a version fulfilled, and the element a part shows.
FULFILS = Refs(
    "fulfils", {REQUEST: ids.SKETCH_REQUEST_NAMESPACE}, "The request it fulfilled.", single=True
)
SHOWS = Refs("shows", {"element": ids.ELEMENT_NAMESPACE}, "The element it shows.", single=True)

#: What stands between the names of the parts that hold a part, as it is cited.
_APART = "--"


@dataclass(frozen=True)
class Part:
    """A part of a sketch: its `name`; the `element` it shows, by its number; the names of the parts
    whose views hold it, the outermost first, `within`; its storyboard's `frame`; the code of the
    `view` it holds, each None or empty where there is none; whether it holds marks of its element
    `beside` that view (DEC-008 point 2); and the names of those around it that only group it, in
    the same view or on the page, the outermost first, `grouped_in`."""

    name: str
    element: int | None
    within: tuple[str, ...] = ()
    frame: int | None = None
    view: str | None = None
    beside: bool = False
    grouped_in: tuple[str, ...] = ()

    @property
    def cited(self) -> str:
        """How it is cited after its sketch's id."""
        frame = str(self.frame) if self.frame is not None else None
        return sketch_marks.cited((*self.within, self.name), frame)

    def as_data(self, element_id: str) -> dict[str, Any]:
        """The part as a data file keeps it, showing the element whose id is `element_id`."""
        return {
            NAME: self.name,
            **SHOWS.content({ids.ELEMENT_NAMESPACE: [element_id]}),
            **({WITHIN: _APART.join(self.within)} if self.within else {}),
            **({GROUPED_IN: _APART.join(self.grouped_in)} if self.grouped_in else {}),
            **({FRAME: self.frame} if self.frame is not None else {}),
            **({VIEW: self.view} if self.view is not None else {}),
            **({MARKS_BESIDE: True} if self.beside else {}),
        }


def of_product(held: Holdings, product: str) -> dict[str, Record]:
    """The sketches of `product`, by their ids, in id order."""
    return held.of_product(product, ids.SKETCH_NAMESPACE)


def versions(data: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """The versions of the sketch `data`, the latest last."""
    return [as_mapping(each) for each in as_list(data.get(VERSIONS))]


def latest(data: Mapping[str, Any]) -> Mapping[str, Any]:
    """The latest version of the sketch `data`, which is the sketch; empty where it has none."""
    return next(reversed(versions(data)), {})


def is_set_aside(data: Mapping[str, Any]) -> bool:
    """Whether the person set the sketch `data` aside and did not take it up since."""
    state = shaping.latest(data)
    return state is not None and state.name == shaping.SET_ASIDE


def marks_of_a_break(data: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """Each mark the person made on the sketch or the kept view `data`, that a change broke it."""
    return [as_mapping(each) for each in as_list(data.get(BROKEN))]


def request_of(held: Holdings, version: Mapping[str, Any]) -> Record | None:
    """The request `version` fulfilled, or None where the location does not hold it."""
    named = next(iter(FULFILS.ids(version)), None)
    return held.of_kind(ids.SKETCH_REQUEST_NAMESPACE).get(named) if named is not None else None


def takes_after_unread(version: Mapping[str, Any]) -> bool:
    """Whether `version` was drawn for a request that brings what its elements take after, and its
    sketcher did not say that it read that (DEC-016 point 3)."""
    return version.get(READ_TAKES_AFTER) is False


def parts(version: Mapping[str, Any]) -> list[Part]:
    """The parts of `version`, or of a kept view, in its page's order."""
    return [_part(as_mapping(each)) for each in as_list(version.get(PARTS))]


def _part(entry: Mapping[str, Any]) -> Part:
    shown = ids.read_numbered(next(iter(SHOWS.ids(entry)), None))
    frame = entry.get(FRAME)
    return Part(
        name=as_text(entry.get(NAME)) or "",
        element=shown.number if shown is not None else None,
        within=_names(entry.get(WITHIN)),
        frame=frame if isinstance(frame, int) else None,
        view=as_text(entry.get(VIEW)),
        beside=entry.get(MARKS_BESIDE) is True,
        grouped_in=_names(entry.get(GROUPED_IN)),
    )


def _names(joined: object) -> tuple[str, ...]:
    given = as_text(joined)
    return tuple(given.split(_APART)) if given else ()


def as_kept(kept: Sequence[Part], drawn: Sequence[Part]) -> list[Part]:
    """The parts `drawn`, as their page has them, to compare with those `kept`: what groups a part
    is left out where the file says nothing of it, as one kept before that was."""
    says = [bool(each.grouped_in) for each in kept[: len(drawn)]]
    says += [True] * (len(drawn) - len(says))
    return [
        each if told else replace(each, grouped_in=())
        for each, told in zip(drawn, says, strict=True)
    ]


def views_around(drawn: Sequence[Part]) -> list[tuple[str, ...]]:
    """For each of the parts `drawn`, in their order, the codes of the views it stands in, the one
    right around it first."""
    holding = {(part.frame, *part.within, part.name): part.view for part in drawn}
    around = (
        [holding.get((part.frame, *part.within[:deep])) for deep in range(len(part.within), 0, -1)]
        for part in drawn
    )
    return [tuple(code for code in codes if code is not None) for codes in around]


def parts_around(drawn: Sequence[Part]) -> list[tuple[Part, ...]]:
    """For each of the parts `drawn`, in their order, those it is drawn as a part of, the nearest
    first: each whose view holds it, and each that only groups it, where its file says so, without
    the view that one may hold beside it."""
    named = {(part.frame, *part.within, part.name): part for part in drawn}

    def around(part: Part) -> Iterator[Part]:
        at: Part | None = part
        for deep in range(len(part.within), -1, -1):
            view = (part.frame, *part.within[:deep])
            for name in reversed(at.grouped_in if at is not None else ()):
                if (group := named.get((*view, name))) is not None:
                    yield replace(group, view=None, beside=False)
            at = named.get(view) if deep else None
            if at is not None:
                yield at

    return [tuple(around(part)) for part in drawn]


def showing_views(drawn: Sequence[Part], number: int) -> list[str]:
    """The codes of the views that show the element numbered `number` among the parts `drawn`: its
    own, and each it stands inside, at any depth."""
    found = [
        code
        for part, around in zip(drawn, views_around(drawn), strict=True)
        if part.element == number
        for code in (part.view, *around)
    ]
    return list(dict.fromkeys(code for code in found if code is not None))


def held_in(drawn: Sequence[Part], view: str) -> list[tuple[int | None, Part]]:
    """Each of the parts `drawn` that stands in the view whose code is `view`, at any depth, after
    the number of the element whose view stands right around it."""
    return [
        (_element_of(around[0]), part)
        for part, around in zip(drawn, views_around(drawn), strict=True)
        if view in around
    ]


def drawn_as_parts_in(drawn: Sequence[Part], view: str) -> list[tuple[int, ...]]:
    """For each that `held_in` gives of the view whose code is `view`, in the same order, the
    numbers of the elements it is drawn as a part of there, the nearest first, that view's own the
    last."""
    found: list[tuple[int, ...]] = []
    for around in parts_around(drawn):
        codes = [each.view for each in around]
        if view in codes:
            inside = around[: codes.index(view) + 1]
            found.append(tuple(each.element for each in inside if each.element is not None))
    return found


def holders(drawn: Sequence[Part], number: int) -> set[int]:
    """The numbers of the elements in whose views those of the parts `drawn` that show the element
    numbered `number` stand, each the one right around the part."""
    found = (
        _element_of(around[0])
        for part, around in zip(drawn, views_around(drawn), strict=True)
        if part.element == number and around
    )
    return {each for each in found if each is not None}


def drawn_within(drawn: Sequence[Part], number: int) -> set[int]:
    """The numbers of the elements that those of the parts `drawn` that show the element numbered
    `number` are drawn as a part of, at any depth."""
    return {
        each.element
        for part, around in zip(drawn, parts_around(drawn), strict=True)
        if part.element == number
        for each in around
        if each.element is not None
    }


def _element_of(view: str) -> int | None:
    """The number of the element the view whose code is `view` draws (DEC-008 point 1)."""
    code = ids.read_view_code(view)
    return code.element if code is not None else None


def annotations(version: Mapping[str, Any]) -> list[int]:
    """The numbers of the annotations `version` draws, as its request gives them."""
    given = (
        as_mapping(each).get(requests.NUMBER) for each in as_list(version.get(requests.ANNOTATIONS))
    )
    return [number for number in given if isinstance(number, int)]


def made_from(
    held: Holdings, product: str, request_id: str
) -> tuple[Record, Mapping[str, Any]] | None:
    """The sketch of `product`, and the version of it, that a save made from the request
    `request_id`, or None where none did."""
    return next(
        (
            (record, version)
            for record in of_product(held, product).values()
            for version in versions(record.data)
            if request_id in FULFILS.ids(version)
        ),
        None,
    )


def showing(held: Holdings, element_id: str) -> dict[str, list[Part]]:
    """The parts of each sketch, by its id, whose latest version shows the element `element_id`."""
    named, wanted = ids.named(element_id), ids.read_numbered(element_id)
    if named is None or named.product is None or wanted is None:
        return {}
    found = {
        sketch_id: [part for part in parts(latest(record.data)) if part.element == wanted.number]
        for sketch_id, record in of_product(held, named.product).items()
    }
    return {sketch_id: shown for sketch_id, shown in found.items() if shown}


def references(data: Mapping[str, Any]) -> list[Reference]:
    """Each reference the sketch `data` keeps: the request each version fulfilled, and the element
    each part shows. What it rests on is held by an element's number, and is no reference."""
    found: list[Reference] = []
    for index, version in enumerate(versions(data)):
        at = f"/{VERSIONS}/{index}"
        found += under(at, FULFILS.references(version))
        for place, part in enumerate(as_list(version.get(PARTS))):
            found += under(f"{at}/{PARTS}/{place}", SHOWS.references(as_mapping(part)))
    return found
