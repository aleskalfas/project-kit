"""What an element that is a kind of another takes over from it, worked out each time and stored
nowhere (product-development DEC-021 point 3; DEC-002 point 10), as plain data that whoever shows it
only draws: each of its words, with whose they are; its parts, its own and those taken over, each
with the element it stays contained in; the elements it is a kind of, the nearest first; and its
own kinds.

**Its own words stand instead** of the general one's, for each of what it is for, how it works and
what it acts on. **A general part is not taken over** where a part of its own, not retired, stands
in place of it, or where it is left out, and then nothing inside that part is, by that way. A part
of its own stands for the nearest element containing it that could take the other over. What is
taken over is read where it is contained, and never contained twice. Where a broken file has
elements go round in a circle, each walk ends where one comes round again."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.records.elements import acts_on, elements, kind_of
from _lib.records.kinds import CONTAINER
from _lib.records.references import Refs

#: The words an element may take over, by their keys.
WORDS = (elements.PURPOSE, elements.HOW_IT_WORKS, acts_on.ACTS_ON)


@dataclass(frozen=True)
class Said:
    """What is said of an element under one key: the `value`, and the element it is taken over from,
    None where it is its own."""

    value: Any
    taken_from: str | None = None


@dataclass(frozen=True)
class Part:
    """A part of an element, by its id, with its record: the general element it is taken over from,
    in which it stays contained, None for one contained by the element itself; the general part it
    stands in place of, where it does; and its own parts."""

    element: str
    record: Record
    taken_from: str | None = None
    in_place_of: str | None = None
    parts: tuple[Part, ...] = ()


@dataclass(frozen=True)
class Whole:
    """An element with all it takes over: each of its words that it or a more general one says, by
    its key; the elements it is a kind of, the nearest first; its parts, its own first; the parts of
    the general ones it leaves out; and its kinds, in id order."""

    element: str
    words: Mapping[str, Said]
    kind_of: tuple[str, ...]
    parts: tuple[Part, ...]
    leaves_out: tuple[str, ...]
    kinds: tuple[str, ...]


def of(held: Holdings, element_id: str, record: Record) -> Whole:
    """The element `record`, whose present id is `element_id`, with all it takes over."""
    named = ids.named(element_id)
    product = named.product if named is not None and named.product else ""
    return _whole(held, Tree.of(held, product), element_id, record)


def of_product(held: Holdings, product: str) -> dict[str, Whole]:
    """Each element of `product` with all it takes over, by its id, in id order."""
    tree = Tree.of(held, product)
    return {each: _whole(held, tree, each, record) for each, record in tree.records.items()}


def _whole(held: Holdings, tree: Tree, element_id: str, record: Record) -> Whole:
    return Whole(
        element=element_id,
        words=words(held, record.data),
        kind_of=tuple(str(each.data["id"]) for each in generals(held, record.data)),
        parts=tree.parts(element_id),
        leaves_out=_present(held, kind_of.LEFT.ids(record.data)),
        kinds=tuple(each for each, general in tree.general.items() if general == element_id),
    )


def generals(held: Holdings, data: Mapping[str, Any]) -> list[Record]:
    """The elements the element `data` is a kind of, the nearest first, ending where one comes round
    again."""
    found: dict[str, Record] = {}
    at: Mapping[str, Any] = data
    while (record := _general(held, at)) is not None:
        general = str(record.data["id"])
        if general in found or general == data.get("id"):
            break
        found[general] = record
        at = record.data
    return list(found.values())


def kinds_of(held: Holdings, element_id: str) -> list[str]:
    """The ids of the elements that are a kind of `element_id` itself, not through another, in id
    order, retired ones among them."""
    named = ids.named(element_id)
    if named is None or named.product is None:
        return []
    return [
        each
        for each, record in elements.of_product(held, named.product).items()
        if (general := _general(held, record.data)) is not None
        and str(general.data["id"]) == element_id
    ]


def branches(held: Holdings, product: str, element_ids: Iterable[str]) -> dict[str, Record]:
    """The branches of the elements `element_ids` of `product`, as `elements.branches` gives them,
    with all the parts they take over, at any depth: each once, in the tree's order."""
    asked = list(element_ids)
    found = elements.branches(held, product, asked)
    taken = set(parts_taken(held, product, asked))
    if not taken - found.keys():
        return found
    return {
        each.element: each.record
        for each in elements.tree(held, product)
        if each.element in found or each.element in taken
    }


