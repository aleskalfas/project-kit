"""What acted on what among the used things of a product (product-development DEC-020 point 2),
worked out from the statements that say so, and stored nowhere. Each stands on one statement, under
what a thing acted on or what showed its effect, and is gone with it, or with the thing it stands
at. It has the statement's sources, limit and models."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from _lib.real_use.models.field_models import Mention
from _lib.real_use.places import field_places
from _lib.real_use.places.field_place_sureness import Sure, Sureness
from _lib.real_use.places.field_places import FieldPlace, Statement
from _lib.research.facts import fact_verdicts

#: The parts a statement of which may name used things.
PARTS = field_places.NAMING_PARTS


@dataclass(frozen=True)
class Act:
    """That the used thing `by` acted on the thing `on`, or, by its `part`, that `on` showed its
    effect; the `statement` that says so, at `place`, and how sure that is; and the verdict on
    whether its passages mean the thing `on`, *not judged* until the fact reviewer judges the things
    a statement names."""

    by: Mention
    on: Mention
    part: str
    place: str
    statement: Statement
    sure: Sure
    judged: str = fact_verdicts.NOT_JUDGED


@dataclass(frozen=True)
class Acts:
    """All of a product's, in the order of its places."""

    every: tuple[Act, ...]

    def of(self, thing_id: str) -> tuple[Act, ...]:
        """What the used thing `thing_id` acted on, and what showed its effect."""
        return tuple(each for each in self.every if each.by.id == thing_id)

    def on(self, thing_id: str) -> tuple[Act, ...]:
        """What acted on the used thing `thing_id`, or had its effect shown by it: the other end of
        what is said at those."""
        return tuple(each for each in self.every if each.on.id == thing_id)


def of(places: Iterable[FieldPlace], sureness: Sureness) -> Acts:
    """What acted on what at `places`, a product's, as sure as `sureness` tells. What is set aside
    says nothing."""
    return Acts(
        tuple(
            Act(
                by=Mention(thing.id, thing.name),
                on=named,
                part=key,
                place=place.id,
                statement=statement,
                sure=sureness.at(place.id, statement.at),
            )
            for place in places
            if place.set_aside is None
            for thing in place.in_use
            for key in PARTS
            for statement in thing.parts[key].holds
            for named in statement.used_things
        )
    )
