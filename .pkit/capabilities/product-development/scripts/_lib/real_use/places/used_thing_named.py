"""The used thing a new record names by its id, which its product must hold, not set aside: a sketch
request that shows a real thing (product-development DEC-015 point 1), and a link that says what an
element takes after (DEC-016 point 1)."""

from __future__ import annotations

from collections.abc import Iterable

from _lib.common import ids
from _lib.common.writes import Refused
from _lib.real_use.places.field_places import FieldPlace, UsedThing


def in_use(
    places: Iterable[FieldPlace], product: str, used_id: str, where: str
) -> tuple[FieldPlace, UsedThing]:
    """The used thing `used_id` among the `places` of `product`, with its place. Raises Refused,
    saying `where` it is named, for one of another product, one no field place holds, and one set
    aside, or whose place is."""
    named = f"{where} names the used thing `{used_id}`"
    read = ids.read_used_thing(used_id)
    if read is not None and read.product != product:
        raise Refused(f"{named}, of the product `{read.product}`: name one of its own")
    there = [(place, thing) for place in places for thing in place.used_things]
    found = next(((place, thing) for place, thing in there if thing.id == used_id), None)
    if found is None:
        raise Refused(f"{named}, which no field place of `{product}` holds")
    aside = said_aside(*found)
    if aside is not None:
        raise Refused(f"{named}, {aside}")
    return found


def said_aside(place: FieldPlace, thing: UsedThing) -> str | None:
    """How prose says, after its name, that `thing`, a used thing of `place`, or that place is set
    aside, and what takes its place; None where neither is."""
    for what, aside in (
        ("which", thing.set_aside),
        (f"whose place `{place.id}`", place.set_aside),
    ):
        if aside is not None:
            instead = f": `{aside.replaced_by}` takes its place" if aside.replaced_by else ""
            return f"{what} is set aside{instead}"
    return None
