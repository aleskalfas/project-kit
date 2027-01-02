"""Which words an element has in a sketch request, answered in this one place for all that read them
on behalf of a request or of a sketch drawn for one: the start of a sketcher, the reviews of the
words and of the pictures, the outline, the looks, and what `show` and the sketch explorer list.
They are the element's purpose and how it works (product-development DEC-007 points 5 and 6), its
own or, where it is a kind of another and says none, those it takes over from that one (DEC-021
points 3 and 4). A page or a command that is about the element itself, or about a kept view, says
the element's words as `taken_over` reads them, and asks nothing here.

`of` gives the words as the files now stand, and `brought` those a start kept, which its sketcher
was given. What a start keeps of them is written and read here alone.

Words from elsewhere are added here: as a source of their own in `of`, with the request that asks
for them, and in how a start keeps them. No reader asks where words come from to know what to do
with them, so none changes."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.records import fingerprint
from _lib.records.elements import (
    acts_on,
    element_fingerprints,
    element_values,
    elements,
    taken_over,
)
from _lib.records.fingerprint import Fingerprint
from _lib.sketches.requests import sketch_requests as requests

#: Where words come from: the element's own file, or that of the more general element it takes them
#: over from, which `Said.whose` names.
OWN = "own"
TAKEN_OVER = "taken-over"

#: The sources a drawing rests on: a change to words from one asks for a look at it.
RESTED_ON = (OWN, TAKEN_OVER)

#: The parts of what is said of an element, in the order they are told, each with what it is called
#: among the words of a request, after the element's number.
_PARTS = {elements.PURPOSE: "what {} is for", elements.HOW_IT_WORKS: "how {} works"}


@dataclass(frozen=True)
class Said:
    """Words said of an element: the `part` they tell, such as its purpose, the words, and the
    `source` they come from, with the id of the element `whose` they are, None where they are its
    own, or where a start kept them, which does not say."""

    part: str
    words: str
    source: str
    whose: str | None = None


@dataclass(frozen=True)
class ElementWords:
    """The words an element, told by its number, has in a request: all that is `said` of it there,
    in order, each with its source. A part may be said more than once, and need not be said. What it
    `acts_on`, as an element's file keeps it, is a part of its words that only their fingerprint
    covers: no request tells it, and no start keeps it in words."""

    element: int
    said: tuple[Said, ...]
    acts_on: tuple[Any, ...] = ()

    @property
    def by_part(self) -> dict[str, str]:
        """The words of each part that is said, by the part."""
        found: dict[str, list[str]] = {}
        for each in self.said:
            found.setdefault(each.part, []).append(each.words)
        return {part: " ".join(words) for part, words in found.items()}

    @property
    def purpose(self) -> str:
        """What the element is for, empty where that is not said."""
        return self.by_part.get(elements.PURPOSE, "")

    @property
    def how_it_works(self) -> str:
        """How the element works, empty where that is not said."""
        return self.by_part.get(elements.HOW_IT_WORKS, "")

    @property
    def placed(self) -> tuple[tuple[str, str], ...]:
        """Everything said, each with the place it has among the words of a request."""
        number = ids.drawn_number(self.element)
        return tuple((_PARTS[each.part].format(number), each.words) for each in self.said)

    @property
    def rested_on(self) -> bool:
        """Whether a drawing made from these words rests on them."""
        return all(each.source in RESTED_ON for each in self.said)

    def fingerprint(self, form: int = fingerprint.FORM) -> Fingerprint:
        """The fingerprint of these words, whatever their source. Raises CanonicalError where they
        have no canonical text."""
        read = {**self.by_part, acts_on.ACTS_ON: list(self.acts_on)}
        return element_fingerprints.of_words(read, form)

    def as_brought(self) -> dict[str, Any]:
        """These words as a start keeps them, under the element's number."""
        return {requests.NUMBER: self.element, **self.by_part}


def of(
    held: Holdings, request: Mapping[str, Any] | None, element: Mapping[str, Any]
) -> ElementWords:
    """The words the element `element` has in `request`, as the files `held` now stand; `request` is
    None for a drawing made for none the location holds. Every reader gives the request, though the
    element's words do not need it yet."""
    words = taken_over.words(held, element)
    read = ((part, words[part]) for part in _PARTS if part in words)
    acts = words.get(acts_on.ACTS_ON)
    return ElementWords(
        element_values.number(str(element["id"])),
        tuple(
            Said(part, text, TAKEN_OVER if each.taken_from else OWN, each.taken_from)
            for part, each in read
            if (text := as_text(each.value))
        ),
        tuple(as_list(acts.value)) if acts is not None else (),
    )


def brought(start: Mapping[str, Any]) -> dict[int, ElementWords]:
    """The words each element had when `start`, the start of a sketcher, was recorded, by its
    number."""
    return {number: _kept(number, each) for number, each in _brought(start).items()}


def changed_since(start: Mapping[str, Any], now: ElementWords) -> bool:
    """Whether the words of an element, as they stand `now`, are others than those it had when
    `start`, the start of a sketcher, was recorded, by the fingerprint that kept. No for one the
    start did not bring."""
    kept = as_mapping(_brought(start).get(now.element, {}).get(requests.FINGERPRINTS))
    found = fingerprint.compare(kept.get(requests.WORDS), now.fingerprint)
    return found == fingerprint.DIFFERS


def _brought(start: Mapping[str, Any]) -> dict[int, Mapping[str, Any]]:
    """What `start` kept of each element it brought, by the element's number."""
    return {
        number: each
        for each in map(as_mapping, as_list(start.get(requests.BROUGHT)))
        if isinstance(number := each.get(requests.NUMBER), int)
    }


def _kept(number: int, data: Mapping[str, Any]) -> ElementWords:
    said = ((part, as_text(data.get(part))) for part in _PARTS)
    return ElementWords(number, tuple(Said(part, words, OWN) for part, words in said if words))
