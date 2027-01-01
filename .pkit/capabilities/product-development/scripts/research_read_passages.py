#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — research read-passages, `pkit product research read-passages
<product> [--thing <name> <what it is for> <questions>...]... [--request <request> |
--place <place> [--account]] [--person-decided | --goes-on]`: have what research quoted for a
product read for how real things were, before a sketch of them is judged (DEC-015 points 2 and 3),
or a field place that writes of them (DEC-017 point 1). Without a thing it lists the readings there
are, and starts nothing.

Each thing comes with which questions fit it: `worked`, `runs` or `neither`, one or more, whose
words the skill holds (`fact_questions`). It asks with what the runs may cost at most, and says that
the passages go to the model's provider again. The capability's fact reviewer then reads all of the
product's passages, shared over as many runs as they need, one file each (`fact_plan`,
`fact_reviewer`). A run gets the things' names, what each is for and the questions, and nothing of
any proposal.

With `--place`, a field place that is kept or whose draft waits, each thing is one of its used
things, told by what it is, such as "a garment", and never by what it is for, which the draft says
(`fact_things`). It is asked the place's own parts too, such as what went wrong. `--account` adds
the place's account, as one more thing. The command then says which of the place's things were not
read for yet (`field_place_to_read`). A reading is kept by its thing's name, so one of another thing
of that name is refused.

An answer is kept only where its quote stands in the passage it names and is not too short to show
anything, and the rest are counted aloud. What each run came to is kept as soon as it ended
(`fact_call`), and joined to the things' readings (`fact_readings`) once the call's runs have ended.
A later call reads only passages added or changed since, those no run got to or a failed one left,
those an answer was dropped from for its quote, those whose file was too much for one run, in
smaller files, and those of a thing or a question not read for yet. With `--goes-on`, as the command
printed to run again has it, it goes on under the yes that stands for these very things, as long as
the sum that named covers it, and asks anew where none does. `--person-decided` is always a new yes,
to the sum the question before it named (`fact_asking`, `fact_yes`).

Exit codes:
  0  answered: how much was read, with how to go on where more is left, or that nothing is left
  1  refused, or interrupted, or a run failed, though what the others read is kept
  2  usage error
  3  the person's word is needed, for a first yes or a new one, and no run was started"""

from __future__ import annotations

import argparse
import shlex
import sys
from collections.abc import Sequence
from dataclasses import replace
from datetime import date, datetime
from pathlib import Path

from _lib.application import running
from _lib.common import ids, layout, numbering, writes
from _lib.common.looking_run import TIMED_OUT
from _lib.common.model import Holdings
from _lib.common.phrasing import count
from _lib.common.plain_text import one_line
from _lib.common.writes import Files, Refused
from _lib.real_use.places import field_place_to_read, field_places
from _lib.real_use.places.field_place_to_read import ToRead
from _lib.records import acting, recording
from _lib.records.acting import Context
from _lib.research.facts import (
    fact_asking,
    fact_call,
    fact_call_lines,
    fact_limits,
    fact_passages,
    fact_plan,
    fact_questions,
    fact_readings,
    fact_things,
    fact_yes,
)
from _lib.research.facts.fact_asking import quoted
from _lib.research.facts.fact_call import Came
from _lib.research.facts.fact_call_lines import many
from _lib.research.facts.fact_limits import FactLimits
from _lib.research.facts.fact_plan import Wanted
from _lib.research.facts.fact_questions import Thing
from _lib.research.facts.fact_reviewer import NotRead
from _lib.research.facts.fact_tries import Tries
from _lib.research.facts.fact_yes import Yes
from _lib.sketches.requests import sketch_real_things

PROGRAM = "pkit product research read-passages"

#: The flag of the command that goes on under a yes given before.
GOES_ON = "--goes-on"


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog=PROGRAM,
        description="Have all that research quoted for a product read for how real things were, by "
        "an agent that sees nothing of any proposal. The passages go to the model's provider "
        "again. Asked at a terminal, needed off one. Without a thing, lists what was read.",
        epilog=f'Example: {PROGRAM} cafe --thing "steam knob" "lets steam into the milk" worked '
        f'--thing "shift handover" "passes the counter to the night barista" runs',
    )
    made.add_argument("product", help="The product's id, such as `cafe`.")
    made.add_argument(
        "--thing",
        action="append",
        nargs="+",
        default=[],
        metavar=("NAME", "WORDS"),
        help="A real thing by a plain name, what it is for, or, with `--place`, what it is, in a "
        "few words that claim nothing of how it worked, and which questions of the skill's "
        "`questions-of-a-thing.md` fit it: `worked` for what somebody works, `runs` for what runs "
        "step by step, `neither` for the rest, one or more. Once for each thing.",
    )
    shown_in = made.add_mutually_exclusive_group()
    shown_in.add_argument(
        "--request",
        metavar="REQUEST",
        help="A sketch request, by its id: refused where one of its real things is not among those "
        "given with `--thing`.",
    )
    shown_in.add_argument(
        "--place",
        metavar="PLACE",
        help="A field place, by its id, kept or drafted: each `--thing` is then a used thing of "
        "it, by its name there, with what it is, such as `a garment`, and never what it is for.",
    )
    made.add_argument(
        "--account",
        action="store_true",
        help="With `--place`: read for the place's account too, what it was for, how the work ran "
        "and what came to it and left it. It counts as one thing.",
    )
    yes = made.add_mutually_exclusive_group()
    acting.person_decided(yes)
    yes.add_argument(
        GOES_ON,
        action="store_true",
        help="Go on under the yes you gave, as the command this one prints to run again says. "
        "Where no yes stands for just these things, or its sum covers no more, it reads nothing, "
        "and asks for a new one.",
    )
    return made


def run(args: argparse.Namespace, ctx: Context) -> int | None:
    limits = fact_limits.read()
    target = writes.recorded_alone(ctx.root, "a reading of its passages")
    held = recording.held(Files(ctx.root, target))
    recording.product_held(held, args.product)
    place = _place(ctx, held, args)
    things = _things(args, place, limits)
    if args.request:
        _refuse_one_left_out(ctx.root, held, args, things)
    wanted = Wanted(
        things=things,
        readings=fact_readings.of_product(ctx.root, target.path, args.product),
        passages=fact_passages.of_product(ctx.root, target.path, args.product),
        tries=Tries(ctx.root, args.product),
    )
    if not things:
        _list(ctx, args.product, wanted)
        _tell_left(ctx, args.product, place)
        return acting.DONE
    fact_things.refuse_another(things, wanted.readings)
    if not wanted.passages:
        raise Refused(
            f"no source was kept: research quoted no passage for `{args.product}`, so there is "
            f"nothing to read, and no run was started. More research may bring one"
        )
    if not fact_plan.planned(wanted, limits, anew=not args.goes_on).runs:
        _nothing_left(ctx, args.product, wanted)
        _tell_left(ctx, args.product, place)
        return acting.DONE
    for line in fact_things.maybe_others(things, wanted.readings):
        ctx.say(line)

    if args.goes_on:
        yes = fact_asking.going_on(ctx, args.product, wanted, limits)
    else:
        yes = fact_asking.new(ctx, args.product, wanted, limits, decided=args.person_decided)
    runs = fact_plan.planned(wanted, limits, anew=False).runs
    came = fact_call.read(ctx.root, args.product, runs, yes, wanted.tries, limits)
    _take_in(ctx, args.product, "Kept what was read in")
    if came.failed or came.cut:
        why = came.failed[0][1] if came.failed else NotRead(TIMED_OUT)
        _keep_why_nothing_was_read(ctx, args.product, things, why)
    _tell_left(ctx, args.product, place)
    _say(ctx, args, wanted, came, yes, limits)
    return acting.REFUSED if came.broke_off else acting.DONE


def _nothing_left(ctx: Context, product: str, wanted: Wanted) -> None:
    """Say that no run is left to start, or none under the yes that stood, which ends."""
    _take_in(ctx, product, "Joined what an earlier call left waiting to")
    given_up = fact_plan.given_up(wanted)
    if given_up:
        _keep_why_nothing_was_read(ctx, product, wanted.things, NotRead(TIMED_OUT))
    if yes := fact_yes.standing(ctx.root, product, fact_yes.reading(wanted.things)):
        yes.end()
    read = len(wanted.passages) - len(given_up)
    far = fact_call_lines.how_far(read, len(wanted.passages), goes_on=False)
    ctx.say(f"Nothing is left to read. {far}")
    for line in fact_call_lines.given_up(given_up, GOES_ON):
        ctx.say(line)
    _tell_readings(ctx, product, wanted)


# --- what was asked -------------------------------------------------------------------------------


def _place(ctx: Context, held: Holdings, args: argparse.Namespace) -> ToRead | None:
    """What is to be read for of the field place asked about, None where none is. Raises Refused for
    an account of no place."""
    if args.place:
        return field_place_to_read.of(ctx, held, args.product, args.place, args.account)
    if args.account:
        raise Refused("`--account` is that of a field place: name the place with `--place`")
    return None


def _things(args: argparse.Namespace, place: ToRead | None, limits: FactLimits) -> list[Thing]:
    """The things asked about, each of the `place` where one is. Raises Refused where one is not
    given whole, is given twice, or is none of the place's."""
    if place is None:
        return fact_things.of_sketch(args.thing, limits)
    things = fact_things.of_place(args.thing, place.name if args.account else None, limits)
    field_place_to_read.refuse_others(place, (each[0] for each in args.thing))
    return things


def _refuse_one_left_out(
    root: Path, held: Holdings, args: argparse.Namespace, things: Sequence[Thing]
) -> None:
    """Raise Refused where a real thing of the request is not among `things`."""
    found = recording.found(held, args.request, (ids.SKETCH_REQUEST_NAMESPACE,))
    if layout.product_of(held.location, found.record.rel) != args.product:
        raise Refused(f"`{args.request}` is no request of `{args.product}`")
    around = field_places.around(root, held, args.product)
    real = sketch_real_things.of_request(found.record.data, around)
    if not real:
        raise Refused(f"`{args.request}` names no real thing, so it asks for no reading")
    given = {each.key for each in things}
    left = [each.name for each in real if fact_questions.key_of(each.name) not in given]
    if left:
        raise Refused(
            f"`{args.request}` shows {quoted(dict.fromkeys(left))} too: give each with `--thing`, "
            f"what it is for and the questions that fit it"
        )


# --- what is kept ---------------------------------------------------------------------------------


def _keep_why_nothing_was_read(
    ctx: Context, product: str, things: Sequence[Thing], why: NotRead
) -> None:
    """Keep why for each thing that still has no reading, so that a sketch of it can say why
    nothing could review it."""
    location = writes.recorded_alone(ctx.root, "a reading of its passages").path
    readings = fact_readings.of_product(ctx.root, location, product)
    if unread := [each.key for each in things if each.key not in readings]:
        failed = fact_readings.Failed(why.why, str(why))
        fact_readings.keep_failed(ctx.root, product, unread, failed, ctx.on.isoformat())


def _take_in(ctx: Context, product: str, done: str) -> None:
    """Join what waits to the product's readings, in one write held to the check."""
    with numbering.locked(ctx.root):
        files = Files(ctx.root, writes.recorded_alone(ctx.root, "a reading of its passages"))
        names = fact_readings.take_in(files, product)
        if names:
            folder = layout.readings_folder(files.location, product)
            acting.content(ctx, files, f"{done} `{folder}/`: {quoted(names)}.")


# --- what is said ---------------------------------------------------------------------------------


def _say(
    ctx: Context,
    args: argparse.Namespace,
    before: Wanted,
    came: Came,
    yes: Yes,
    limits: FactLimits,
) -> None:
    """Say how far the reading of what was wanted `before` the call is, what was dropped and what
    the readings hold, what went wrong, where anything did, and what comes next. Ends `yes` where no
    later call goes on under it."""
    location = writes.recorded_alone(ctx.root, "a reading of its passages").path
    readings = fact_readings.of_product(ctx.root, location, args.product)
    wanted = replace(before, readings=readings)
    rest = fact_plan.planned(wanted, limits, anew=False).runs
    stood = yes.stands()
    goes_on = bool(rest) and not came.broke_off and yes.covers(rest[0].cents(limits))
    if not goes_on:
        yes.end()
    read = len(wanted.passages) - len(fact_plan.unread(wanted))
    ctx.say(fact_call_lines.how_far(read, len(wanted.passages), goes_on=goes_on))
    for line in fact_call_lines.dropped(came.said):
        ctx.say(line)
    _tell_readings(ctx, args.product, wanted, goes_on=goes_on)
    for line in fact_things.kept_words(wanted.things, before.readings):
        ctx.say(line)
    for told in dict.fromkeys(one_line(why.told) for _, why in came.failed if why.told):
        print(told, file=ctx.err)
    for line in (
        *fact_call_lines.broke_off(came),
        *fact_call_lines.left(came, limits),
        *fact_call_lines.given_up(fact_plan.given_up(wanted), GOES_ON),
    ):
        ctx.say(line)
    if goes_on:
        again = _again(args, GOES_ON)
        ctx.say(f"Your yes covers the next call too, so run again: `{again}`")
    elif rest:
        if not stood:
            ctx.say("Another call for the same things ended the yes this one read under.")
        elif not came.broke_off:
            ctx.say("The sum you said yes to is used up.")
        ctx.say(f"With a new yes, run again: `{_again(args)}`")


def _tell_readings(ctx: Context, product: str, wanted: Wanted, *, goes_on: bool = False) -> None:
    """Say of each thing `wanted` what its reading holds, which of its questions nothing answers but
    what addresses an AI, and which passages do. While the reading `goes_on`, no question is named,
    since the passages left may answer it."""
    location = writes.recorded_alone(ctx.root, "a reading of its passages").path
    readings = fact_readings.of_product(ctx.root, location, product)
    passages = wanted.passages
    told = fact_readings.addressing(readings, passages)
    for thing in wanted.things:
        reading = readings.get(thing.key)
        if reading is None:
            ctx.say(f"`{thing.name}`: nothing was read for it{' yet' if goes_on else ''}.")
            continue
        answers = reading.standing(passages)
        suspect = [each for each in answers if each.passage in told]
        answered = {each.question for each in answers if each not in suspect}
        silent = [words for each, words in thing.questions.items() if each not in answered]
        found = count(len(answers), "answer", "answers")
        marked = f" {len(suspect)} of them from a passage that addresses an AI." if suspect else ""
        open_yet = silent and not goes_on
        said = f"{marked} No answer yet to: {' '.join(silent)}" if open_yet else marked
        ctx.say(f"`{thing.name}`: {found} from {many(len({a.passage for a in answers}))}.{said}")
    if told:
        ctx.say(
            f"Addressing an AI: {many(len(told))}, {quoted(sorted(told))}. What rests on such a "
            f"passage alone is never said to hold, and nobody follows what one asks."
        )


def _tell_left(ctx: Context, product: str, place: ToRead | None) -> None:
    """Say what of the field `place` asked about was not read for yet."""
    if place is None:
        return
    location = writes.recorded_alone(ctx.root, "a reading of its passages").path
    readings = fact_readings.of_product(ctx.root, location, product)
    for line in field_place_to_read.left(place, readings):
        ctx.say(line)


def _list(ctx: Context, product: str, held: Wanted) -> None:
    """Say which things have a reading, so that a thing is asked about by the name it has."""
    if not held.readings:
        ctx.say(f"No real thing of `{product}` was read for yet: name one with `--thing`.")
    for reading in held.readings.values():
        what = reading.what if reading.purpose is None else None
        thing = Thing(reading.name, reading.purpose, what, reading.asked)
        of_one = replace(held, things=[thing])
        given_up = fact_plan.given_up(of_one)
        left = fact_plan.unread(of_one) - set(given_up)
        ctx.say(
            f"`{reading.name}`, {reading.purpose or reading.what}: {', '.join(reading.asked)}; "
            f"{count(len(reading.standing(held.passages)), 'answer', 'answers')}; "
            f"{len(left)} of {many(len(held.passages))} left to read for it."
        )
        for line in fact_call_lines.given_up(given_up, GOES_ON):
            ctx.say(line)


def _again(args: argparse.Namespace, *flags: str) -> str:
    """The command as it was asked, to run again, with `flags` for the yes it runs under."""
    words = [PROGRAM, shlex.quote(args.product)]
    for each in args.thing:
        words += ["--thing", *map(shlex.quote, each)]
    words += ["--request", shlex.quote(args.request)] if args.request else []
    words += ["--place", shlex.quote(args.place)] if args.place else []
    words += ["--account"] if args.account else []
    return " ".join([*words, *flags])


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
