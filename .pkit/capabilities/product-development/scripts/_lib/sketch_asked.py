"""What a sketch request asks a sketcher to draw, as plain values the check of a page reads: the
request's number and kind, the elements it names and those they bring, as the element tree now
stands or as it stood when a page was saved, and its annotations and behaviour notes by their
numbers (DEC-007 point 5). An element is told by its number throughout (point 3)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any

from _lib import elements, ids, kinds
from _lib import sketch_requests as requests
from _lib.model import Holdings
from _lib.reading import as_text


@dataclass(frozen=True)
class Element:
    """An element of the product: its number and present name, whether it is retired, and the
    numbers of itself and of all it contains, at any depth."""

    number: int
    name: str
    retired: bool
    branch: frozenset[int]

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
class Asked:
    """What a request asks: its number, whether for a storyboard, the numbers of the elements it
    names and of all those bring, the numbers of its annotations, its notes, and every element the
    product holds, by its number."""

    number: int
    storyboard: bool
    named: tuple[int, ...]
    brought: frozenset[int]
    annotations: tuple[int, ...]
    notes: tuple[Note, ...]
    held: Mapping[int, Element]


def read(held: Holdings, product: str, data: Mapping[str, Any]) -> Asked:
    """What the request `data` of `product` asks, as the files `held` stand."""
    tree = _tree(held, product)
    named = _numbers(kinds.DRAWS.ids(data))
    return Asked(
        number=_number(str(data["id"])),
        storyboard=data.get(requests.KIND) == requests.STORYBOARD,
        named=named,
        brought=frozenset().union(*(tree[each].branch for each in named if each in tree)),
        annotations=tuple(_given(each) for each in requests.annotations(data)),
        notes=tuple(
            Note(
                _given(note),
                as_text(note.get(requests.WORDS)) or "",
                _numbers(kinds.INVOLVES.ids(note)),
            )
            for note in requests.notes(data)
        ),
        held=tree,
    )


def when_saved(
    held: Holdings, product: str, data: Mapping[str, Any], start: Mapping[str, Any], at: datetime
) -> Asked:
    """What the request `data` of `product` asked when a page drawn from its latest start, `start`,
    was saved at the moment `at`: each element with the name it had then, retired only where it was
    then, and brought where the start brought it. So a rename, a retirement or a move since changes
    nothing a saved page is held to (DEC-002 point 11)."""
    then = {
        _number(element_id): (
            elements.name_at(record.data, at),
            elements.retired_before(record.data, at),
        )
        for element_id, record in elements.of_product(held, product).items()
    }
    now = read(held, product, data)
    return replace(
        now,
        brought=requests.numbers_brought(start),
        held={
            number: replace(element, name=then[number][0], retired=then[number][1])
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
