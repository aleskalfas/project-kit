#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — place set-aside, `pkit product place set-aside <id> --why
[--replaced-by <id>] [--judge [--again] | --findings] [--despite <finding> <why>]...
[--left-out <finding> <words>]... [--unreviewed] [--person-decided]`: set a field place, or one of
its used things, aside on the person's word, found wrong or double, with why and what takes its
place, where something does (product-development DEC-012 point 3): a state added after its states
before, with who set it aside and the moment. It stays, with all it says, its number is never given
again, and every reference to it resolves. A step that names a used thing set aside still does, at
whatever place, and so does a used thing that is made of it (DEC-014 point 3) and an element that
takes after it (DEC-016 point 1), and the product still leaves out on purpose what it did (DEC-020
point 3), and the command names each. It says too where the place waits to
be committed, as `place write` does.

A used thing that says something is judged first, for what the place then leaves out
(product-development DEC-017 points 1 and 3): the same command with `--judge` has an agent hold what
was read for it against the rest of the place, and sets nothing aside. The write then takes what
that found, and the person's whys, as `place write` does. Setting a whole place aside is not judged.

Refused for a place or a used thing the location does not hold, one set aside already, a used thing
of a place set aside, and a replacement of another kind or another product, the thing itself, one
the product does not hold, or one set aside too; and for what is to be judged and was not, or is no
more what was judged. The person's word: asked at a terminal, needed off one.

Exit codes:
  0  set aside, or judged
  1  refused, or something has no review, with why, or is left for a later call
  2  usage error
  3  the person's word is needed, and nothing was done"""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from _lib.application import running
from _lib.common import ids
from _lib.common.model import Record
from _lib.common.reading import as_list
from _lib.common.writes import Refused
from _lib.real_use.origins import origin_lines, origins
from _lib.real_use.places import (
    field_place_commits,
    field_place_namers,
    field_place_waiting,
    field_places,
)
from _lib.real_use.places.field_places import FieldPlace, UsedThing
from _lib.real_use.places.review import (
    place_commands,
    place_judge_told,
    place_review_flags,
    place_scope,
    place_taken,
)
from _lib.real_use.places.review.place_commands import Commands
from _lib.real_use.places.review.place_subjects import Scope
from _lib.real_use.places.review.place_waiting import Which
from _lib.real_use.takes_after import takes_after, takes_after_lines
from _lib.records import acting, kinds, recording
from _lib.records.acting import Context
from _lib.records.recording import Acted
from _lib.records.shaping import shaping, shaping_writes
from _lib.records.shaping.shaping_writes import quoted
from _lib.research.facts import fact_limits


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
    made.add_argument(
        place_commands.JUDGE,
        action="store_true",
        help="For a used thing that says something: set nothing aside, and have an agent judge "
        "what the place then leaves out, by what was read for it. Prints what was found. Then give "
        "the same command without it. It costs a run of an agent or more. "
        f"{fact_limits.time_told(fact_limits.read().place_judging)}",
    )
    place_review_flags.judging(made)
    place_review_flags.answering(made)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> int | None:
    why = kinds.WHY.given(args)["why"]
    used = ids.read_used_thing(args.id)
    place_id = used.place if used is not None else str(args.id)
    with recording.acting_on(ctx.root, place_id, ids.FIELD_PLACE_NAMESPACE) as acted:
        change = _change(ctx, acted, args, why)
        if not (args.judge or args.findings):
            place_review_flags.refuse_again_alone(args)
            _set_aside(ctx, acted, args, why, change)
            return None
    return _judged(ctx, acted, args, why, change)


@dataclass(frozen=True)
class _Change:
    """The place `before` and `after` the setting aside, the thing set aside, None for the whole
    place, and the place's file as it would stand."""

    before: FieldPlace
    after: FieldPlace
    thing: UsedThing | None
    data: dict[str, Any]


def _change(ctx: Context, acted: Acted, args: argparse.Namespace, why: str) -> _Change:
    """What the command sets aside. Raises Refused for what is set aside already, and for what
    cannot take its place."""
    used = ids.read_used_thing(args.id)
    place = field_places.read(ctx.root, acted.held, acted.record)
    thing = _thing(place, used.number) if used is not None else None
    _in_use(place, thing)
    instead = _instead(ctx, acted, thing, args.replaced_by)
    entry = {shaping.STATE: field_places.SET_ASIDE, **instead, shaping.WHY: why}
    data = _with_state(ctx, acted, thing, entry)
    after = field_places.read(ctx.root, acted.held, Record(acted.record.rel, data))
    return _Change(place, after, thing, data)


# --- judged ---------------------------------------------------------------------------------------


def _scope(ctx: Context, acted: Acted, change: _Change) -> Scope:
    """What of the place is judged for what it then leaves out: nothing where it is set aside
    whole, since it is then shown nowhere."""
    return place_scope.of_change(ctx.root, acted.held, acted.product, change.before, change.after)


def _which(change: _Change) -> Which:
    number = change.thing.number if change.thing is not None else None
    return Which(change.after.id, sets_aside=number)


def _commands(args: argparse.Namespace, why: str) -> Commands:
    return place_commands.of_setting_aside(str(args.id), why, args.replaced_by)


def _judged(ctx: Context, acted: Acted, args: argparse.Namespace, why: str, change: _Change) -> int:
    """Have what the setting aside leaves out judged, or list all that was found; the exit code."""
    scope, which, commands = _scope(ctx, acted, change), _which(change), _commands(args, why)
    if not scope.subjects:
        raise Refused(
            f"nothing of this is judged: a place set aside whole is shown nowhere, and a thing "
            f"that says nothing leaves nothing out. Leave `{place_commands.JUDGE}` out"
        )
    if args.findings:
        return place_judge_told.tell_all(ctx, acted.held, scope, which, commands)
    return place_judge_told.judge(
        ctx,
        acted.held,
        scope,
        which,
        commands,
        draft="",
        decided=args.person_decided,
        again=args.again,
    )


# --- set aside ------------------------------------------------------------------------------------


def _set_aside(
    ctx: Context, acted: Acted, args: argparse.Namespace, why: str, change: _Change
) -> None:
    """Write the setting aside, with its review where it has one, on the person's word."""
    place, thing, which = change.before, change.thing, _which(change)
    what = "used thing" if thing is not None else "field place"
    taken = place_taken.taken(
        ctx,
        acted.held,
        _scope(ctx, acted, change),
        which,
        place,
        change.data,
        place_review_flags.given(args),
        draft="",
        commands=_commands(args, why),
    )
    acted.files.put(acted.record.rel, taken.data)
    place_taken.put(acted.files, acted.record.rel, taken.review, which)
    waits = [
        *field_place_waiting.lines(acted.held, acted.product, change.after),
        *field_place_commits.lines(ctx.root, acted.held, acted.product, change.after),
    ]
    name = thing.name if thing is not None else place.name
    by = f", replaced by `{args.replaced_by}`" if args.replaced_by else ""
    places = field_places.of_product(ctx.root, acted.held, acted.product)
    links = takes_after.of_product(ctx.root, acted.held, acted.product)
    gone = {thing.id} if thing is not None else {each.id for each in place.in_use}
    naming = [
        *field_place_namers.lines(places, place, thing),
        *takes_after_lines.still(links, gone),
        *origin_lines.still(origins.kept(ctx.root, acted.held, acted.product), gone),
    ]
    still = "".join(f" {each}" for each in naming)
    told = "".join(f"{line}\n" for line in taken.told)
    acting.act(
        ctx,
        acted.files,
        f"Set the {what} `{args.id}` aside: `{acted.record.rel}`.{still}",
        question=f"{told}Set the {what} `{args.id}`, {quoted(name)}, aside{by}, because "
        f"{quoted(why)}?{still}",
        decided=args.person_decided,
    )
    place_taken.ended(ctx, acted.product, which)
    for line in waits:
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


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
