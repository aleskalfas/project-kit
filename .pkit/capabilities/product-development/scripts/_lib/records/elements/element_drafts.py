"""Several new elements of a product as one call gives them, before any is written
(product-development DEC-007 point 3): each by its name, once, with its mark and what it is for,
which one that is a kind of another may take over instead (DEC-021 point 3), how it works where that
is given, and what contains it, an element the product holds or another of the same call. Each
refusal names the element it is about. `element_writes` writes them."""

from __future__ import annotations

from collections.abc import Container, Iterable, Mapping, Sequence

from _lib.common import ids
from _lib.common.writes import Refused
from _lib.records.elements import elements

#: The words of each element so given, by its name.
Drafts = dict[str, dict[str, str]]


def drafted(given: Iterable[tuple[str, str, str]], kinds: Container[str] = ()) -> Drafts:
    """The elements `given`, each its name, its mark and its purpose. Raises Refused for one with
    another mark, one with no purpose that is none of `kinds`, those that are a kind of another and
    take it over, and for a name given twice."""
    found: Drafts = {}
    for name, mark, words in given:
        if mark not in elements.MARKS:
            marks = " or ".join(f"`{each}`" for each in elements.MARKS)
            raise Refused(f"the element `{name}` is marked `{mark}`: a mark is {marks}")
        purpose = words.strip()
        if not purpose and name not in kinds:
            raise Refused(f"the element `{name}` is given with no purpose: write what it is for")
        if name in found:
            raise Refused(f"the name `{name}` is given twice, and names one element")
        found[name] = {elements.MARK: mark, **({elements.PURPOSE: purpose} if purpose else {})}
    return found


def of_each(flag: str, given: Iterable[Sequence[str]], drafts: Drafts) -> dict[str, str]:
    """What `flag` gives of each element, by its name, of those `drafts` holds. Raises Refused for
    a name that is none of them or is given twice, and for one with no words."""
    found: dict[str, str] = {}
    for name, value in given:
        if name not in drafts:
            raise Refused(f"`{flag}` names `{name}`, which is no element of this call")
        if name in found:
            raise Refused(f"`{flag}` is given twice for the element `{name}`: say it in one")
        if not value.strip():
            raise Refused(f"`{flag}` is given with no words for the element `{name}`")
        found[name] = value.strip()
    return found


def within_call(containers: Mapping[str, str], drafts: Drafts) -> dict[str, str]:
    """Of the `containers` given, each by the name of what it contains, those that are elements of
    the same call. Raises Refused for a name that is none of them, and where one would contain
    itself."""
    inside = {name: holder for name, holder in containers.items() if holder in drafts}
    for name, holder in containers.items():
        if holder not in drafts and ids.is_name(holder):
            raise Refused(
                f"`{name}` is to stand in `{holder}`, which is no element of this call: name one "
                f"the product holds by its id"
            )
    for name in inside:
        above = {name}
        at = inside.get(name)
        while at is not None:
            if at in above:
                raise Refused(f"the element `{name}` would contain itself, through `{at}`")
            above.add(at)
            at = inside.get(at)
    return inside
