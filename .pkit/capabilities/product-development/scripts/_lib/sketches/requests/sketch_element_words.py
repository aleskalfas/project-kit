"""Which words an element has in a sketch request, answered in this one place for all that read them
on behalf of a request or of a sketch drawn for one: the start of a sketcher, the reviews of the
words and of the pictures, the outline, the looks, and what `show` and the sketch explorer list.
They are the element's purpose and how it works (product-development DEC-007 points 5 and 6), its
own or, where it is a kind of another and says none, those it takes over from that one (DEC-021
points 3 and 4). With them comes what it acts on, where the request brings both (DEC-020 point 5).
For a real element of a sketch of how something was, what the request brought of the research model
stands in place of them all. A page or a command that is about the element itself, or about a kept
view, says the element's words as `taken_over` reads them, and asks nothing here.

`of` gives the words as the files now stand, `of_research` those a request not written yet would
bring, and `brought` those a start kept, which its sketcher was given. What a start keeps of them is
written and read here alone. No reader asks where words come from to know what to do with them."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.real_use.places import field_places
from _lib.real_use.takes_after import field_said
from _lib.records import fingerprint
from _lib.records.elements import (
    acts_on,
    element_fingerprints,
    element_values,
    elements,
    taken_over,
)
from _lib.records.fingerprint import Fingerprint
from _lib.sketches.real_words import real_word_file
from _lib.sketches.real_words.real_word import OfElement
from _lib.sketches.requests import sketch_requests as requests

#: Where words come from: the element's own file, that of the more general element it takes them
#: over from, or the research model, by what the request brought of it.
OWN = "own"
TAKEN_OVER = "taken-over"
RESEARCH = "research"

#: The sources a drawing rests on: a change to words from one asks for a look at it. What research
#: says since is told beside the drawing, and asks for none (DEC-020 point 5).
RESTED_ON = (OWN, TAKEN_OVER)

#: That an element acts on another the request brings too, which its fingerprint covers apart.
ACTS = acts_on.ACTS_ON

#: The parts of what is said of an element, in the order they are told, each with what it is called
#: among the words of a request, after the element's number. What `sketch_proposal` has judged, and
#: the page with a sketch's layers tells, is found by these names.
_PARTS = {
    field_places.HAD_NONE: "that there was none of {}",
    elements.PURPOSE: "what {} is for",
    elements.HOW_IT_WORKS: "how {} works",
    ACTS: "what {} acts on",
    field_places.ACTED_ON: "what {} acted on",
    field_places.SHOWED_EFFECT: "what showed the effect of {}",
    field_places.WENT_WRONG: "what went wrong with {}",
    field_said.WORKED_TOGETHER: "how the pieces of {} worked together",
}

#: The parts that stand in an element's box, as what it is for.
_IN_THE_BOX = (field_places.HAD_NONE, elements.PURPOSE)

#: The parts an element's own file says in words of their own.
_OF_ITS_FILE = (elements.PURPOSE, elements.HOW_IT_WORKS)

#: The one part of a used thing that goes by another name here.
_AS_SAID_HERE = {field_places.HOW_WORKED: elements.HOW_IT_WORKS}

#: The keys of a line of words a start keeps, beside the element's number.
SAID = "said"
PART = "part"
SOURCE = "source"
WHOSE = "whose"
LEVEL = "level"
KNOWN = "known"


@dataclass(frozen=True)
class Said:
    """Words said of an element: the `part` they tell, such as its purpose, the words, and the
    `source` they come from. `whose` is the number of the more general element they are taken over
    from, None where they are not. `level` is the name of the more general level of the field the
    words are of, and `known` what that leaves open, both empty where they are of none."""

    part: str
    words: str
    source: str
    whose: int | None = None
    level: str = ""
    known: str = ""


@dataclass(frozen=True)
class ElementWords:
    """The words an element, told by its number, has in a request: all that is `said` of it there,
    in order, each with its source. A part may be said more than once, and need not be said. What it
    `acts_on`, as an element's file keeps it, is covered by the words' fingerprint whether or not
    the request brings what it acts on, and so tells it."""

    element: int
    said: tuple[Said, ...]
    acts_on: tuple[Any, ...] = ()

    def _joined(self, parts: Iterable[str]) -> str:
        return " ".join(each.words for part in parts for each in self.said if each.part == part)

    @property
    def purpose(self) -> str:
        """What the element is for, or that there was none of it, empty where neither is said. It is
        what its box says, word for word."""
        return self._joined(_IN_THE_BOX)

    @property
    def purpose_from(self) -> int | None:
        """The number of the more general element its purpose is taken over from, None where it is
        not."""
        said = (each for each in self.said if each.part in _IN_THE_BOX)
        return next((each.whose for each in said if each.whose is not None), None)

    @property
    def how_it_works(self) -> str:
        """How the element works, and all else that research says of it, empty where nothing is
        said. What it acts on stands apart, in `placed`."""
        return self._joined(each for each in _PARTS if each not in (*_IN_THE_BOX, ACTS))

    @property
    def outlined(self) -> dict[str, str]:
        """What the outline of a page shows of the element, by the keys it is found under."""
        found = {elements.PURPOSE: self.purpose, elements.HOW_IT_WORKS: self.how_it_works}
        return {key: words for key, words in found.items() if words}

    @property
    def placed(self) -> tuple[tuple[str, str], ...]:
        """Everything said, each with the place it has among the words of a request."""
        return tuple((self.place(each), each.words) for each in self.said)

    def place(self, said: Said) -> str:
        """The place `said`, one of these words, has among those of a request."""
        return _PARTS[said.part].format(ids.drawn_number(self.element))

    @property
    def rested_on(self) -> bool:
        """Whether a drawing made from these words rests on them."""
        return all(each.source in RESTED_ON for each in self.said)

    def fingerprint(self, form: int = fingerprint.FORM) -> Fingerprint:
        """The fingerprint of these words, whatever their source. Raises CanonicalError where they
        have no canonical text."""
        words = {part: self._joined([part]) for part in _OF_ITS_FILE}
        read = {part: each for part, each in words.items() if each}
        return element_fingerprints.of_words({**read, ACTS: list(self.acts_on)}, form)

    def as_brought(self) -> dict[str, Any]:
        """These words as a start keeps them, under the element's number: what the outline shows,
        and, where they are not all the element's own, each with where it is from."""
        plain = all(each.source == OWN and each.part in _OF_ITS_FILE for each in self.said)
        said = {} if plain else {SAID: [_as_data(each) for each in self.said]}
        return {requests.NUMBER: self.element, **self.outlined, **said}


