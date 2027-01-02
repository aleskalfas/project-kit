"""The lines `show` and `status` give what acts on what among a product's elements
(product-development DEC-020 point 3; DEC-007 point 4): of one element, what it acts on, its own or
taken over (DEC-021 point 3), and what acts on it, and of a product, each pair of which neither is
retired."""

from __future__ import annotations

from collections.abc import Iterable

from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.records.elements import acts_on, elements, kind_of_lines, taken_over
from _lib.records.elements.acts_on import Act
from _lib.records.elements.taken_over import Said


def of_element(held: Holdings, element_id: str, record: Record) -> list[str]:
    """What the element `record`, whose present id is `element_id`, acts on, and what acts on it."""
    said = taken_over.words(held, record.data).get(acts_on.ACTS_ON, Said(None))
    acts = acts_on.of(held, {acts_on.ACTS_ON: said.value})
    return [
        *_listed(f"acts on{kind_of_lines.told_from(said.taken_from)}", acts),
        *_listed("acted on by", [*acts_on.on(held, element_id), *_through(held, element_id)]),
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


def _through(held: Holdings, element_id: str) -> Iterable[Act]:
    """Each element that acts on `element_id` as its general one does, in id order."""
    named = ids.named(element_id)
    for each, record in elements.of_product(held, named.product or "" if named else "").items():
        said = taken_over.words(held, record.data).get(acts_on.ACTS_ON)
        if said is None or said.taken_from is None:
            continue
        for act in acts_on.of(held, {acts_on.ACTS_ON: said.value}):
            if act.element == element_id:
                yield Act(each, record, f"{act.how}{kind_of_lines.told_from(said.taken_from)}")


def _listed(head: str, acts: Iterable[Act]) -> list[str]:
    lines = [f"    {each.element}{_standing(each)}: {each.how}" for each in acts]
    return [f"  {head}:", *lines] if lines else [f"  {head}: nothing"]


def _standing(act: Act) -> str:
    if act.record is None:
        return " (not held)"
    return ", retired" if elements.is_retired(act.record.data) else ""
