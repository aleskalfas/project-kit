"""The proposal of a sketch of how something real was (product-development DEC-015 point 4): every
word its sketcher will be given that concerns a real element, each with where it stands, told by the
elements' numbers. It holds the words of the real elements and what is to change of them; the
question, what a redraw asks for, each frame with the states in it, each annotation, and what to
take from each picture, since these speak of the whole drawing; and each behaviour note that names a
real element, those a redraw brings along among them. A word on an element that is the person's own
idea is none of it, save the state it stands in within a frame. The proposal is judged claim by
claim, a sentence each. Its fingerprint tells whether the words drawn are still the words judged
(DEC-002 point 7), and no rename of an element changes it. A claim is on a real thing where its
place says so, or where it names one (`sketch_names`): a run may not wave such a one through. What
a redraw asks for is an order to whoever draws, so naming a thing there claims nothing of it."""

from __future__ import annotations

from collections.abc import Collection, Iterator, Mapping
from dataclasses import dataclass, replace
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.plain_text import one_line
from _lib.common.reading import as_text
from _lib.real_use.models import field_models
from _lib.real_use.places.field_places import Around
from _lib.records import fingerprint, kinds
from _lib.records.elements import element_values, elements
from _lib.records.fingerprint import Fingerprint
from _lib.research import sentences
from _lib.research.facts.fact_verdicts import Claim
from _lib.sketches import sketch_versions
from _lib.sketches.requests import sketch_element_words, sketch_real_things
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.requests.sketch_element_words import ElementWords
from _lib.sketches.requests.sketch_real_things import RealThing
from _lib.sketches.reviews import sketch_names
from _lib.sketches.reviews.sketch_names import Name

#: What the fingerprint of a proposal is taken of.
_WORDS_OF = "sketch-request-words-of-the-real"


@dataclass(frozen=True)
class Words:
    """Words of the proposal: where they stand, the words, whether their place makes them words on
    a real element, and whether they are an order to whoever draws."""

    place: str
    text: str
    on_a_real_thing: bool
    an_order: bool = False


@dataclass(frozen=True)
class Proposal:
    """What a request says of the real `things` it shows: its `words`, in the order they are told;
    the ids of the field `pictures` it names; the names of the elements that are the person's own
    `ideas`; how it names each real thing, as the fingerprint covers it; and what in a sentence
    names one of them."""

    things: tuple[RealThing, ...]
    words: tuple[Words, ...]
    pictures: tuple[str, ...]
    ideas: tuple[str, ...]
    named: tuple[Mapping[str, Any], ...]
    names: frozenset[Name]

    @property
    def claims(self) -> tuple[Claim, ...]:
        """The proposal claim by claim, each a sentence of its words, numbered from 1."""
        told = [(each, words) for each in self.words for words in sentences.split(each.text)]
        return tuple(
            Claim(
                number,
                each.place,
                words,
                each.on_a_real_thing
                or (not each.an_order and sketch_names.says_of_one(words, self.names)),
            )
            for number, (each, words) in enumerate(told, start=1)
        )

    def fingerprint(self, form: int = fingerprint.FORM) -> Fingerprint:
        """The fingerprint of the proposal's words, and of the real things and models it names."""
        words = [{"place": each.place, requests.WORDS: each.text} for each in self.words]
        content = {requests.REAL: list(self.named), "words": words}
        return fingerprint.take({"of": _WORDS_OF, "content": content}, form)

    def matches(self, kept: object) -> bool:
        """Whether `kept`, the fingerprint a file keeps, is this proposal's."""
        return fingerprint.compare(kept, self.fingerprint) == fingerprint.MATCHES


