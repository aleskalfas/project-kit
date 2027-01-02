"""What still names a used thing once it, or its place, is set aside (product-development DEC-014
point 3): each step of how the work ran, at whatever place of the product, each used thing that is
made of it, and each whose statement of what it acted on, or of what showed its effect, names it,
until the person writes them anew. What is itself set aside is not named, since
nothing more is written of it."""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping

from _lib.common.plain_text import one_line
from _lib.real_use.places import field_places
from _lib.real_use.places.field_places import FieldPlace, UsedThing


def lines(places: Iterable[FieldPlace], place: FieldPlace, thing: UsedThing | None) -> list[str]:
    """A sentence for each place whose steps still name `thing`, a used thing of `place`, and for
    each used thing still made of it, or said to have acted on it or shown its effect by it, among
    `places`, the product's; or, where `thing` is None and the whole place is set aside, for those
    that name one of its own."""
    gone = (
        {thing.id: "it"}
        if thing is not None
        else {each.id: one_line(each.name) for each in place.in_use}
    )
    told: list[str] = []
    for each in places:
        if each.set_aside is not None or (thing is None and each.id == place.id):
            continue
        here = "there" if each.id == place.id else f"at {one_line(each.name)} (`{each.id}`)"
        told += [*_steps(each, gone, here), *_made_of(each, gone), *_named(each, gone)]
    return told


def _steps(place: FieldPlace, gone: Mapping[str, str], here: str) -> Iterator[str]:
    """The sentence for the steps of `place`, `here`, that name any of `gone`, each by what it is
    called."""
    named = {
        order: found
        for order, step in enumerate(place.account.steps.holds, 1)
        if (found := [gone[each.id] for each in step.used_things if each.id in gone])
    }
    if not named:
        return
    one = len(named) == 1
    steps = f"Step{'' if one else 's'} {', '.join(map(str, named))}"
    what = ", ".join(dict.fromkeys(each for found in named.values() for each in found))
    yield (
        f"{steps} of how the work ran {here} still name{'s' if one else ''} {what}, until you "
        f"write the steps anew."
    )


def _made_of(place: FieldPlace, gone: Mapping[str, str]) -> Iterator[str]:
    """The sentence for each used thing of `place` that is made of any of `gone`."""
    for each in place.in_use:
        found = [gone[piece.id] for piece in each.pieces if piece.id in gone]
        if found:
            yield (
                f"{one_line(each.name)} (`{each.id}`) is still made of {', '.join(found)}, until "
                f"you write its pieces anew."
            )


def _named(place: FieldPlace, gone: Mapping[str, str]) -> Iterator[str]:
    """The sentence for each part of a used thing of `place` a statement of which names any of
    `gone`."""
    for each in place.in_use:
        for key in field_places.NAMING_PARTS:
            used = [one.id for said in each.parts[key].holds for one in said.used_things]
            if found := [gone[one] for one in dict.fromkeys(used) if one in gone]:
                yield (
                    f"{one_line(each.name)} (`{each.id}`) still names {', '.join(found)} under "
                    f"{field_places.SAID[key]}, until you write that anew."
                )
