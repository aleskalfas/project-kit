"""What the elements of a product that are a kind of another take over no longer, worked out each
time (product-development DEC-021 point 3, "When the general changes"; DEC-008 point 7): of each
kind, and of each element that holds one, such as a desk that holds a small panel, the parts it has
no longer because that kind gave them up. So where such a part is drawn in it, it is shown as what
it is no longer. An element is told by its number."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.records.elements import elements, kind_of
from _lib.records.elements.taken_over import Tree, down, present
from _lib.records.kinds import CONTAINER
from _lib.records.references import Refs

#: Of an element, by its number, each part with the kinds that it is told of.
ByPart = Mapping[int, Mapping[int, frozenset[int]]]


@dataclass(frozen=True)
class GivenUp:
    """Of each element that is or was a kind of another, or holds or held one, at any depth: the
    parts it does not have `now`, each with the kinds that gave it up; and the parts that came to it
    through a kind, `ever`, each with those kinds."""

    now: ByPart = field(default_factory=dict)
    ever: ByPart = field(default_factory=dict)

    def by(self, around: Iterable[int], part: int) -> frozenset[int]:
        """The kinds that gave up `part`, drawn as a part of the elements `around`."""
        return _kinds(self.now, around, part)

    def ever_by(self, around: Iterable[int], part: int) -> frozenset[int]:
        """The kinds that take over `part`, or did, drawn as a part of the elements `around`."""
        return _kinds(self.ever, around, part)


def of_product(held: Holdings, product: str) -> GivenUp:
    """What the elements of `product` gave up; nothing for a product that never had a kind."""
    records = elements.of_product(held, product)
    was_a_kind = {
        element_id: found
        for element_id, record in records.items()
        if (found := present(held, _ever(record.data, kind_of.GENERAL)))
    }
    if not was_a_kind:
        return GivenUp()
    tree, inside = Tree.of(held, product), _ever_inside(held, records, was_a_kind)
    takes = {each: down(inside, found) - {each} for each, found in was_a_kind.items()}
    kinds_in = {
        each: found
        for each in records
        if (found := was_a_kind.keys() & {each, *down(inside, [each])})
    }
    has = {each: tree.reach(each) for each in kinds_in}
    now: dict[int, Mapping[int, frozenset[int]]] = {}
    ever: dict[int, Mapping[int, frozenset[int]]] = {}
    for element_id, held_ever in kinds_in.items():
        ever[_number(element_id)] = _by_part({each: takes[each] for each in held_ever})
        now[_number(element_id)] = _by_part(
            {
                each: takes[each] - has[each] - has[element_id] - {element_id}
                for each in held_ever & {element_id, *has[element_id]}
            }
        )
    return GivenUp(now, ever)


def _by_part(parts: Mapping[str, Iterable[str]]) -> dict[int, frozenset[int]]:
    """Each of the `parts` of several kinds, with the kinds it is of."""
    found: dict[int, set[int]] = defaultdict(set)
    for kind, its in parts.items():
        for part in its:
            found[_number(part)].add(_number(kind))
    return {part: frozenset(of) for part, of in found.items()}


def _kinds(of: ByPart, around: Iterable[int], part: int) -> frozenset[int]:
    return frozenset(kind for each in around for kind in of.get(each, {}).get(part, ()))


def _ever(data: Mapping[str, Any], refs: Refs) -> list[str]:
    """The ids the element `data` names by `refs`, kept under the key its flag names, now and before
    each change to it."""
    stood = [{refs.flag: each} for each in elements.before(data, refs.flag)]
    return [named for each in (data, *stood) for named in refs.ids(each)]


def _ever_inside(
    held: Holdings, records: Mapping[str, Record], was_a_kind: Mapping[str, Iterable[str]]
) -> dict[str, list[str]]:
    """What leads down from each of the elements `records`, now or before: what it contains, and the
    elements it is a kind of."""
    inside: dict[str, list[str]] = defaultdict(list)
    for element_id, record in records.items():
        for container in present(held, _ever(record.data, CONTAINER)):
            inside[container].append(element_id)
    for element_id, found in was_a_kind.items():
        inside[element_id] += found
    return inside


def _number(element_id: str) -> int:
    numbered = ids.read_numbered(element_id)
    assert numbered is not None, element_id
    return numbered.number
