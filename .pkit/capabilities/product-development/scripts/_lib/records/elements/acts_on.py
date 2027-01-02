"""What an element of the product acts on (product-development DEC-020 point 3; DEC-007 point 3):
the other elements it names in its own file, each in a word or two, such as `brightens`, as the
person gave them; and the other end, which elements act on it, worked out from theirs and stored
nowhere. An element is told by its number, so a rename of either changes nothing here, nor in what
the fingerprint of an element's words covers of it (DEC-007 point 6)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.common.plain_text import one_line
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.records.references import Reference, Refs, under

#: The keys an element keeps what it acts on under: the list, and of each the other element and
#: what it does to it.
ACTS_ON = "acts-on"
HOW = "how"

#: The most characters a word or two take, which the schema holds too.
LONGEST = 40

OTHER = Refs(
    ids.ELEMENT_NAMESPACE,
    {ids.ELEMENT_NAMESPACE: ids.ELEMENT_NAMESPACE},
    "An element of this product it acts on, by its id.",
    single=True,
)


@dataclass(frozen=True)
class Act:
    """One end of an element acting on another, as the one at the other end sees it: the element
    there, by its present id, or by the id the file gives where the location holds none, with its
    record, and `how`, in a word or two."""

    element: str
    record: Record | None
    how: str


def of(held: Holdings, data: Mapping[str, Any]) -> tuple[Act, ...]:
    """What the element `data` acts on, in the order its file gives."""
    return tuple(_act(held, named, how) for named, how in _named(data.get(ACTS_ON)))


def on(held: Holdings, element_id: str) -> tuple[Act, ...]:
    """What acts on the element `element_id`, in id order."""
    wanted = ids.read_numbered(element_id)
    own = ids.named(element_id)
    if wanted is None or own is None or own.product is None:
        return ()
    return tuple(
        Act(each, record, how)
        for each, record in held.of_product(own.product, ids.ELEMENT_NAMESPACE).items()
        for named, how in _named(record.data.get(ACTS_ON))
        if ids.read_numbered(named) == wanted
    )


def covered(data: Mapping[str, Any]) -> list[list[Any]]:
    """What the fingerprint of the words of the element `data` covers of what it acts on: each
    other element by its number, with how, in the numbers' order, since the order they were given
    in says nothing. Empty where it acts on nothing, which no fingerprint covers."""
    numbered = ((ids.read_numbered(named), how) for named, how in _named(data.get(ACTS_ON)))
    return [list(each) for each in sorted((of.number if of else 0, how) for of, how in numbered)]


def references(data: Mapping[str, Any]) -> list[Reference]:
    """Each reference to another element that `data`, an element or what its history says stood
    before, keeps under what it acts on."""
    return [
        each
        for index, entry in enumerate(as_list(data.get(ACTS_ON)))
        for each in under(f"/{ACTS_ON}/{index}", OTHER.references(as_mapping(entry)))
    ]


def said(value: object) -> str:
    """What an element acted on, as `value` under its key keeps it, in words."""
    return "; ".join(f"{how} `{named}`" for named, how in _named(value))


def _named(value: object) -> list[tuple[str, str]]:
    """Each element `value` names, by the id it gives, with how; one that names none left out."""
    return [
        (named, one_line(as_text(entry.get(HOW)) or ""))
        for entry in map(as_mapping, as_list(value))
        for named in OTHER.ids(entry)
    ]


def _act(held: Holdings, named: str, how: str) -> Act:
    record = held.element(named)
    return Act(str(record.data["id"]) if record is not None else named, record, how)
