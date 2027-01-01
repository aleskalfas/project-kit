"""The real things whose names a product split off keeps as text (product-development DEC-006 point
6; DEC-020 point 3): its elements took after them in the product it was split from, whose field
places stayed there, so no id leads to them."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common.model import Holdings
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use.origins import on_word
from _lib.real_use.origins.on_word import OnWord
from _lib.records.elements import elements

#: The key the file of links keeps them under, and the keys of one.
BY_NAME = "by-name"
ELEMENT = "element"
NAME = "name"


@dataclass(frozen=True)
class KeptName:
    """That an element, by its number, takes after the real thing called `name`: `element_id` is
    its present id, None where the product holds no such element."""

    at: str
    element: int
    element_id: str | None
    name: str
    word: OnWord


def read(held: Holdings, product: str, data: Mapping[str, Any]) -> tuple[KeptName, ...]:
    """The names `data`, the content of the file of links of `product`, keeps, those dropped among
    them, in the order they were written."""
    present = elements.ids_by_number(held, product)
    found: list[KeptName] = []
    for index, entry in enumerate(map(as_mapping, as_list(data.get(BY_NAME)))):
        given = entry.get(ELEMENT)
        number = given if isinstance(given, int) else 0
        name, word = as_text(entry.get(NAME)) or "", on_word.read(entry)
        found.append(KeptName(f"/{BY_NAME}/{index}", number, present.get(number), name, word))
    return tuple(found)


def standing(found: Iterable[KeptName]) -> tuple[KeptName, ...]:
    """Those of `found` that are not dropped."""
    return tuple(each for each in found if each.word.dropped is None)
