"""What an element's own file says of being *a kind of* another (product-development DEC-021 point
3): the general element it is a kind of; the part of a general one it stands in place of; the parts
of a general one it leaves out; and that it is not built by itself. What it takes over is worked out
from these and stored nowhere (`taken_over`). An element is told by its number throughout, so a
rename of any changes nothing here."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib.common import ids
from _lib.records.references import Reference, Refs

#: The keys an element keeps them under.
KIND_OF = "kind-of"
IN_PLACE_OF = "in-place-of"
LEAVES_OUT = "leaves-out"
NOT_BUILT = "not-built-by-itself"
KEYS = (KIND_OF, IN_PLACE_OF, LEAVES_OUT, NOT_BUILT)

GENERAL = Refs(
    KIND_OF,
    {KIND_OF: ids.ELEMENT_NAMESPACE},
    "The more general element of this product it is a kind of, by its id.",
    single=True,
)
REPLACED = Refs(
    IN_PLACE_OF,
    {IN_PLACE_OF: ids.ELEMENT_NAMESPACE},
    "The part of the general element it stands in place of, by its id.",
    single=True,
)
LEFT = Refs(
    LEAVES_OUT,
    {LEAVES_OUT: ids.ELEMENT_NAMESPACE},
    "The parts of the general element it leaves out, by their ids.",
    empty=True,
)
_EVERY = (GENERAL, REPLACED, LEFT)


def references(data: Mapping[str, Any]) -> list[Reference]:
    """Each reference to another element that `data`, an element or what its history says stood
    before, keeps under these keys."""
    return [each for refs in _EVERY for each in refs.references(data)]


def is_not_built(data: Mapping[str, Any]) -> bool:
    """Whether the element `data` is marked as not built by itself."""
    return data.get(NOT_BUILT) is True


def said(key: str, value: object) -> str:
    """What an element held under `key`, one of `KEYS`, as its `value`, in words."""
    if key == NOT_BUILT:
        return "not built by itself"
    return next(refs for refs in _EVERY if refs.flag == key).said({key: value})


def clauses(data: Mapping[str, Any]) -> list[str]:
    """What the element `data` says under these keys, each as a question puts it."""
    found: list[str] = []
    if general := GENERAL.ids(data):
        found.append(f"a kind of `{general[0]}`")
    if replaced := REPLACED.ids(data):
        found.append(f"in place of `{replaced[0]}`")
    if LEFT.ids(data):
        found.append(f"leaving out {LEFT.said(data)}")
    return [*found, *(["not built by itself"] if is_not_built(data) else [])]