def _as_data(said: Said) -> dict[str, Any]:
    return {
        PART: said.part,
        requests.WORDS: said.words,
        SOURCE: said.source,
        **({WHOSE: said.whose} if said.whose is not None else {}),
        **({LEVEL: said.level, KNOWN: said.known} if said.level else {}),
    }


def of(
    held: Holdings, request: Mapping[str, Any] | None, element: Mapping[str, Any]
) -> ElementWords:
    """The words the element `element` has in `request`, as the files `held` now stand; `request` is
    None for a drawing made for none the location holds. A request written before its words came
    from the research model has the element's own for a real thing too, as it was judged."""
    number = element_values.number(str(element["id"]))
    real = real_word_file.of_request(held, request).get(number)
    if real is not None:
        return of_lines(number, real.lines)
    words = taken_over.words(held, element)
    acts = words.get(ACTS)
    its_own = (
        Said(part, text, TAKEN_OVER if each.taken_from else OWN, _whose(each))
        for part in _OF_ITS_FILE
        if (each := words.get(part)) is not None and (text := as_text(each.value))
    )
    tells = request is not None and not requests.real_as(request, str(element["id"]))
    acting = _acting(held, request, acts) if tells and request and acts is not None else ()
    return ElementWords(
        number, (*its_own, *acting), tuple(as_list(acts.value)) if acts is not None else ()
    )


def of_lines(number: int, lines: Iterable[real_word_file.Kept]) -> ElementWords:
    """The words the `lines` a request keeps of a real thing give the element numbered `number`."""
    return ElementWords(number, tuple(_of_research(each) for each in lines))


def of_research(every: Iterable[OfElement]) -> dict[int, ElementWords]:
    """The words each real element has in a request that would bring `every`, by its number."""
    return {
        each.number: ElementWords(
            each.number,
            tuple(
                Said(_part(line.part), line.words, RESEARCH, level=line.level, known=line.known)
                for line in each.lines
            ),
        )
        for each in every
    }


def _of_research(line: real_word_file.Kept) -> Said:
    return Said(_part(line.part), line.says, RESEARCH, level=line.level, known=line.known)


def _part(key: str) -> str:
    return _AS_SAID_HERE.get(key, key)


def _whose(said: taken_over.Said) -> int | None:
    return element_values.number(said.taken_from) if said.taken_from is not None else None


def _acting(held: Holdings, request: Mapping[str, Any], acts: taken_over.Said) -> Iterator[Said]:
    """That an element acts on another, one for each of `acts` that the `request` brings too, each
    told by its present name."""
    product = ids.named(str(request.get("id")))
    brought = (
        requests.brought(held, product.product, request) if product and product.product else {}
    )
    for act in acts_on.of(held, {ACTS: acts.value}):
        if act.record is not None and act.element in brought:
            name = elements.name_of(act.record.data)
            words = f"It acts on {ids.drawn_number(element_values.number(act.element))}, {name}"
            source = TAKEN_OVER if acts.taken_from else OWN
            yield Said(ACTS, f"{words}: {act.how}.", source, _whose(acts))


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
    if SAID in data:
        entries = map(as_mapping, as_list(data.get(SAID)))
        return ElementWords(number, tuple(_read(each) for each in entries if _is_said(each)))
    said = ((part, as_text(data.get(part))) for part in _OF_ITS_FILE)
    return ElementWords(number, tuple(Said(part, words, OWN) for part, words in said if words))


def _is_said(entry: Mapping[str, Any]) -> bool:
    """Whether a hand edit left `entry` a part there is, and words."""
    return as_text(entry.get(PART)) in _PARTS and bool(as_text(entry.get(requests.WORDS)))


def _read(entry: Mapping[str, Any]) -> Said:
    whose = entry.get(WHOSE)
    return Said(
        part=str(entry[PART]),
        words=as_text(entry.get(requests.WORDS)) or "",
        source=as_text(entry.get(SOURCE)) or OWN,
        whose=whose if isinstance(whose, int) else None,
        level=as_text(entry.get(LEVEL)) or "",
        known=as_text(entry.get(KNOWN)) or "",
    )