def parts_taken(held: Holdings, product: str, element_ids: Iterable[str]) -> dict[str, str]:
    """Each part that the elements `element_ids` of `product`, or a part of theirs, take over, at
    any depth, by its id, with the general element it is taken over from; what lies inside such a
    part with that same element."""
    wanted = {ids.read_numbered(each) for each in element_ids}
    records = elements.of_product(held, product)
    asked = [each for each in records if ids.read_numbered(each) in wanted]
    if not any(_general(held, record.data) for record in records.values()):
        return {}
    tree = Tree.of(held, product)
    found: dict[str, str] = {}
    left = [(part, part.taken_from) for each in asked for part in tree.parts(each)]
    while left:
        part, whose = left.pop()
        if whose is not None and part.element not in found:
            found[part.element] = whose
        left += [(each, each.taken_from or whose) for each in part.parts]
    return found


def words(held: Holdings, data: Mapping[str, Any]) -> dict[str, Said]:
    """Each of the words of the element `data`, by its key, its own or those of the nearest general
    element that says any; a key nobody says anything under left out."""
    found: dict[str, Said] = {key: Said(data[key]) for key in WORDS if data.get(key)}
    for general in generals(held, data):
        for key in WORDS:
            if key not in found and general.data.get(key):
                found[key] = Said(general.data[key], str(general.data["id"]))
    return found


def as_read(held: Holdings, data: Mapping[str, Any]) -> dict[str, Any]:
    """The element `data` with the words it takes over in their place, as though its own file held
    them: what reads an element's words, and nothing of whose they are, reads this."""
    return {**data, **{key: said.value for key, said in words(held, data).items()}}


def says_its_own(data: Mapping[str, Any]) -> bool:
    """Whether the element `data` has any words of its own."""
    return any(data.get(key) for key in WORDS)


def given_up(held: Holdings, product: str) -> Mapping[int, frozenset[int]]:
    """Of each element of `product` that is or was a kind of another, by its number, the numbers of
    what one of those contains or takes over, or did, and it does not take over now. So where such a
    part is drawn as the kind's, it is shown as what it is no longer. Empty for a product that never
    had a kind."""
    records = elements.of_product(held, product)
    was_a_kind = {
        element_id: found
        for element_id, record in records.items()
        if (found := _present(held, _ever(record.data, kind_of.GENERAL)))
    }
    if not was_a_kind:
        return {}
    tree, inside = Tree.of(held, product), _ever_inside(held, records, was_a_kind)
    return {
        _number(element_id): frozenset(
            map(_number, _down(inside, found) - tree.reach(element_id) - {element_id})
        )
        for element_id, found in was_a_kind.items()
    }


