"""What a product's field leaves open of a used thing that an element takes after, for whoever picks
what a sketch is given of it (product-development DEC-016 point 2): the questions its field place
keeps open, and which piece may answer a question that nothing written of the thing does. Both are
told and never brought. No data says which thing a kept question is about, nor whether a statement
answers a question, so each is named, and a person or the guide decides."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

from _lib.common.plain_text import one_line
from _lib.real_use.models.field_models import Mention
from _lib.real_use.places import field_places
from _lib.real_use.takes_after.field_said import Field
from _lib.real_use.takes_after.takes_after import Link

#: The part of a used thing under which the skill has the answer to a question written, where that
#: is not how the thing was worked or ran: what showed the value or gave the sign, and who used it.
_ANSWERED_IN = {
    "worked-4": field_places.SHOWED_EFFECT,
    "runs-4": field_places.SHOWED_EFFECT,
    "neither-4": field_places.PURPOSE,
}


@dataclass(frozen=True)
class OpenQuestion:
    """A question a field place keeps open: the name of the `place`, and the question's `words`,
    without the guess at it and what a finding claims."""

    place: str
    words: str


def questions(field: Field, thing_id: str) -> tuple[OpenQuestion, ...]:
    """The questions kept open at the place of the used thing `thing_id` and at those of its
    pieces, at any depth."""
    found = field.things.get(thing_id)
    if found is None:
        return ()
    held = (place for place, _ in (found, *field.pieces(thing_id)))
    places = {place.id: place for place in held if place.set_aside is None}
    return tuple(
        OpenQuestion(one_line(place.name), one_line(each.words))
        for place in places.values()
        for each in place.open_questions
    )


def part_of(asked: str) -> str:
    """The part of a used thing that would hold the answer to the question named `asked`, one of the
    skill's or a part itself."""
    if asked in field_places.THING_PARTS:
        return asked
    return _ANSWERED_IN.get(asked, field_places.HOW_WORKED)


def pieces_that_may_answer(
    field: Field, link: Link, asked: str, addressing: frozenset[str]
) -> tuple[Mention, ...]:
    """Each piece of the thing `link` names, at any depth, and each other piece of a thing it is a
    piece of, that says something the link means in the part that would hold the answer to the
    question `asked`, by a statement that rests on none of the passages `addressing` an AI."""
    part = part_of(asked)
    return tuple(
        field.mention(piece)
        for piece in dict.fromkeys(_beside(field, link.thing.id))
        for said in field.says(piece)[:1]
        if any(
            link.means(part, each) and addressing.isdisjoint(each.sources)
            for each in said.parts.get(part, ())
        )
    )


def _beside(field: Field, thing_id: str) -> Iterator[str]:
    """The id of each piece of the used thing `thing_id`, at any depth, and of each other piece of
    one that is made of it."""
    for own, (_, thing) in field.things.items():
        pieces = [each.id for each in thing.pieces]
        if own == thing_id:
            yield from (each.id for _, each in field.pieces(own))
        elif thing_id in pieces and field.set_aside(own) is None:
            yield from (each for each in pieces if each != thing_id)
