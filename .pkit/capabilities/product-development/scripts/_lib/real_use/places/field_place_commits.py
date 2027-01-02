"""What a field place names that another file of its product holds: a model of its product's list,
or a used thing or a place in another file. The commands that write a place say where such a file is
not committed yet, since the place then waits with it (product-development DEC-014 point 5; DEC-012
point 3)."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from pathlib import Path

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.plain_text import one_line
from _lib.real_use.places import field_places, uncommitted
from _lib.real_use.places.field_places import FieldPlace


def lines(
    root: Path, held: Holdings, product: str, place: FieldPlace, beside: Sequence[str] = ()
) -> list[str]:
    """What to say of the files that `place`, a field place of `product`, goes into one commit with,
    those written `beside` it among them. Raises Refused where git does not say what is
    committed."""
    return uncommitted.lines(root, place.rel, _named(root, held, product, place), beside)


def _named(
    root: Path, held: Holdings, product: str, place: FieldPlace
) -> dict[str, dict[str, str]]:
    """What `place` names that another file holds: by that file, each id with its name."""
    named: dict[str, dict[str, str]] = {}
    around = field_places.around(root, held, product)
    models = around.models
    if models.rel is not None:
        found = named.setdefault(models.rel, {})
        for each in place.models_named(place.used_things):
            own = models.by_id.get(each.id)
            found[each.id] = one_line(own.name) if own is not None else each.id
    places = held.of_kind(ids.FIELD_PLACE_NAMESPACE)
    for each in _used_things(place):
        used = ids.read_used_thing(each)
        if used is not None and used.place != place.id and used.place in places:
            found = named.setdefault(places[used.place].rel, {})
            found[each] = one_line(around.things.get(each) or each)
    instead = place.set_aside.replaced_by if place.set_aside is not None else None
    if instead in places:
        name = places[instead].data.get(field_places.NAME)
        named.setdefault(places[instead].rel, {})[instead] = one_line(str(name or instead))
    return named


def _used_things(place: FieldPlace) -> Iterator[str]:
    """The id of each used thing a step or a statement names, one is made of, or takes the place of
    another."""
    for step in place.account.steps.holds:
        yield from (each.id for each in step.used_things)
    for said in place.statements:
        yield from (each.id for each in said.used_things)
    for thing in place.used_things:
        yield from (each.id for each in thing.pieces)
        if thing.set_aside is not None and thing.set_aside.replaced_by is not None:
            yield thing.set_aside.replaced_by