@dataclass(frozen=True)
class Tree:
    """The elements of one product, by their ids, as what is a part of what is worked out from them:
    the record of each, what each contains itself, and the element each is a kind of."""

    records: Mapping[str, Record]
    contained: Mapping[str, tuple[str, ...]]
    general: Mapping[str, str]
    replaces: Mapping[str, str]
    left: Mapping[str, tuple[str, ...]]
    _walked: dict[tuple[str, frozenset[str]], tuple[Part, ...]] = field(default_factory=dict)

    @classmethod
    def of(cls, held: Holdings, product: str) -> Tree:
        """The elements of `product`, as its files say them."""
        records = elements.of_product(held, product)
        contained: dict[str, list[str]] = defaultdict(list)
        general: dict[str, str] = {}
        replaces: dict[str, str] = {}
        left: dict[str, tuple[str, ...]] = {}
        for element_id, record in records.items():
            container = elements.container_of(held, record.data)
            if container is not None:
                contained[container].append(element_id)
            if (found := _general(held, record.data)) is not None:
                general[element_id] = str(found.data["id"])
            for each in _present(held, kind_of.REPLACED.ids(record.data)):
                replaces[element_id] = each
            left[element_id] = _present(held, kind_of.LEFT.ids(record.data))
        inside = {each: tuple(found) for each, found in contained.items()}
        return cls(records, inside, general, replaces, left)

    def parts(self, element_id: str) -> tuple[Part, ...]:
        """The parts of `element_id`, its own first, then those it takes over, each in id order."""
        return self._walk(element_id, frozenset(), frozenset())

    def reach(self, element_id: str) -> set[str]:
        """The ids of all the parts of `element_id`, at any depth."""
        return _every(self.parts(element_id))

    def could_take_over(self, element_id: str) -> set[str]:
        """The ids of the parts `element_id` would take over did it leave none out and stand
        nothing in place of any; none where it is a kind of nothing."""
        general = self.general.get(element_id)
        return _every(self._walk(general, frozenset(), frozenset())) if general else set()

    def replaces_in(self, element_id: str) -> str | None:
        """The element in which `element_id` stands in place of a general part: the nearest one
        containing it that could take that part over, or None where none could."""
        replaced = self.replaces.get(element_id)
        return next(
            (
                each
                for each in self._containers(element_id)
                if each in self.general and replaced in self._below(self.general[each])
            ),
            None,
        )

    def goes_back_to_itself(self, element_id: str) -> bool:
        """Whether `element_id` is a kind of an element that leads back to it, through what each
        contains and what each is a kind of."""
        general = self.general.get(element_id)
        return general is not None and (general == element_id or element_id in self._below(general))

    def _walk(
        self, element_id: str, without: frozenset[str], through: frozenset[str]
    ) -> tuple[Part, ...]:
        """The parts of `element_id`, none of `without` among them at any depth, reached `through`
        those above it."""
        key = (element_id, without)
        if key in self._walked:
            return self._walked[key]
        if element_id in through:
            return ()
        on = through | {element_id}
        found = [
            Part(
                each,
                self.records[each],
                in_place_of=self.replaces.get(each),
                parts=self._walk(each, without, on),
            )
            for each in self.contained.get(element_id, ())
            if each not in without
        ]
        general = self.general.get(element_id)
        if general is not None:
            taken = self._walk(general, without | self._not_taken(element_id), on)
            found += [replace(each, taken_from=each.taken_from or general) for each in taken]
        self._walked[key] = tuple(found)
        return self._walked[key]

    def _not_taken(self, element_id: str) -> set[str]:
        """The general parts `element_id` leaves out, or has a part of its own in place of."""
        return {
            *self.left.get(element_id, ()),
            *(
                replaced
                for each, replaced in self.replaces.items()
                if not elements.is_retired(self.records[each].data)
                and self.replaces_in(each) == element_id
            ),
        }

    def _containers(self, element_id: str) -> list[str]:
        """The elements that contain `element_id`, the nearest first."""
        holder = {each: above for above, found in self.contained.items() for each in found}
        found: list[str] = []
        at = holder.get(element_id)
        while at is not None and at not in found:
            found.append(at)
            at = holder.get(at)
        return found

    def _below(self, element_id: str) -> set[str]:
        """All that `element_id` contains or its general elements do, at any depth, whatever is left
        out: itself only where it comes round again."""
        inside = {
            each: (*self.contained.get(each, ()), *filter(None, [self.general.get(each)]))
            for each in self.records
        }
        return _down(inside, [element_id])


def _general(held: Holdings, data: Mapping[str, Any]) -> Record | None:
    named = next(iter(kind_of.GENERAL.ids(data)), None)
    return held.element(named) if named is not None else None


def _present(held: Holdings, named: Iterable[str]) -> tuple[str, ...]:
    """The elements `named`, each once by its present id, those the location does not hold left
    out."""
    found = (held.element(each) for each in named)
    return tuple(dict.fromkeys(str(each.data["id"]) for each in found if each is not None))


def _every(parts: Iterable[Part]) -> set[str]:
    """The ids of `parts` and of all theirs. Each run of parts, which several may share, is gone
    through once."""
    found: set[str] = set()
    seen: set[int] = set()
    left = [tuple(parts)]
    while left:
        run = left.pop()
        if id(run) in seen:
            continue
        seen.add(id(run))
        found |= {each.element for each in run}
        left += [each.parts for each in run]
    return found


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
        for container in _present(held, _ever(record.data, CONTAINER)):
            inside[container].append(element_id)
    for element_id, found in was_a_kind.items():
        inside[element_id] += found
    return inside


def _down(inside: Mapping[str, Iterable[str]], start: Iterable[str]) -> set[str]:
    """All that lies under `start` by `inside`, each of `start` only where it comes round again."""
    found: set[str] = set()
    left = [each for top in start for each in inside.get(top, ())]
    while left:
        each = left.pop()
        if each not in found:
            found.add(each)
            left += inside.get(each, ())
    return found


def _number(element_id: str) -> int:
    numbered = ids.read_numbered(element_id)
    assert numbered is not None, element_id
    return numbered.number
