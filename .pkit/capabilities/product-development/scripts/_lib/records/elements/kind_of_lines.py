"""The lines `show` and `status` give which of a product's elements are a kind of which
(product-development DEC-021 point 3; DEC-007 point 4): of one element, what it is a kind of, what
it takes over, its parts with whose each is, what it leaves out, and its own kinds; and of a
product, each kind with what differs in it."""

from __future__ import annotations

from collections.abc import Iterable

from _lib.common.model import Holdings, Record
from _lib.common.phrasing import count
from _lib.records.elements import elements, kind_of, taken_over
from _lib.records.elements.taken_over import Part, Tree, Whole


def of_element(held: Holdings, element_id: str, record: Record) -> list[str]:
    """What the element `record`, whose present id is `element_id`, is a kind of and takes over,
    what stands in its place or it stands in place of, and its kinds."""
    whole = taken_over.of(held, element_id, record)
    general = ", itself a kind of ".join(whole.kind_of)
    lines = [f"  a kind of: {general or 'nothing'}"]
    if whole.kind_of:
        lines.append("  its parts, with those it takes over:" if whole.parts else "  no parts")
        lines += _parts(whole.parts, "    ", set())
        lines += [f"  leaves out: {each}" for each in whole.leaves_out]
    lines += [f"  in place of: {each}" for each in kind_of.REPLACED.ids(record.data)]
    if kind_of.is_not_built(record.data):
        lines.append("  not built by itself")
    lines.append("  its kinds:" if whole.kinds else "  its kinds: none")
    return [*lines, *(f"    {each}{_retired(held.element(each))}" for each in whole.kinds)]


def of_product(held: Holdings, product: str, indent: str) -> list[str]:
    """Which elements of `product` are a kind of which, in id order, each with what differs in it;
    nothing where none is, a retired one left out."""
    found = [
        taken_over.of(held, element_id, record)
        for element_id, record in elements.of_product(held, product).items()
        if kind_of.GENERAL.ids(record.data) and not elements.is_retired(record.data)
    ]
    lines = [f"{indent}which elements are a kind of another:"] if found else []
    tree = Tree.of(held, product)
    for whole in found:
        lines.append(f"{indent}  {whole.element} is a kind of {', '.join(whole.kind_of[:1])}")
        lines += [f"{indent}    {each}" for each in _differing(tree, whole)]
    return lines


def told_from(said_from: str | None) -> str:
    """That words are taken over from the element `said_from`; nothing for an element's own."""
    return f", taken over from {said_from}" if said_from else ""


def _differing(tree: Tree, whole: Whole) -> Iterable[str]:
    """What the element `whole` says itself that its general one does not."""
    for part in whole.parts:
        if part.taken_from is None and not elements.is_retired(part.record.data):
            yield (
                f"{part.element} in place of {part.in_place_of}"
                if part.in_place_of
                else f"{part.element} added"
            )
        yield from _replacing(tree, whole.element, part)
    for each in whole.leaves_out:
        yield f"without {each}"


def _replacing(tree: Tree, kind: str, part: Part) -> Iterable[str]:
    """Each part deeper within `part`, one of the element `kind`'s own, that stands in place of one
    `kind` would take over. One that does so for another kind, which lies in `kind`, is told at
    that."""
    for each in part.parts if part.taken_from is None else ():
        retired = elements.is_retired(each.record.data)
        if each.taken_from is None and not retired and tree.replaces_in(each.element) == kind:
            yield f"{each.element} in place of {each.in_place_of}"
        yield from _replacing(tree, kind, each)


def _parts(parts: Iterable[Part], indent: str, told: set[int]) -> Iterable[str]:
    """A line for each of `parts` and of theirs, at any depth. The parts of one told before, by what
    was `told`, are only counted."""
    for part in parts:
        instead = f", in place of {part.in_place_of}" if part.in_place_of else ""
        retired = _retired(part.record)
        named = f"{indent}{part.element}{retired}{instead}{told_from(part.taken_from)}"
        if taken_over.told_before(part.parts, told):
            yield f"{named}, its {count(len(part.parts), 'part', 'parts')} listed above"
        else:
            yield named
            yield from _parts(part.parts, f"{indent}  ", told)


def _retired(record: Record | None) -> str:
    return ", retired" if record is not None and elements.is_retired(record.data) else ""
