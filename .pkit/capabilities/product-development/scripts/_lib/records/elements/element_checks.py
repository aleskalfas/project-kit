"""What the check finds broken in a product's element tree, as errors, whether a command or a hand
edit wrote it (product-development DEC-007 point 3; DEC-002 point 11): an element naming as its
container itself or an element it contains; a product element naming what it stands for; a name,
current or former, belonging to two elements of a product; and one number given to two elements,
since the number alone says which element an id means. A reference that gives an element's earlier
name is the core's data validation's to find, since no file holds that id. Each finding's label is
listed in the README's "The check"."""

from __future__ import annotations

from _lib.common import ids
from _lib.common.findings import ERROR, Finding
from _lib.common.model import Holdings, Record
from _lib.records.elements import elements


def findings(held: Holdings) -> list[Finding]:
    """Every finding of the location's elements."""
    found: list[Finding] = []
    for product in held.products:
        tree = elements.of_product(held, product)
        found += _numbers(tree)
        found += _names(tree)
        for element_id, record in tree.items():
            found += _contains(held, element_id, record)
            found += _stands_for(element_id, record)
    return found


def _contains(held: Holdings, element_id: str, record: Record) -> list[Finding]:
    """An element among those that contain it."""
    if element_id not in elements.containers(held, element_id):
        return []
    message = (
        f"the element `{element_id}` names a container it contains itself: the elements form a "
        f"tree, so move one of them, `pkit product element move`"
    )
    return [Finding(ERROR, f"{record.rel}#/{elements.CONTAINER}", message, "contains")]


def _stands_for(element_id: str, record: Record) -> list[Finding]:
    """A product element that names what it stands for."""
    data = record.data
    if data.get(elements.MARK) != elements.PRODUCT or not data.get(elements.STANDS_FOR):
        return []
    message = (
        f"the element `{element_id}` is marked product and names what it stands for, which only a "
        f"scene element does"
    )
    return [Finding(ERROR, f"{record.rel}#/{elements.STANDS_FOR}", message, "stands-for")]


def _names(tree: dict[str, Record]) -> list[Finding]:
    """A name, current or former, that an element before it by id has, or had."""
    owners: dict[str, str] = {}
    found: list[Finding] = []
    for element_id, record in tree.items():
        for name in (elements.name_of(record.data), *elements.former_names(record.data)):
            owner = owners.setdefault(elements.alike(name), element_id)
            if owner == element_id:
                continue
            message = (
                f"the name `{name}` belongs to `{owner}` and to `{element_id}`: a name, current "
                f"or former, belongs to one element of the product"
            )
            found.append(Finding(ERROR, record.rel, message, "element-name"))
    return found


def _numbers(tree: dict[str, Record]) -> list[Finding]:
    """An element whose number another before it by id has."""
    owners: dict[ids.Numbered | None, str] = {}
    found: list[Finding] = []
    for element_id, record in tree.items():
        owner = owners.setdefault(ids.read_numbered(element_id), element_id)
        if owner == element_id:
            continue
        message = (
            f"the elements `{owner}` and `{element_id}` have one number, and the number alone says "
            f"which element an id means: give one of them another number, in its file, its file's "
            f"name and each reference to it"
        )
        found.append(Finding(ERROR, record.rel, message, "element-number"))
    return found
