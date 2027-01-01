"""What a used thing was made of, at any depth (product-development DEC-020 point 1): its pieces,
and theirs, wherever they stand. A thing set aside, or at a place set aside, is no piece of anything
any more, and neither is what it was made of on its account. The same the other way: what a thing
is a piece of, and how deep each whole stands within others."""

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


def wholes(things: Mapping[str, UsedThing]) -> dict[str, tuple[UsedThing, ...]]:
    """What each of `things`, those that stand, is a piece of, directly, by its id; one that is a
    piece of nothing is left out."""
    found: dict[str, list[UsedThing]] = {}
    for whole in things.values():
        for piece in dict.fromkeys(each.id for each in whole.pieces):
            if piece in things:
                found.setdefault(piece, []).append(whole)
    return {piece: tuple(of) for piece, of in found.items()}


def from_the_top(things: Mapping[str, UsedThing]) -> tuple[tuple[UsedThing, int], ...]:
    """Each of `things`, those that stand, that has pieces or is no piece of another, once, each
    followed by those of its pieces that have pieces, with how many wholes it stands within there.
    One that is only ever reached in a circle, which a hand edit made, comes last."""
    within = wholes(things)
    found: dict[str, int] = {}
    tops = [each.id for each in things.values() if each.id not in within]
    for start in (*tops, *(each.id for each in things.values() if each.pieces)):
        waiting = [(start, 0)]
        while waiting:
            thing_id, deep = waiting.pop()
            if thing_id in found:
                continue
            found[thing_id] = deep
            below = [each.id for each in things[thing_id].pieces if each.id in things]
            waiting += [(each, deep + 1) for each in reversed(below) if things[each].pieces]
    return tuple((things[thing_id], deep) for thing_id, deep in found.items())
