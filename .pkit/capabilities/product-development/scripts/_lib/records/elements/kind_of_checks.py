"""What the check finds of elements that are a kind of another (product-development DEC-021 point 3;
DEC-002 point 11). As errors, an element that goes back to itself through what elements contain and
what they are a kind of. As warnings, what a legitimate change elsewhere may leave behind and what
then changes nothing: a part that stands in place of one that would not be taken over anyway, and
one left out likewise. The commands that write kinds refuse what would add one of either
(`kind_of_writes`). That each other element is one of the same product is held where every reference
is (`checks`). The finding's label is listed in the README's "The check"."""

from __future__ import annotations

from _lib.common.findings import ERROR, WARNING, Finding
from _lib.common.model import Holdings, Record
from _lib.records.elements import elements, kind_of
from _lib.records.elements.taken_over import Tree

LABEL = "kind-of"


def findings(held: Holdings) -> list[Finding]:
    """Every finding of the location's elements that are a kind of another."""
    return [each for product in held.products for each in of_product(held, product)]


def of_product(held: Holdings, product: str) -> list[Finding]:
    """Every finding of the elements of `product` that are a kind of another."""
    tree = Tree.of(held, product)
    return [
        each
        for element_id, record in elements.of_product(held, product).items()
        for each in _of(tree, element_id, record)
    ]


def _of(tree: Tree, element_id: str, record: Record) -> list[Finding]:
    found: list[Finding] = []
    if tree.goes_back_to_itself(element_id):
        message = (
            f"the element `{element_id}` is a kind of `{tree.general[element_id]}`, which leads "
            f"back to it through what elements contain and what they are a kind of: make it a kind "
            f"of another, or move one of them out"
        )
        found.append(Finding(ERROR, f"{record.rel}#/{kind_of.KIND_OF}", message, LABEL))
    replaced = tree.replaces.get(element_id)
    if replaced is not None and not _could_replace(tree, element_id, replaced):
        message = (
            f"the element `{element_id}` is said to stand in place of `{replaced}`, and lies in no "
            f"element that would take that over from a more general one: drop that it does, or put "
            f"it in one"
        )
        found.append(Finding(WARNING, f"{record.rel}#/{kind_of.IN_PLACE_OF}", message, LABEL))
    left = tree.left.get(element_id, ())
    could = tree.could_take_over(element_id) if left else set[str]()
    for index, each in enumerate(left):
        if each not in could:
            message = (
                f"the element `{element_id}` is said to leave out `{each}`, which it would not "
                f"take over from a more general one: drop that it does"
            )
            at = f"{record.rel}#/{kind_of.LEAVES_OUT}/{index}"
            found.append(Finding(WARNING, at, message, LABEL))
    return found


def _could_replace(tree: Tree, element_id: str, replaced: str) -> bool:
    kind = tree.replaces_in(element_id)
    return kind is not None and replaced in tree.could_take_over(kind)
