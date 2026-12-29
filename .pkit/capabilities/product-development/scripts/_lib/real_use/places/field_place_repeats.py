"""What a used thing and a piece it was made of seem to say alike (product-development DEC-014 point
3): what is said at a piece is not said again at the control. Whether two statements say the same is
the person's to judge, so this only finds where they may: the same words, in whatever part; or, in
one part, the same passage. What each was for is left out of the second, since one passage often
says what the whole was for and what a piece of it did. Two statements of other models never say
the same."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass

from _lib.real_use.places import field_places
from _lib.real_use.places.field_places import FieldPlace, Statement, UsedThing


@dataclass(frozen=True)
class Repeat:
    """A part of a used thing that seems to say what a part of one of its pieces says."""

    whole: UsedThing
    part: str
    piece: UsedThing
    piece_part: str


def found(
    before: FieldPlace | None, after: FieldPlace, others: Iterable[FieldPlace]
) -> tuple[Repeat, ...]:
    """What is said twice between a used thing and its piece where at least one of the two is
    written by the change of a place from `before` to `after`. `others` are the product's places,
    this one, as it stands, among them or not."""
    places = [after, *(each for each in others if each.id != after.id)]
    in_use = {
        thing.id: thing for place in places if place.set_aside is None for thing in place.in_use
    }
    stood = {thing.id: thing for thing in before.used_things} if before is not None else {}
    written = {each.id for each in after.used_things if stood.get(each.id) != each}
    return tuple(
        repeat
        for whole in in_use.values()
        for named in whole.pieces
        if named.id in in_use and written & {whole.id, named.id}
        for repeat in _between(whole, in_use[named.id])
    )


def _between(whole: UsedThing, piece: UsedThing) -> Iterator[Repeat]:
    for part in whole.parts.values():
        for other in piece.parts.values():
            by_passage = part.key == other.key and part.key != field_places.PURPOSE
            pairs = [(said, there) for said in part.holds for there in other.holds]
            if any(_alike(said, there, by_passage=by_passage) for said, there in pairs):
                yield Repeat(whole, part.key, piece, other.key)


def _alike(said: Statement, there: Statement, *, by_passage: bool) -> bool:
    """Whether the two may say the same: by their words, or, where `by_passage`, by a passage both
    cite."""
    models = [set(one.of.names) if one.of is not None else set() for one in (said, there)]
    if all(models) and models[0].isdisjoint(models[1]):
        return False
    if _words(said) == _words(there):
        return True
    passages = {each.slug for each in said.sources} & {each.slug for each in there.sources}
    return by_passage and bool(passages)


def _words(statement: Statement) -> str:
    """The words of `statement`, whatever their case, their spaces and the mark that ends them."""
    return " ".join(statement.words.casefold().split()).rstrip(".!")
