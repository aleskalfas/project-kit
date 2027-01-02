"""The elements of a product as plain values, by their numbers, as what holds a drawing to them
reads them (product-development DEC-007 point 3; DEC-008 points 5 and 7): each with its present and
its former names, whether it is retired, all it contains, what it may show in a view of its own, and
what a more general element has that it does not take over (DEC-021 point 3)."""

from __future__ import annotations

from dataclasses import dataclass

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.records.elements import elements, given_up, taken_over


@dataclass(frozen=True)
class Element:
    """An element of the product: its number and present name, whether it is retired, the numbers of
    itself and of all it contains, at any depth, the names it had before, the numbers of all a view
    of it `may_show`, what it takes over beside its branch, and the numbers of what it is `without`:
    parts of a more general element that it, or a kind it holds, gave up, and it does not have
    now."""

    number: int
    name: str
    retired: bool
    branch: frozenset[int]
    former: frozenset[str] = frozenset()
    may_show: frozenset[int] = frozenset()
    without: frozenset[int] = frozenset()

    def __str__(self) -> str:
        """The element as a sketch's page names it."""
        return ids.drawn_id(self.number, self.name)


def of_product(held: Holdings, product: str) -> dict[int, Element]:
    """The elements of `product`, by their numbers."""
    records = elements.of_product(held, product)
    branches = {element_id: {number(element_id)} for element_id in records}
    for element_id in records:
        for container in elements.containers(held, element_id):
            branches[container].add(number(element_id))
    without = given_up.of_product(held, product).now
    tree = taken_over.Tree.of(held, product) if without else None
    return {
        number(element_id): Element(
            number(element_id),
            elements.name_of(record.data),
            elements.is_retired(record.data),
            frozenset(branches[element_id]),
            frozenset(elements.former_names(record.data)),
            frozenset(branches[element_id])
            | (frozenset(map(number, tree.reach(element_id))) if tree is not None else frozenset()),
            frozenset(without.get(number(element_id), ())),
        )
        for element_id, record in records.items()
    }


def number(record_id: str) -> int:
    """The number of the record whose id is `record_id`, which the location's files hold to its
    form."""
    numbered = ids.read_numbered(record_id)
    assert numbered is not None, record_id
    return numbered.number
