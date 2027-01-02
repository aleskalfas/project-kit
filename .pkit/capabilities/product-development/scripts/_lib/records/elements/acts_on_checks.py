"""What the check finds broken in what elements act on, as errors, where a hand edit wrote what no
command does (product-development DEC-020 point 3; DEC-002 point 11): an element that acts on
itself, or on another twice. That each other is an element of the same product is held where every
reference is (`checks`). The finding's label is listed in the README's "The check"."""

from __future__ import annotations

from _lib.common import ids
from _lib.common.findings import ERROR, Finding
from _lib.common.model import Holdings, Record
from _lib.records.elements import acts_on, elements


def findings(held: Holdings) -> list[Finding]:
    """Every finding of what the location's elements act on."""
    return [
        each
        for product in held.products
        for element_id, record in elements.of_product(held, product).items()
        for each in _of(element_id, record)
    ]


def _of(element_id: str, record: Record) -> list[Finding]:
    """An element among those the element `record` acts on, and one named there before."""
    own = ids.read_numbered(element_id)
    seen: set[ids.Numbered | None] = set()
    found: list[Finding] = []
    for each in acts_on.references({acts_on.ACTS_ON: record.data.get(acts_on.ACTS_ON)}):
        other = ids.read_numbered(each.id)
        if other == own or other in seen:
            what = "itself" if other == own else f"`{each.id}` a second time"
            message = f"the element `{element_id}` is said to act on {what}: take that out"
            found.append(Finding(ERROR, f"{record.rel}#{each.pointer}", message, "acts-on"))
        seen.add(other)
    return found
