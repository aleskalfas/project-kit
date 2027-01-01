"""Which elements of a product the person said are invented, read from its file of links
(product-development DEC-020 point 3): each by its number, with what is new or different in it,
where they said so. One that takes after a real thing too is partly new."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common.model import Holdings
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use.origins import on_word
from _lib.real_use.origins.on_word import OnWord
from _lib.records.elements import elements

#: The key the file of links keeps them under, and the key of what is new or different in one.
INVENTED = "invented"
NEW = "new"
ELEMENT = "element"


@dataclass(frozen=True)
class Invented:
    """That an element, by its number, is invented, or that something in it is: `element_id` is its
    present id, None where the product holds no such element, and `new` what is new or different in
    it, None where the person named nothing."""

    at: str
    element: int
    element_id: str | None
    new: str | None
    word: OnWord


def read(held: Holdings, product: str, data: Mapping[str, Any]) -> tuple[Invented, ...]:
    """What `data`, the content of the file of links of `product`, says is invented, what is
    dropped among it, in the order it was written."""
    present = elements.ids_by_number(held, product)
    found: list[Invented] = []
    for index, entry in enumerate(map(as_mapping, as_list(data.get(INVENTED)))):
        given = entry.get(ELEMENT)
        number = given if isinstance(given, int) else 0
        new, word = as_text(entry.get(NEW)), on_word.read(entry, NEW)
        found.append(Invented(f"/{INVENTED}/{index}", number, present.get(number), new, word))
    return tuple(found)


def standing(found: Iterable[Invented]) -> tuple[Invented, ...]:
    """Those of `found` that are not dropped."""
    return tuple(each for each in found if each.word.dropped is None)
