#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — place set-aside, `pkit product place set-aside <id> --why
[--replaced-by <id>] [--person-decided]`: set a field place, or one of its used things, aside on the
person's word, found wrong or double, with why and what takes its place, where something does
(product-development DEC-012 point 3): a state added after its states before, with who set it aside
and the moment. It stays, with all it says, its number is never given again, and every reference to
it resolves. A step that names a used thing set aside still does, and the command names each.

Refused for a place or a used thing the location does not hold, one set aside already, a used thing
of a place set aside, and a replacement of another kind or another product, the thing itself, one
the product does not hold, or one set aside too. The person's word: asked at a terminal, needed off
one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime
from typing import Any

from _lib import (
    acting,
    field_place_waiting,
    field_places,
    ids,
    kinds,
    recording,
    shaping,
    shaping_writes,
)
from _lib.acting import Context
from _lib.field_places import FieldPlace, UsedThing
from _lib.reading import as_list
from _lib.recording import Acted
from _lib.shaping_writes import quoted
from _lib.writes import Refused


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product place set-aside",
        description="Set a field place, or one of its used things, aside, found wrong or double, "
        "with why and what takes its place. It stays, with all it says. Asked at a terminal, "
        "needed off one.",
        epilog="Example: pkit product place set-aside cafe--fp-001-baristas-side--ut-004 --why "
        "'It is the brewing lever' --replaced-by cafe--fp-001-baristas-side--ut-001",
    )
    made.add_argument(
        "id",
        help="The field place's id, such as `cafe--fp-001-baristas-side`, or a used thing's, such "
        "as `cafe--fp-001-baristas-side--ut-004`.",
    )
    kinds.WHY.add_flags(made, required=True)
    made.add_argument(
        "--replaced-by",
        metavar="ID",
        help="What takes its place, by its id: a field place of the product for a place, and a "
        "used thing of the product, at this place or another, for a used thing.",
    )
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    used = ids.read_used_thing(args.id)
    place_id = used.place if used is not None else str(args.id)
    with recording.acting_on(ctx.root, place_id, ids.FIELD_PLACE_NAMESPACE) as acted:
        place = field_places.read(ctx.root, acted.held, acted.record)
        thing = _thing(place, used.number) if used is not None else None
        what = "used thing" if thing is not None else "field place"
        _in_use(place, thing)
        instead = _instead(ctx, acted, thing, args.replaced_by)
        entry = {shaping.STATE: field_places.SET_ASIDE, **instead, shaping.WHY: why}
        acted.files.put(acted.record.rel, _with_state(ctx, acted, thing, entry))
        name = thing.name if thing is not None else place.name
        by = f", replaced by `{args.replaced_by}`" if args.replaced_by else ""
        still = _still_named(place, thing)
        acting.act(
            ctx,
            acted.files,
            f"Set the {what} `{args.id}` aside: `{acted.record.rel}`.{still}",
            question=f"Set the {what} `{args.id}`, {quoted(name)}, aside{by}, because "
            f"{quoted(why)}?{still}",
            decided=args.person_decided,
        )
        for line in field_place_waiting.lines(acted.held, acted.product, place):
            ctx.say(line)


def _thing(place: FieldPlace, number: int) -> UsedThing:
    """The used thing `number` of `place`. Raises Refused where it holds none."""
    found = next((each for each in place.used_things if each.number == number), None)
    if found is None:
        raise Refused(f"the field place `{place.id}` holds no used thing {number}")
    return found


def _in_use(place: FieldPlace, thing: UsedThing | None) -> None:
    if place.set_aside is not None:
        raise Refused(f"the field place `{place.id}` is set aside already")
    if thing is not None and thing.set_aside is not None:
        raise Refused(f"the used thing `{thing.id}` is set aside already")


def _instead(
    ctx: Context, acted: Acted, thing: UsedThing | None, given: str | None
) -> dict[str, str]:
    """What takes the place of the place acted on, or of its used thing `thing`, as the state keeps
    it, by the id `given`; nothing where none is given."""
    if given is None:
        return {}
    used = ids.read_used_thing(given)
    if (used is None) != (thing is None):
        kind = "a used thing" if thing is not None else "a field place"
        raise Refused(f"`{given}` is not {kind}'s id, and only {kind} takes the place of another")
    if given == (thing.id if thing is not None else acted.id):
        raise Refused(f"`{given}` cannot take its own place")
    place_id = used.place if used is not None else given
    named = ids.named(place_id)
    if named is not None and named.product != acted.product:
        raise Refused(
            f"`{given}` belongs to the product `{named.product}`, and a product's records name "
            f"only its own"
        )
    record = recording.found(acted.held, place_id, [ids.FIELD_PLACE_NAMESPACE]).record
    other = field_places.read(ctx.root, acted.held, record)
    instead = _thing(other, used.number) if used is not None else None
    if other.set_aside is not None or (instead is not None and instead.set_aside is not None):
        raise Refused(f"`{given}` is set aside too, so it takes no other's place")
    token = given if instead is not None else ids.reference(ids.FIELD_PLACE_NAMESPACE, given)
    return {field_places.REPLACED_BY: token}


def _with_state(
    ctx: Context, acted: Acted, thing: UsedThing | None, entry: dict[str, Any]
) -> dict[str, Any]:
    """The place acted on with the state `entry` added to it, or to its used thing `thing`."""
    data = acted.record.data
    if thing is None:
        return shaping_writes.with_entry(ctx, data, field_places.STATES, entry)
    things = [
        shaping_writes.with_entry(ctx, each, field_places.STATES, entry)
        if each.get(field_places.NUMBER) == thing.number
        else each
        for each in as_list(data.get(field_places.USED_THINGS))
    ]
    return {**data, field_places.USED_THINGS: things}


def _still_named(place: FieldPlace, thing: UsedThing | None) -> str:
    """The steps of `place` that name `thing`, after a space, none where none does."""
    if thing is None:
        return ""
    steps = [
        str(order)
        for order, step in enumerate(place.account.steps.holds, 1)
        if thing.id in {each.id for each in step.used_things}
    ]
    if not steps:
        return ""
    named = f"Step {steps[0]}" if len(steps) == 1 else f"Steps {', '.join(steps)}"
    return (
        f" {named} of how the work ran there still name{'s' if len(steps) == 1 else ''} it, until "
        f"you write the steps anew."
    )


def main() -> int:
    return acting.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
