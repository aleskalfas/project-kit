"""What a sketch request asks a sketcher to draw, as plain values the check of a page reads: the
request's number and kind, the elements it names and those they bring, as the element tree now
stands or as it stood when a page was saved, and its annotations and behaviour notes by their
numbers; and, where it draws a sketch again, what it takes from the version it redraws: that
version's views, the names its parts keep, and the sketch's notes (DEC-007 points 2 and 5; DEC-008
point 4). An element is told by its number throughout (point 3)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any

from _lib import elements, ids, kinds, sketch_versions, sketches
from _lib import sketch_requests as requests
from _lib.model import Holdings
from _lib.reading import as_text


@dataclass(frozen=True)
class Element:
    """An element of the product: its number and present name, whether it is retired, the numbers of
    itself and of all it contains, at any depth, and the names it had before."""

    number: int
    name: str
    retired: bool
    branch: frozenset[int]
    former: frozenset[str] = frozenset()

    def __str__(self) -> str:
        """The element as a sketch's page names it."""
        return ids.drawn_id(self.number, self.name)


@dataclass(frozen=True)
class Note:
    """A behaviour note: its number, its words, and the numbers of the elements it names."""

    number: int
    words: str
    elements: tuple[int, ...]


@dataclass(frozen=True)
class Redraw:
    """What a request that draws a sketch again asks of the `version` it redraws: the codes of the
    `views` that version places, the numbers of the elements to be drawn `anew`, changed or afresh,
    whether the drawing is in the new style, and the name each element's parts were first drawn
    under in the sketch, by its number."""

    version: int
    views: frozenset[str]
    anew: frozenset[int]
    new_style: bool
    names: Mapping[int, str]


@dataclass(frozen=True)
class Asked:
    """What a request asks: its number, whether for a storyboard, the numbers of the elements it
    names and of all those bring, the numbers of its annotations, the notes to draw, every element
    the product holds, by its number, what it asks of the version it redraws, None for a new sketch,
    and the numbers of the sketch's notes that are set aside."""

    number: int
    storyboard: bool
    named: tuple[int, ...]
    brought: frozenset[int]
    annotations: tuple[int, ...]
    notes: tuple[Note, ...]
    held: Mapping[int, Element]
    redraw: Redraw | None = None
    aside: frozenset[int] = frozenset()

    def carries(self, code: str | None) -> bool:
        """Whether the view whose code is `code` stands in the version redrawn, and so is carried
        from it."""
        return self.redraw is not None and code in self.redraw.views

    def part_name(self, element: Element) -> str:
        """The name the parts showing `element` take, but for what a further showing adds: the one
        they were first drawn under in the sketch, or its present one."""
        first = self.redraw.names.get(element.number) if self.redraw is not None else None
        return first or element.name


def read(held: Holdings, product: str, data: Mapping[str, Any]) -> Asked:
    """What the request `data` of `product` asks, as the files `held` stand."""
    sketch = sketch_versions.redrawn(held, data)
    earlier = sketches.versions(sketch.data) if sketch is not None else []
    gone = frozenset(sketch_versions.aside(sketch.data)) if sketch is not None else frozenset()
    return _asked(held, product, data, earlier, gone)


def _asked(
    held: Holdings,
    product: str,
    data: Mapping[str, Any],
    earlier: Sequence[Mapping[str, Any]],
    gone: frozenset[int],
) -> Asked:
    """What the request `data` of `product` asks, where its sketch has the versions `earlier`, and
    the notes whose numbers are `gone` are set aside."""
    noted = [note for _, note in sketch_versions.notes(held, earlier)] + requests.notes(data)
    tree = _tree(held, product)
    named = _numbers(kinds.DRAWS.ids(data))
    return Asked(
        number=_number(str(data["id"])),
        storyboard=sketch_versions.purpose(held, data).get(requests.KIND) == requests.STORYBOARD,
        named=named,
        brought=frozenset().union(*(tree[each].branch for each in named if each in tree)),
        annotations=tuple(_given(each) for each in requests.annotations(data)),
        notes=tuple(
            Note(
                _given(note),
                as_text(note.get(requests.WORDS)) or "",
                _numbers(kinds.INVOLVES.ids(note)),
            )
            for note in noted
            if _given(note) not in gone
        ),
        held=tree,
        redraw=_redraw(data, earlier),
        aside=gone,
    )


def _redraw(data: Mapping[str, Any], earlier: Sequence[Mapping[str, Any]]) -> Redraw | None:
    """What the request `data` asks of the last of the versions `earlier`, None where there is
    none."""
    if not earlier:
        return None
    last = earlier[-1]
    number = last.get(requests.NUMBER)
    return Redraw(
        version=number if isinstance(number, int) else len(earlier),
        views=frozenset(part.view for part in sketches.parts(last) if part.view is not None),
        anew=frozenset(_numbers(requests.drawn_anew(data))),
        new_style=data.get(requests.NEW_STYLE) is True,
        names=sketch_versions.first_names(earlier),
    )


def when_saved(
    held: Holdings,
    product: str,
    data: Mapping[str, Any],
    sketch: Mapping[str, Any],
    index: int,
    at: datetime,
) -> Asked:
    """What the request `data` of `product` asked when the version of `sketch` at `index` was saved
    from it, at the moment `at`: each element with the name it had then, retired only where it was
    then, and brought where the start the page was drawn from brought it; and the sketch's notes
    set aside only where they were by then. So a rename, a retirement, a move, a note set aside or a
    later version changes nothing a saved page is held to (DEC-002 point 11)."""
    then = {
        _number(element_id): (
            elements.name_at(record.data, at),
            elements.retired_before(record.data, at),
        )
        for element_id, record in elements.of_product(held, product).items()
    }
    gone = frozenset(sketch_versions.aside(sketch, before=at))
    now = _asked(held, product, data, sketches.versions(sketch)[:index], gone)
    return replace(
        now,
        brought=requests.numbers_brought(requests.start_before(data, at)),
        held={
            number: replace(
                element,
                name=then[number][0],
                retired=then[number][1],
                former=element.former | {element.name},
            )
            for number, element in now.held.items()
        },
    )


def _tree(held: Holdings, product: str) -> dict[int, Element]:
    """The elements of `product`, by their numbers."""
    records = elements.of_product(held, product)
    branches = {element_id: {_number(element_id)} for element_id in records}
    for element_id in records:
        for container in elements.containers(held, element_id):
            branches[container].add(_number(element_id))
    return {
        _number(element_id): Element(
            _number(element_id),
            elements.name_of(record.data),
            elements.is_retired(record.data),
            frozenset(branches[element_id]),
            frozenset(elements.former_names(record.data)),
        )
        for element_id, record in records.items()
    }


def _given(entry: Mapping[str, Any]) -> int:
    """The number the annotation or the note `entry` keeps, none being 0, which no page gives."""
    number = entry.get(requests.NUMBER)
    return number if isinstance(number, int) else 0


def _numbers(element_ids: list[str]) -> tuple[int, ...]:
    return tuple(_number(each) for each in element_ids)


def _number(record_id: str) -> int:
    """The number of the record whose id is `record_id`, which the location's files hold to its
    form."""
    numbered = ids.read_numbered(record_id)
    assert numbered is not None, record_id
    return numbered.number
