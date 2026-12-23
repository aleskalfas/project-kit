"""A product's element tree, worked out each time it is read, never stored (product-development
DEC-007 point 3): an element's name, which its id carries, and its former names, from its history;
its mark, product or scene, and what a scene element stands for; whether it is retired; the element
that contains it and those it contains, and so the tree; the shaping points and product choices
that name it; each reference it keeps; and what a fingerprint of it covers. An element is told by
its number, so a reference that gives an earlier name still leads to it."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Any

from _lib import ids, kinds, shaping
from _lib.model import Holdings, Record
from _lib.reading import as_list, as_mapping, as_text
from _lib.references import Reference

#: The keys an element keeps its parts under. Its history names a change by the key it changed,
#: its name, which its id holds, under `name`.
NAME = "name"
MARK = "mark"
STANDS_FOR = "stands-for"
PEOPLE = "people"
CONTAINER = "container"
PURPOSE = "purpose"
HOW_IT_WORKS = "how-it-works"
HISTORY = "history"
CHANGED = "changed"
BEFORE = "before"

#: Where a shaping point keeps the elements it no longer names, each with why.
DROPPED = "elements-dropped"
ELEMENT = "element"

#: An element's marks.
PRODUCT = "product"
SCENE = "scene"
MARKS = (PRODUCT, SCENE)

#: An element's states: in the tree as it stands, or retired, which it stays.
ACTIVE = "active"
RETIRED = "retired"


@dataclass(frozen=True)
class Placed:
    """An element in its product's tree: how deep it lies, its id and its record."""

    depth: int
    element: str
    record: Record


def of_product(held: Holdings, product: str) -> dict[str, Record]:
    """The elements of `product`, by their ids, in id order."""
    return held.of_product(product, ids.ELEMENT_NAMESPACE)


def alike(name: str) -> str:
    """The element's name `name` as two names are compared: hyphens read as spaces, case ignored."""
    return name.replace("-", " ").casefold()


def name_of(data: Mapping[str, Any]) -> str:
    """The name of the element `data`."""
    return ids.element_name(data.get("id")) or ""


def before(data: Mapping[str, Any], key: str) -> list[Any]:
    """What the element `data` held under `key` before each change to it that its history keeps, the
    earliest first, None where it held nothing."""
    return [
        as_mapping(entry.get(BEFORE)).get(key)
        for entry in history(data)
        if key in as_list(entry.get(CHANGED))
    ]


def history(data: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """Each entry of the history of the element `data`, in the order the changes were made."""
    return [as_mapping(entry) for entry in as_list(data.get(HISTORY))]


def former_names(data: Mapping[str, Any]) -> list[str]:
    """The names the element `data` had before and has no longer, each once, the earliest first."""
    current = name_of(data)
    had = [name for each in before(data, NAME) if (name := as_text(each)) and name != current]
    return list(dict.fromkeys(had))


def is_retired(data: Mapping[str, Any]) -> bool:
    """Whether the element `data` is retired."""
    state = shaping.latest(data)
    return state is not None and state.name == RETIRED


def container_of(held: Holdings, data: Mapping[str, Any]) -> str | None:
    """The id of the element that contains the element `data`, or None for a root of the tree, one
    whose container the location does not hold among them."""
    named = next(iter(kinds.CONTAINER.ids(data)), None)
    record = held.element(named) if named is not None else None
    return str(record.data["id"]) if record is not None else None


def containers(held: Holdings, element_id: str) -> list[str]:
    """The ids of the elements that contain `element_id`, at any depth, the nearest first, ending
    where one comes round again."""
    found: list[str] = []
    record = held.element(element_id)
    while record is not None:
        container = container_of(held, record.data)
        if container is None or container in found:
            break
        found.append(container)
        record = held.element(container)
    return found


def contained(held: Holdings, element_id: str) -> list[str]:
    """The ids of the elements `element_id` contains itself, not through another, in id order."""
    named = ids.named(element_id)
    if named is None or named.product is None:
        return []
    return [
        each
        for each, record in of_product(held, named.product).items()
        if container_of(held, record.data) == element_id
    ]


def tree(held: Holdings, product: str) -> list[Placed]:
    """The element tree of `product`, each element before those it contains, those beside each other
    in id order; elements a broken file has contain each other come last, from the first by id."""
    found = of_product(held, product)
    within: dict[str | None, list[str]] = {}
    for element_id, record in found.items():
        within.setdefault(container_of(held, record.data), []).append(element_id)
    placed: dict[str, Placed] = {}

    def place(element_id: str, depth: int) -> None:
        if element_id in placed:
            return
        placed[element_id] = Placed(depth, element_id, found[element_id])
        for each in within.get(element_id, ()):
            place(each, depth + 1)

    for element_id in (*within.get(None, ()), *found):
        place(element_id, 0)
    return list(placed.values())


def naming(held: Holdings, element_id: str) -> dict[str, Record]:
    """Each shaping point and product choice that names the element `element_id`, by its id, the
    shaping points first."""
    named = ids.named(element_id)
    if named is None or named.product is None:
        return {}
    return {
        record_id: record
        for kind in (ids.SHAPING_POINT_NAMESPACE, ids.CHOICE_NAMESPACE)
        for record_id, record in held.of_product(named.product, kind).items()
        if concerns(record.data, element_id)
    }


def concerns(data: Mapping[str, Any], element_id: str) -> bool:
    """Whether the shaping point or the product choice `data` names the element `element_id`."""
    wanted = ids.read_numbered(element_id)
    return any(ids.read_numbered(each) == wanted for each in kinds.CONCERNS.ids(data))


def references(data: Mapping[str, Any]) -> list[Reference]:
    """Each reference the element `data` keeps: its container, the factor it stands for, and those
    its history holds from before."""
    found = [
        *kinds.CONTAINER.references(data),
        *_under(f"/{STANDS_FOR}", kinds.STANDS_FOR.references(as_mapping(data.get(STANDS_FOR)))),
    ]
    for index, entry in enumerate(history(data)):
        was = as_mapping(entry.get(BEFORE))
        at = f"/{HISTORY}/{index}/{BEFORE}"
        found += _under(at, kinds.CONTAINER.references(was))
        stood = kinds.STANDS_FOR.references(as_mapping(was.get(STANDS_FOR)))
        found += _under(f"{at}/{STANDS_FOR}", stood)
    return found


def _under(pointer: str, found: Iterable[Reference]) -> list[Reference]:
    return [replace(each, pointer=f"{pointer}{each.pointer}") for each in found]


def covered(data: Mapping[str, Any]) -> dict[str, Any]:
    """What a fingerprint of the element `data` covers: its purpose, how it works, its container, by
    its number, and whether it is retired, never its name, its mark or what it stands for (DEC-007
    point 6)."""
    container = ids.read_numbered(next(iter(kinds.CONTAINER.ids(data)), None))
    return {
        PURPOSE: data.get(PURPOSE),
        HOW_IT_WORKS: data.get(HOW_IT_WORKS),
        CONTAINER: container.number if container is not None else None,
        RETIRED: is_retired(data),
    }


def stood_said(stood: Mapping[str, Any]) -> str:
    """What a scene element stands for, `stood`, in words: the id of a factor or a principle, or a
    group of the product's people in the person's words; nothing where it names none."""
    people = as_text(stood.get(PEOPLE))
    return f'the people "{people}"' if people else kinds.STANDS_FOR.said(stood)
