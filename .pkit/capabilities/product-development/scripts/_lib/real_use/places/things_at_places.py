"""Which used thing a thing in a field picture is, by the field places that name it (DEC-012 points
1 and 6). The page of a product's field places and that of a report's pictures both take it from
here, so they say the same. A place or a used thing set aside names nothing."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from _lib.pictures import picture_things
from _lib.real_use.places.field_place_sureness import Sureness
from _lib.real_use.places.field_places import FieldPlace, UsedThing


@dataclass(frozen=True)
class AtPlace:
    """A used thing a picture shows, with its field place, how sure what its product's places say
    is, and each name the agent that looked gave it there."""

    thing: UsedThing
    place: FieldPlace
    sureness: Sureness
    names: tuple[str, ...]

    def is_named(self, name: str) -> bool:
        """Whether the thing the agent named `name` in the picture is this one."""
        return name in self.names

    def asks(self, name: str) -> str:
        """How a page asks what the thing the agent named `name` was for, with the name it has at
        the place, where that is another."""
        other = picture_things.called(self.thing.name)
        known = f"as “{other}” " if other != name else ""
        where = picture_things.called(self.place.name)
        return f"What it was for, {known}at “{where}”"


def by_picture(
    places: Iterable[FieldPlace], sureness: Sureness
) -> Mapping[str, tuple[AtPlace, ...]]:
    """Each used thing a picture shows, by the picture's id, both in the order `places` name them
    in, and all those places say as sure as `sureness` tells."""
    names: dict[str, dict[str, AtPlace]] = {}
    for place in places:
        if place.set_aside is not None:
            continue
        for thing in place.in_use:
            for shown in thing.pictures.holds:
                at = names.setdefault(shown.picture, {})
                before = at[thing.id].names if thing.id in at else ()
                called = tuple(picture_things.called(each) for each in shown.things)
                at[thing.id] = AtPlace(thing, place, sureness, (*before, *called))
    return {picture: tuple(at.values()) for picture, at in names.items()}
