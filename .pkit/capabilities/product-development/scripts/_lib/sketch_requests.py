"""A product's sketch requests, worked out each time they are read (product-development DEC-007
point 5): a request's state, open, withdrawn or fulfilled; what it serves; the elements it brings,
its elements' branches; its annotations and behaviour notes, each by its number; its starts, each a
sketcher started on it; the requests that name an element, whether to draw it or in a note; and each
reference a request keeps, wherever it lies in it."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib import elements, ids, kinds, shaping
from _lib.model import Holdings, Record
from _lib.reading import as_list, as_mapping
from _lib.references import Reference, Refs, under

#: The keys a sketch request keeps its parts under.
KIND = "kind"
SKETCH_SLUG = "sketch-slug"
SERVES = "serves"
PRODUCT = "product"
QUESTION = shaping.QUESTION
ANNOTATIONS = "annotations"
NOTES = "behaviour-notes"
NUMBER = "number"
WORDS = "words"
STARTS = "starts"
SKETCHER = "sketcher"
SERVED = "served"
BROUGHT = "brought"
STYLE = "style"
FINGERPRINTS = "fingerprints"
PLACE = "place"

#: What a request asks for (DEC-007 points 1 and 7).
SKETCH = "sketch"
STORYBOARD = "storyboard"
KINDS = (SKETCH, STORYBOARD)

#: A request's states.
OPEN = "open"
WITHDRAWN = "withdrawn"
FULFILLED = "fulfilled"

#: What the state of a fulfilled request names: the version of a sketch a save made from it.
MADE_IN = Refs("made-in", {"sketch": ids.SKETCH_NAMESPACE}, "The sketch it made.", single=True)
VERSION = "version"


def of_product(held: Holdings, product: str) -> dict[str, Record]:
    """The sketch requests of `product`, by their ids, in id order."""
    return held.of_product(product, ids.SKETCH_REQUEST_NAMESPACE)


def open_ones(held: Holdings, product: str) -> dict[str, Record]:
    """The sketch requests of `product` that are open, by their ids, in id order."""
    return {
        request_id: record
        for request_id, record in of_product(held, product).items()
        if state(record.data) == OPEN
    }


def state(data: Mapping[str, Any]) -> str | None:
    """The name of the latest state of the request `data`, or None where it keeps none."""
    latest = shaping.latest(data)
    return latest.name if latest is not None else None


def served(data: Mapping[str, Any]) -> str | None:
    """The id the request `data` serves, a shaping point's, a variation's or its product's own, or
    None where it names none."""
    serves = as_mapping(data.get(SERVES))
    named = next(iter(kinds.SERVES.ids(serves)), None)
    return named or serves.get(PRODUCT)


def brought(held: Holdings, product: str, data: Mapping[str, Any]) -> dict[str, Record]:
    """The elements the request `data` of `product` brings: those it names to draw, each with every
    element it contains, as the tree now stands."""
    return elements.branches(held, product, kinds.DRAWS.ids(data))


def annotations(data: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """The annotations the request `data` asks for, in their order."""
    return [as_mapping(each) for each in as_list(data.get(ANNOTATIONS))]


def notes(data: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """The behaviour notes the request `data` holds, in their order."""
    return [as_mapping(each) for each in as_list(data.get(NOTES))]


def starts(data: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """Each start of a sketcher the request `data` records, the latest last."""
    return [as_mapping(each) for each in as_list(data.get(STARTS))]


def numbers_brought(start: Mapping[str, Any]) -> frozenset[int]:
    """The numbers of the elements the request brought when `start`, a start on it, was
    recorded."""
    given = (as_mapping(each).get(NUMBER) for each in as_list(start.get(BROUGHT)))
    return frozenset(number for number in given if isinstance(number, int))


def naming(held: Holdings, element_id: str) -> dict[str, Record]:
    """Each sketch request that names the element `element_id`, to draw it or in a behaviour note,
    by its id."""
    named = ids.named(element_id)
    if named is None or named.product is None:
        return {}
    return {
        request_id: record
        for request_id, record in of_product(held, named.product).items()
        if elements.concerns(record.data, element_id) or notes_naming(record.data, element_id)
    }


def notes_naming(data: Mapping[str, Any], element_id: str) -> list[Mapping[str, Any]]:
    """The behaviour notes of the request `data` that name the element `element_id`."""
    return [note for note in notes(data) if elements.concerns(note, element_id)]


def references(data: Mapping[str, Any]) -> list[Reference]:
    """Each reference the request `data` keeps: what it serves, the elements it names to draw, those
    each behaviour note names, and the sketch a save made from it. What a start recorded is held by
    an element's number, and is no reference."""
    found = [
        *under(f"/{SERVES}", kinds.SERVES.references(as_mapping(data.get(SERVES)))),
        *kinds.DRAWS.references(data),
    ]
    for index, note in enumerate(notes(data)):
        found += under(f"/{NOTES}/{index}", kinds.INVOLVES.references(note))
    for index, entry in enumerate(as_list(data.get(shaping.STATES))):
        found += under(f"/{shaping.STATES}/{index}", MADE_IN.references(as_mapping(entry)))
    return found
