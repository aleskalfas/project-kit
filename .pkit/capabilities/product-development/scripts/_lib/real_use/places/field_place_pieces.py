"""What a used thing was made of, at any depth (product-development DEC-020 point 1): its pieces,
and theirs, wherever they stand. A thing set aside, or at a place set aside, is no piece of anything
any more, and neither is what it was made of on its account."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from _lib.common import walks
from _lib.real_use.places.field_places import FieldPlace, UsedThing


def standing(places: Iterable[FieldPlace]) -> dict[str, UsedThing]:
    """The used things of `places` in use, by their ids."""
    return {
        thing.id: thing for place in places if place.set_aside is None for thing in place.in_use
    }


def beneath(thing: UsedThing, things: Mapping[str, UsedThing]) -> tuple[UsedThing, ...]:
    """Each of `things`, those that stand, that `thing` was made of, at any depth: a piece, then its
    own pieces, then the next, each once."""

    def pieces(thing_id: str) -> list[str]:
        made = thing if thing_id == thing.id else things[thing_id]
        return [each.id for each in made.pieces if each.id in things]

    return tuple(things[each] for each in walks.beneath(thing.id, pieces))
