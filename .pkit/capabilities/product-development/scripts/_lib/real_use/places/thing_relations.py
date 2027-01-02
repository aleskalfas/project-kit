"""What stands between each used thing of a product and the others (product-development DEC-020
points 1, 2 and 6): its pieces, and theirs, at any depth; what it is a piece of; and what acted on
it, or had its effect shown by it, each said at that other thing. It is worked out from the files
each time, and is plain data, so that a page that tells it works out nothing."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from _lib.real_use.models.field_models import Mention
from _lib.real_use.places import acts, field_place_pieces, field_places
from _lib.real_use.places.acts import Act
from _lib.real_use.places.field_place_sureness import Sureness
from _lib.real_use.places.field_places import FieldPlace, UsedThing


@dataclass(frozen=True)
class Nested:
    """A piece as what it is a piece of names it; whether it stands, neither set aside nor missing
    from the product; and, where it does, its own pieces, in the order they worked. One that is
    among the pieces of the same thing twice has them only the first time, and after that only how
    many they are, `not_repeated`."""

    named: Mention
    stands: bool
    pieces: tuple[Nested, ...]
    not_repeated: int = 0


@dataclass(frozen=True)
class Relations:
    """What stands between one used thing and the others: its pieces, in the order they worked; what
    it is a piece of; what acted on it; and what it showed the effect of."""

    pieces: tuple[Nested, ...]
    piece_of: tuple[Mention, ...]
    acted_on_by: tuple[Act, ...]
    showed_effect_of: tuple[Act, ...]

    @property
    def acts(self) -> tuple[Act, ...]:
        """All that is said at others of what they did to it."""
        return *self.acted_on_by, *self.showed_effect_of


def of_places(places: Iterable[FieldPlace], sureness: Sureness) -> dict[str, Relations]:
    """The relations of each used thing in use at `places`, a product's, by its id, where what the
    places say is as sure as `sureness` tells."""
    places = tuple(places)
    things = field_place_pieces.standing(places)
    wholes = field_place_pieces.wholes(things)
    done: dict[tuple[str, str], list[Act]] = {}
    for act in acts.of(places, sureness).every:
        done.setdefault((act.on.id, act.part), []).append(act)
    return {
        thing_id: Relations(
            pieces=_pieces(thing, things, {thing_id}),
            piece_of=tuple(Mention(each.id, each.name) for each in wholes.get(thing_id, ())),
            acted_on_by=tuple(done.get((thing_id, field_places.ACTED_ON), ())),
            showed_effect_of=tuple(done.get((thing_id, field_places.SHOWED_EFFECT), ())),
        )
        for thing_id, thing in things.items()
    }


def _pieces(
    thing: UsedThing, things: Mapping[str, UsedThing], opened: set[str]
) -> tuple[Nested, ...]:
    """The pieces of `thing`, at any depth, each added to those `opened`. One opened before is told
    with only how many they are: several wholes that share pieces, layer under layer, would else
    double what is told at each layer, and a circle, which only a hand edit makes, would never
    end."""
    found: list[Nested] = []
    for each in thing.pieces:
        if each.id not in things:
            found.append(Nested(each, stands=False, pieces=()))
        elif each.id in opened:
            many = len(things[each.id].pieces)
            found.append(Nested(each, stands=True, pieces=(), not_repeated=many))
        else:
            opened.add(each.id)
            own = _pieces(things[each.id], things, opened)
            found.append(Nested(each, stands=True, pieces=own))
    return tuple(found)
