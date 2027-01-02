"""What became of an element in the product's tree since a sketch of it was drawn, as the page of
the sketch with its layers tells it (product-development DEC-018 point 7): that it was retired, or
moved into another element or out of one. What was said of it when it was drawn stands."""

from __future__ import annotations

import functools
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from typing import Any

from _lib.common.reading import as_list, as_mapping
from _lib.records import fingerprint
from _lib.records.elements import element_fingerprints, element_values, elements
from _lib.sketches.requests import sketch_requests as requests


class Went(Enum):
    """How an element left the place it had: `RETIRED`, or `MOVED` elsewhere in the tree."""

    RETIRED = "retired"
    MOVED = "moved"


@dataclass(frozen=True)
class Gone:
    """That an element `went`, and whether that is known to be `since` the sketch was drawn."""

    went: Went
    since: bool


def of_element(start: Mapping[str, Any], data: Mapping[str, Any]) -> Gone | None:
    """What became of the element `data` since `start`, the start the sketch was drawn from; None
    where it stands as it did."""
    number = element_values.number(str(data["id"]))
    kept = next(
        (
            as_mapping(each.get(requests.FINGERPRINTS)).get(requests.PLACE)
            for each in map(as_mapping, as_list(start.get(requests.BROUGHT)))
            if each.get(requests.NUMBER) == number
        ),
        None,
    )
    now = functools.partial(element_fingerprints.of_place, data)
    since = kept is not None and fingerprint.compare(kept, now) == fingerprint.DIFFERS
    if elements.is_retired(data):
        return Gone(Went.RETIRED, since)
    return Gone(Went.MOVED, since) if since else None
