"""Which words an element has in a sketch request, answered in this one place for all that read them
on behalf of a request or of a sketch drawn for one: the start of a sketcher, the reviews of the
words and of the pictures, the outline, the looks, and what `show` and the sketch explorer list. So
far they are always the element's own, its purpose and how it works (product-development DEC-007
points 5 and 6). A page or a command that is about the element itself, or about a kept view, says
the element's own words, and asks nothing here.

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
from _lib.records.elements import element_values, elements
from _lib.records.fingerprint import Fingerprint
from _lib.sketches.requests import sketch_requests as requests

#: Where words come from: the element's own file.
OWN = "own"

#: The sources a drawing rests on: a change to words from one asks for a look at it.
RESTED_ON = (OWN,)

#: The parts of what is said of an element, in the order they are told, each with what it is called
#: among the words of a request, after the element's number.
_PARTS = {elements.PURPOSE: "what {} is for", elements.HOW_IT_WORKS: "how {} works"}


@dataclass(frozen=True)
class Said:
    """Words said of an element: the `part` they tell, such as its purpose, the words, and the
    `source` they come from."""

    part: str
    words: str
    source: str


@dataclass(frozen=True)
class ElementWords:
    """The words an element, told by its number, has in a request: all that is `said` of it there,
    in order, each with its source. A part may be said more than once, and need not be said."""

    element: int
    said: tuple[Said, ...]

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
        return fingerprint.of_record(elements.WORDS_OF, self.by_part, form)

    def as_brought(self) -> dict[str, Any]:
        """These words as a start keeps them, under the element's number."""
        return {requests.NUMBER: self.element, **self.by_part}


def of(
    held: Holdings, request: Mapping[str, Any] | None, element: Mapping[str, Any]
) -> ElementWords:
    """The words the element `element` has in `request`, as the files `held` now stand; `request` is
    None for a drawing made for none the location holds. Every reader gives the request and the
    files, though the element's own words need neither."""
    return _own(element_values.number(str(element["id"])), element)


def brought(start: Mapping[str, Any]) -> dict[int, ElementWords]:
    """The words each element had when `start`, the start of a sketcher, was recorded, by its
    number."""
    kept = map(as_mapping, as_list(start.get(requests.BROUGHT)))
    return {
        number: _own(number, each)
        for each in kept
        if isinstance(number := each.get(requests.NUMBER), int)
    }


def _own(number: int, data: Mapping[str, Any]) -> ElementWords:
    said = ((part, as_text(data.get(part))) for part in _PARTS)
    return ElementWords(number, tuple(Said(part, words, OWN) for part, words in said if words))
