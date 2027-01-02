"""What each thing of a sketch acts on, and what acts on it, as the page of the sketch with its
layers names it (product-development DEC-018 point 7): each other element by its name, in a word or
two how, and whether the sketch draws it, so that it can be lit and led to. It is the product as it
stands, what an element takes over from its general one among it."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Collection, Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common.model import Holdings
from _lib.common.plain_text import capital, one_line
from _lib.records.elements import acts_on, element_values, elements
from _lib.sketches.requests import sketch_element_words


@dataclass(frozen=True)
class Neighbour:
    """An element at the other end: its name; `how` the one that acts does so, in a word or two;
    and its number where the sketch draws it, None where it is only named."""

    name: str
    how: str
    drawn: int | None


@dataclass(frozen=True)
class Acts:
    """What an element acts `on`, and what it is acted on `by`."""

    on: tuple[Neighbour, ...] = ()
    by: tuple[Neighbour, ...] = ()


def of_product(
    held: Holdings, product: str, request: Mapping[str, Any], drawn: Collection[int]
) -> dict[int, Acts]:
    """What each element of `product` acts on and what acts on it, by its number, in the words of
    the sketch `request`, where the sketch draws those numbered `drawn`. One retired acts on
    nothing."""
    on: dict[int, list[Neighbour]] = defaultdict(list)
    by: dict[int, list[Neighbour]] = defaultdict(list)
    for number, record in elements.by_number(held, product).items():
        if elements.is_retired(record.data):
            continue
        words = sketch_element_words.of(held, request, record.data)
        for act in acts_on.of(held, {acts_on.ACTS_ON: list(words.acts_on)}):
            if act.record is None or elements.is_retired(act.record.data):
                continue
            other = element_values.number(act.element)
            on[number].append(_neighbour(act.record.data, other, act.how, drawn))
            by[other].append(_neighbour(record.data, number, act.how, drawn))
    return {each: Acts(tuple(on[each]), tuple(by[each])) for each in {*on, *by}}


def _neighbour(data: Mapping[str, Any], number: int, how: str, drawn: Collection[int]) -> Neighbour:
    return Neighbour(called(data), one_line(how), number if number in drawn else None)


def called(data: Mapping[str, Any]) -> str:
    """How the page calls the element `data`, by its name."""
    return capital(one_line(elements.name_of(data)).replace("-", " "))
