"""An element's two fingerprints as a drawing keeps them (product-development DEC-007 point 6;
DEC-008 point 7; DEC-021 point 3): one of its words, with those it takes over from a more general
element; and one of its place, with each kind it was drawn as a part of that does not take it over
now. An element that is a kind of nothing, and is drawn as no kind's, keeps the fingerprints it had
before elements had kinds."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from _lib.common.model import Holdings
from _lib.records import fingerprint
from _lib.records.elements import elements, taken_over
from _lib.records.fingerprint import FORM, Fingerprint

#: The key under which the fingerprint of an element's place covers the kinds that gave it up.
GIVEN_UP_BY = "given-up-by"


def of_words(held: Holdings, data: Mapping[str, Any], form: int = FORM) -> Fingerprint:
    """The fingerprint of the words of the element `data`, its own or taken over."""
    return fingerprint.of_record(elements.WORDS_OF, taken_over.as_read(held, data), form)


def of_place(
    data: Mapping[str, Any], form: int = FORM, *, given_up_by: Iterable[int] = ()
) -> Fingerprint:
    """The fingerprint of the place of the element `data`, drawn as a part of each of the kinds
    `given_up_by`, by their numbers, which do not take it over now."""
    covered = fingerprint.covers(elements.PLACE_OF, data)
    content = {**covered["content"], GIVEN_UP_BY: sorted(given_up_by)}
    return fingerprint.take({**covered, "content": content}, form)
