"""What stands of each used thing of a product at each level of its field, compared or not
(product-development DEC-021 points 1 and 5), as `thing_at_level` tells it, so that whoever reads of
a thing may choose the level; with how much of it is the level's own, and, each counted apart, how
much is said of other levels."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from _lib.common import levels
from _lib.common.model import Holdings
from _lib.common.phrasing import count
from _lib.real_use.models import thing_at_level
from _lib.real_use.models.field_models import FieldModels
from _lib.real_use.models.thing_at_level import ThingAt
from _lib.real_use.places.field_place_sureness import Sureness
from _lib.real_use.places.field_places import FieldPlace


@dataclass(frozen=True)
class Told:
    """How many statements on a thing at a level are its own, are said of a more general one, of a
    device built into it, or of one that is one of it, none of these contested; and how many are. A
    general one that the level says its own in the place of is not counted."""

    own: int
    in_general: int
    from_device: int
    in_one: int
    contested: int

    def __str__(self) -> str:
        beside = (
            (self.in_general, "in general"),
            (self.from_device, "from a device built in"),
            (self.in_one, "seen in one of them"),
            (self.contested, "contested"),
        )
        own = f"{count(self.own, 'line', 'lines')} of its own" if self.own else "nothing of its own"
        return ", ".join([own, *(f"{many} {said}" for many, said in beside if many)])


@dataclass(frozen=True)
class AtLevel:
    """What stands of a thing `at` a level, and how much that is."""

    at: ThingAt
    told: Told


def of_places(
    held: Holdings, models: FieldModels, sureness: Sureness, places: Iterable[FieldPlace]
) -> dict[str, tuple[AtLevel, ...]]:
    """What stands of each used thing in use at `places`, by its id, at each model in use at which
    something is said of it, in the order of the product's list `models`."""
    found: dict[str, tuple[AtLevel, ...]] = {}
    for place in places:
        for thing in place.in_use if place.set_aside is None else ():
            every = [
                thing_at_level.of(held, models, sureness, place, thing, each)
                for each in models.in_use
            ]
            found[thing.id] = tuple(
                AtLevel(at, _told(at))
                for at in every
                if any(part.said.stands for part in at.parts.values())
            )
    return found


def _told(at: ThingAt) -> Told:
    stands = [each for part in at.parts.values() for each in part.said.stands]
    holding = [each.standing for each in stands if not each.contested]
    return Told(
        own=holding.count(levels.OWN),
        in_general=holding.count(levels.COMES_DOWN) + holding.count(levels.IN_GENERAL),
        from_device=holding.count(levels.BUILT_IN),
        in_one=holding.count(levels.SEEN_IN_ONE),
        contested=sum(each.contested for each in stands),
    )
