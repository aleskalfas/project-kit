"""The lines `show` and `status` give what acts on what among a product's elements
(product-development DEC-020 point 3; DEC-007 point 4): of one element, what it acts on and what
acts on it, and of a product, each pair of which neither is retired."""

from __future__ import annotations

from collections.abc import Iterable

from _lib.common.model import Holdings, Record
from _lib.records.elements import acts_on, elements
from _lib.records.elements.acts_on import Act


def of_element(held: Holdings, element_id: str, record: Record) -> list[str]:
    """What the element `record`, whose present id is `element_id`, acts on, and what acts on it."""
    return [
        *_listed("acts on", acts_on.of(held, record.data)),
        *_listed("acted on by", acts_on.on(held, element_id)),
    ]


def of_product(held: Holdings, product: str, indent: str) -> list[str]:
    """What acts on what in `product`, in id order; nothing where nothing does."""
    found = [
        f"{indent}  {element_id} {act.how} {act.element}"
        for element_id, record in elements.of_product(held, product).items()
        if not elements.is_retired(record.data)
        for act in acts_on.of(held, record.data)
        if act.record is not None and not elements.is_retired(act.record.data)
    ]
    return [f"{indent}what acts on what:", *found] if found else []


def _listed(head: str, acts: Iterable[Act]) -> list[str]:
    lines = [f"    {each.element}{_standing(each)}: {each.how}" for each in acts]
    return [f"  {head}:", *lines] if lines else [f"  {head}: nothing"]


def _standing(act: Act) -> str:
    if act.record is None:
        return " (not held)"
    return ", retired" if elements.is_retired(act.record.data) else ""
