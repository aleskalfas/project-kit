"""A product's kept views, read from their data files each time (product-development DEC-008 points
1 and 3): the drawings of its elements the person kept, each told by its code, whatever names its id
gives; its states, kept, retired and taken up again; the views an element's collection holds, those
kept and not retired; the line of views a view came down from, whether kept or not, gathered from
the kept views and the sketches; and each reference a data file keeps. What a drawing rests on is
`drawn_on`'s, and whether it needs a look `sketch_looks`'."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from _lib import ids, shaping, sketch_folder, sketches
from _lib.model import Holdings, Record
from _lib.reading import as_list, as_mapping, as_text
from _lib.references import Reference, under

#: The keys a kept view's data file keeps its parts under, beside those a sketch's shares.
CAME_FROM = shaping.CAME_FROM
LINE = "line"
DRAWING = "drawing"
CORRECTIONS = "corrections"
SHORT = "name"

#: Its states. One is in its element's collection unless its latest is `RETIRED`.
KEPT = "kept"
RETIRED = "retired"
TAKEN_UP = sketches.TAKEN_UP


@dataclass(frozen=True)
class View:
    """A kept view: its id, its code, and its file."""

    id: ids.KeptId
    record: Record

    @classmethod
    def of(cls, record: Record) -> View:
        """The view whose data file is `record`, which the location holds by its id."""
        read = ids.read_kept(record.data.get("id"))
        assert read is not None
        return cls(read, record)

    @property
    def data(self) -> Mapping[str, Any]:
        return self.record.data

    @property
    def code(self) -> str:
        return str(self.id.code)

    @property
    def shows(self) -> str:
        """The person's words for what it shows."""
        return as_text(self.data.get(sketch_folder.SHOWS)) or ""

    @property
    def retired(self) -> bool:
        return is_retired(self.data)


@dataclass(frozen=True)
class CameFrom:
    """The codes of the views a view follows, and of those it was changed from."""

    follows: tuple[str, ...] = ()
    changed_from: tuple[str, ...] = ()

    @property
    def all(self) -> tuple[str, ...]:
        return (*self.follows, *self.changed_from)


def of_product(held: Holdings, product: str) -> dict[str, View]:
    """The kept views of `product`, retired ones among them, by their codes, in id order."""
    views = map(View.of, held.of_product(product, ids.VIEW_NAMESPACE).values())
    return {view.code: view for view in views}


def collection(held: Holdings, product: str, element: int) -> list[View]:
    """The collection of the element numbered `element` of `product`: its views kept and not
    retired."""
    kept = of_product(held, product).values()
    return [view for view in kept if view.id.code.element == element and not view.retired]


def is_retired(data: Mapping[str, Any]) -> bool:
    """Whether the person retired the kept view `data` and did not take it up since."""
    state = shaping.latest(data)
    return state is not None and state.name == RETIRED


def showing(kept: Iterable[View], number: int) -> list[View]:
    """Those of `kept` that show the element numbered `number`, as their own or as a part."""
    return [
        view for view in kept if any(part.element == number for part in sketches.parts(view.data))
    ]


def came_from(words: Mapping[str, Any]) -> CameFrom:
    """What `words`, a view's in a sketch's data file, a hand-back or its own file, say it was drawn
    from."""
    follows, changed = (
        tuple(map(str, as_list(words.get(key))))
        for key in (sketch_folder.FOLLOWS, sketch_folder.CHANGED_FROM)
    )
    return CameFrom(follows, changed)


def line(held: Holdings, product: str) -> dict[str, CameFrom]:
    """What each view of `product` was drawn from, by its code, as far as its files say it: those a
    version of a sketch places, those kept, and those these came down from, which stand in a kept
    view's file too, so that they are known without the sketches that drew them (DEC-008 point
    7)."""
    found: dict[str, CameFrom] = {}
    for view in of_product(held, product).values():
        found[view.code] = came_from(view.data)
        for each in map(as_mapping, as_list(view.data.get(LINE))):
            found.setdefault(str(each.get(sketches.VIEW)), came_from(each))
    for record in sketches.of_product(held, product).values():
        for version in sketches.versions(record.data):
            for code, words in as_mapping(version.get(sketches.VIEWS)).items():
                found.setdefault(str(code), came_from(as_mapping(words)))
    return found


def line_of(code: str, known: Mapping[str, CameFrom]) -> list[dict[str, Any]]:
    """Each view that the view `code` came down from, by `known`, and that came from another itself,
    as a kept view's file keeps them, the nearest first."""
    found: list[dict[str, Any]] = []
    left, seen = list(known.get(code, CameFrom()).all), {code}
    while left:
        each = left.pop(0)
        if each in seen:
            continue
        seen.add(each)
        its = known.get(each, CameFrom())
        if its.all:
            found.append({sketches.VIEW: each, **drawn_from(its)})
        left += its.all
    return found


def drawn_from(its: CameFrom) -> dict[str, Any]:
    """`its` as a data file keeps it, a key with none left out."""
    return {
        **({sketch_folder.FOLLOWS: list(its.follows)} if its.follows else {}),
        **({sketch_folder.CHANGED_FROM: list(its.changed_from)} if its.changed_from else {}),
    }


def as_of(data: Mapping[str, Any], moment: datetime) -> dict[str, Any]:
    """The kept view `data` as it stood at `moment`; a state set in that very second counts as set
    after it."""
    states = [
        entry
        for entry in as_list(data.get(shaping.STATES))
        if (at := shaping.moment(as_mapping(entry).get(shaping.AT))) is not None and at < moment
    ]
    return {**data, shaping.STATES: states}


def covered(data: Mapping[str, Any]) -> dict[str, Any]:
    """What the fingerprint of the kept view `data` covers: its drawing, by its digest, and its
    latest retirement, by how many there were and why, so that one retired again differs though the
    reason is the same (DEC-002 point 7; DEC-008 point 7)."""
    retirements = [each for each in shaping.states(data) if each.name == RETIRED]
    latest = (
        {"times": len(retirements), shaping.WHY: retirements[-1].entry.get(shaping.WHY)}
        if retirements
        else {}
    )
    return {DRAWING: data.get(DRAWING), RETIRED: latest}


def references(data: Mapping[str, Any]) -> list[Reference]:
    """Each reference the kept view `data` keeps: its element, and the element each of its parts
    shows. The views it came down from are told by their codes, since not each is kept, and the
    sketch it came from is text (DEC-008 point 3)."""
    found = sketches.SHOWS.references(data)
    for place, part in enumerate(as_list(data.get(sketches.PARTS))):
        found += under(f"/{sketches.PARTS}/{place}", sketches.SHOWS.references(as_mapping(part)))
    return found