def of(
    held: Holdings,
    product: str,
    data: Mapping[str, Any],
    read_by: Around,
    drawn_from: Mapping[int, ElementWords] | None = None,
) -> Proposal | None:
    """The proposal of the request `data` of `product`, as the files now stand, by what the product
    keeps of its field, `read_by`. Where a sketch was drawn for it already, `drawn_from` gives the
    words each element had then, by its number, which stand in place of those it has now, and of one
    it no longer brings; so do those a request not written yet would bring. None for a request that
    does not show how it was."""
    if requests.shows(data) != requests.HOW_IT_WAS:
        return None
    tree = {
        element_values.number(element_id): record.data
        for element_id, record in requests.brought(held, product, data).items()
        if not elements.is_retired(record.data)
    }
    named = tuple(map(_named, requests.real(data)))
    real = {each[requests.NUMBER] for each in named}
    given = drawn_from or {}
    # What was drawn stands, though its element was retired or moved out of the branch since.
    of_the_real = {
        number: given.get(number) or sketch_element_words.of(held, data, tree[number])
        for number in dict.fromkeys((*tree, *given))
        if number in real
    }
    told = (
        replace(each, text=one_line(each.text)) for each in _words(held, data, of_the_real, real)
    )
    things = sketch_real_things.of_request(data, read_by)
    names = {number: elements.name_of(each) for number, each in tree.items()}
    return Proposal(
        things=things,
        words=tuple(each for each in told if each.text),
        pictures=tuple(str(each.get(requests.PICTURE)) for each in requests.field_pictures(data)),
        ideas=tuple(_drawn_as(number, tree[number]) for number in tree if number not in real),
        named=named,
        names=sketch_names.of(
            real_elements=[name for number, name in names.items() if number in real],
            real_things=[each.name for each in things],
            ideas=[name for number, name in names.items() if number not in real],
        ),
    )


def _named(entry: Mapping[str, Any]) -> dict[str, Any]:
    """How the entry `entry` of a request names a real thing, its element by its number."""
    kept = (requests.THING, requests.USED_THING, field_models.MODELS)
    return {
        requests.NUMBER: _number(requests.IS_REAL.ids(entry)),
        **{key: entry[key] for key in kept if key in entry},
    }


def _drawn_as(number: int, data: Mapping[str, Any]) -> str:
    return f"{ids.drawn_number(number)}, named {elements.name_of(data)}"


def shown_by(held: Holdings, thing: RealThing) -> str:
    """How the element that shows `thing` is named, after its number."""
    record = held.element(thing.element)
    return _drawn_as(_number([thing.element]), record.data) if record is not None else thing.element


# --- the words, in the order they are told --------------------------------------------------------


def _words(
    held: Holdings,
    data: Mapping[str, Any],
    of_the_real: Mapping[int, ElementWords],
    real: Collection[int],
) -> Iterator[Words]:
    purpose = sketch_versions.purpose(held, data)
    yield Words("the question", _text(purpose, requests.QUESTION), False)
    yield Words("what to change", _text(data, requests.ASKS), False, an_order=True)
    for each in of_the_real.values():
        for place, words in each.placed:
            yield Words(place, words, True)
    for one in requests.changed(data):
        if (number := _number(requests.CHANGES_ONE.ids(one))) in real:
            place = f"what to change of {ids.drawn_number(number)}"
            yield Words(place, _text(one, requests.WORDS), True)
    for frame in requests.frames(data):
        yield from _in_frame(frame, real)
    sketch = sketch_versions.redrawn(held, data)
    brought = sketch_versions.standing_notes(held, sketch.data) if sketch is not None else []
    for note in (*brought, *requests.notes(data)):
        if real & {element_values.number(each) for each in kinds.INVOLVES.ids(note)}:
            yield Words(f"note {note.get(requests.NUMBER)}", _text(note, requests.WORDS), True)
    for each in requests.annotations(data):
        place = f"annotation {each.get(requests.NUMBER)}"
        yield Words(place, _text(each, requests.WORDS), False)
    for each in requests.field_pictures(data):
        place = f"what to take from the picture {each.get(requests.PICTURE)}"
        yield Words(place, _text(each, requests.WORDS), False)


def _in_frame(frame: Mapping[str, Any], real: Collection[int]) -> Iterator[Words]:
    place = f"frame {frame.get(requests.NUMBER)}"
    yield Words(place, _text(frame, requests.WORDS), False)
    for each in requests.element_states(frame):
        number = _number(requests.STANDS_IN.ids(each))
        where = f"{ids.drawn_number(number)} in {place}"
        yield Words(where, _text(each, requests.WORDS), number in real)


def _number(element_ids: list[str]) -> int:
    """The number of the first of `element_ids`, 0, which none has, where a file names none."""
    numbered = ids.read_numbered(element_ids[0]) if element_ids else None
    return numbered.number if numbered is not None else 0


def _text(data: Mapping[str, Any], key: str) -> str:
    return as_text(data.get(key)) or ""
