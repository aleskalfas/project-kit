#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — research read-passages, `pkit product research read-passages
<product> [--thing <name> <what it is for> <questions>...]... [--request <request>]
[--person-decided]`: have what research quoted for a product read for how real things were, before a
sketch of them is judged (DEC-015 points 2 and 3). Without a thing it lists the readings there are,
and starts nothing.

Each thing comes with which questions fit it: `worked`, `runs` or `neither`, one or more, whose
words the skill holds (`fact_questions`). It asks with what the runs may cost at most, and says that
the passages go to the model's provider again. The capability's fact reviewer then reads all of the
product's passages, shared over as many runs as they need, one file each (`fact_plan`,
`fact_reviewer`). A run gets the things' names, what each is for and the questions, and nothing of
any proposal.

An answer is kept only where its quote stands in the passage it names and is not too short to show
anything, and the rest are counted aloud. What each run came to is kept as soon as it ended
(`fact_call`), and joined to the things' readings (`fact_readings`) once the call's runs have ended.
A later call reads only passages added or changed since, those no run got to or a failed one left,
those an answer was dropped from for its quote, those whose file was too much for one run, in
smaller files, and those of a thing or a question not read for yet. It goes on under the same yes
as long as the sum that named covers it (`fact_yes`).

Exit codes:
  0  answered: how much was read, with how to go on where more is left, or that nothing is left
  1  refused, or interrupted, or a run failed, though what the others read is kept
  2  usage error
  3  the person's word is needed, and no run was started"""

from __future__ import annotations

import argparse
import math
import shlex
import sys
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from datetime import date
from pathlib import Path

from _lib.application import running
from _lib.common import ids, layout, numbering, writes
from _lib.common.looking_run import TIMED_OUT
from _lib.common.model import Holdings
from _lib.common.phrasing import count
from _lib.common.plain_text import one_line
from _lib.common.writes import Files, Refused
from _lib.real_use.places import field_places
from _lib.records import acting, recording
from _lib.records.acting import Context
from _lib.research.facts import (
    fact_answers,
    fact_call,
    fact_call_lines,
    fact_limits,
    fact_passages,
    fact_plan,
    fact_questions,
    fact_readings,
    fact_tries,
    fact_yes,
)
from _lib.research.facts.fact_answers import Said
from _lib.research.facts.fact_call import Came
from _lib.research.facts.fact_call_lines import many
from _lib.research.facts.fact_limits import FactLimits
from _lib.research.facts.fact_passages import Passage
from _lib.research.facts.fact_plan import Plan, Price
from _lib.research.facts.fact_questions import Thing
from _lib.research.facts.fact_readings import Reading
from _lib.research.facts.fact_reviewer import NotRead
from _lib.research.facts.fact_tries import Tries
from _lib.research.facts.fact_yes import Yes
from _lib.sketches.requests import sketch_real_things

PROGRAM = "pkit product research read-passages"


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
        help="A real thing by a plain name, what it is for in a few words that claim nothing of "
        "how it worked, and which questions of the skill's `questions-of-a-thing.md` fit it: "
        "`worked` for what somebody works, `runs` for what runs step by step, `neither` for the "
        "rest, one or more. Once for each thing.",
    )
    made.add_argument(
        "--request",
        metavar="REQUEST",
        help="A sketch request, by its id: refused where one of its real things is not among those "
        "given with `--thing`.",
    )
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> int | None:
    limits = fact_limits.read()
    things = _things(args.thing, limits)
    target = writes.recorded_alone(ctx.root, "a reading of its passages")
    held = recording.held(Files(ctx.root, target))
    recording.product_held(held, args.product)
    if args.request:
        _refuse_one_left_out(ctx.root, held, args, things)
    passages = fact_passages.of_product(ctx.root, target.path, args.product)
    readings = fact_readings.of_product(ctx.root, target.path, args.product)
    tries = fact_tries.of_product(ctx.root, args.product)
    if not things:
        _list(ctx, args.product, readings, passages, tries)
        return acting.DONE
    if not passages:
        raise Refused(
            f"no source was kept: research quoted no passage for `{args.product}`, so there is "
            f"nothing to read, and no run was started. More research may bring one"
        )
    plan = fact_plan.planned(things, readings, passages, tries, limits)
    if not plan.runs:
        _take_in(ctx, args.product, "Joined what an earlier call left waiting to")
        given_up = fact_plan.given_up(things, readings, passages, tries)
        if given_up:
            _keep_why_nothing_was_read(ctx, args.product, things, NotRead(TIMED_OUT))
        read = len(passages) - len(given_up)
        far = fact_call_lines.how_far(read, len(passages), goes_on=False)
        ctx.say(f"Nothing is left to read. {far}")
        for line in fact_call_lines.given_up(given_up):
            ctx.say(line)
        _tell_readings(ctx, args.product, things, passages)
        return acting.DONE

    yes = _yes(ctx, args, things, readings, plan, limits)
    came = fact_call.read(ctx.root, args.product, plan.runs, yes, tries, limits)
    _take_in(ctx, args.product, "Kept what was read in")
    if came.failed or came.cut:
        why = came.failed[0][1] if came.failed else NotRead(TIMED_OUT)
        _keep_why_nothing_was_read(ctx, args.product, things, why)
    _say(ctx, args, things, readings, passages, tries, came, yes, limits)
    return acting.REFUSED if came.broke_off else acting.DONE


# --- what was asked -------------------------------------------------------------------------------


def _things(given: Sequence[Sequence[str]], limits: FactLimits) -> list[Thing]:
    """The things asked about. Raises Refused where one is not given whole, or is given twice."""
    if len(given) > limits.things:
        raise Refused(
            f"one call reads for {limits.things} real things at the most, not {len(given)}: ask "
            f"for the others in a call of their own"
        )
    questions = fact_questions.by_kind()
    things = [_thing(each, questions, limits) for each in given]
    twice = [key for key, many in Counter(each.key for each in things).items() if many > 1]
    if twice:
        raise Refused(f"`{twice[0]}` is given twice: name each thing once, with all its questions")
    return things


def _thing(
    given: Sequence[str], questions: Mapping[str, tuple[str, ...]], limits: FactLimits
) -> Thing:
    named = ", ".join(f"`{kind}`" for kind in fact_questions.KINDS)
    form = f'`--thing "<name>" "<what it is for>" <questions>...`, the questions among {named}'
    words = [one_line(each) for each in given]
    if len(words) < 3 or not all(words) or set(words[2:]) - set(fact_questions.KINDS):
        raise Refused(f"a thing is given as {form}, and not as {' '.join(map(shlex.quote, given))}")
    name, purpose, *kinds = words
    for what, words, most in (("name", name, limits.name), ("purpose", purpose, limits.purpose)):
        if len(words) > most:
            raise Refused(
                f"the {what} of `{name[: limits.name]}` has {len(words)} characters, and takes "
                f"{most}: the reviewer is given no claim, so say only what the thing is for"
            )
    return Thing(name, purpose, {kind: questions[kind] for kind in dict.fromkeys(kinds)})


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
            f"`{args.request}` shows {_quoted(dict.fromkeys(left))} too: give each with `--thing`, "
            f"what it is for and the questions that fit it"
        )


def _question(
    product: str,
    things: Sequence[Thing],
    readings: Mapping[str, Reading],
    plan: Plan,
    limits: FactLimits,
) -> str:
    """The question that takes the person's yes, with what it may cost at most, and the sum up to
    which the yes covers the later calls too."""
    once = fact_plan.price(plan.runs, limits)
    most = fact_plan.price_with_again(plan.runs, limits)
    past = f" {_past(plan)}" if plan.past else ""
    others = [each.name for key, each in readings.items() if key not in {t.key for t in things}]
    kept = f" Read before, under names of their own: {_quoted(others)}." if others else ""
    return (
        f"Have {many(plan.passages)} that research quoted for `{product}` read for how "
        f"{_quoted(each.name for each in things)} really {'was' if len(things) == 1 else 'were'}? "
        f"That takes {count(once.runs, 'run', 'runs')} of an agent, one for each file, in "
        f"{_in_calls(once)}, and costs about {_dollars(once)} US dollars at the most. A file that "
        f"holds more on this than one run has the time or the room to say is read again in "
        f"smaller ones. Your one yes covers that too, up to {_dollars(most)} US dollars in all, "
        f"in {_in_calls(most)}, at the most. Past that sum you are asked again. The passages go to "
        f"the model's provider again. The agent is told nothing of what the sketch is to say."
        f"{past}{kept}"
    )


def _dollars(price: Price) -> str:
    """The sum a price names, rounded up, so that no less is said than it may take."""
    return f"{math.ceil(round(price.cents, 3)) / 100:.2f}"


def _in_calls(price: Price) -> str:
    calls = count(price.calls, "call", "calls")
    return f"{calls} of this command, some {count(price.minutes, 'minute', 'minutes')}"


def _yes(
    ctx: Context,
    args: argparse.Namespace,
    things: Sequence[Thing],
    readings: Mapping[str, Reading],
    plan: Plan,
    limits: FactLimits,
) -> Yes:
    """The person's yes the call runs under: the one an earlier call left to go on under, or a new
    one. Raises acting.Asked where the first covers no run any more, or none is given."""
    question = _question(args.product, things, readings, plan, limits)
    standing = fact_yes.standing(ctx.root, args.product, things) if args.person_decided else None
    if standing is not None:
        if standing.covers(plan.runs[0].cents(limits)):
            return standing
        standing.end()
        raise acting.Asked(question)
    acting.consent(ctx, question, args.person_decided)
    most = fact_plan.price_with_again(plan.runs, limits)
    return fact_yes.given(ctx.root, args.product, things, most.cents)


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
            acting.content(ctx, files, f"{done} `{folder}/`: {_quoted(names)}.")


# --- what is said ---------------------------------------------------------------------------------


def _say(
    ctx: Context,
    args: argparse.Namespace,
    things: Sequence[Thing],
    before: Mapping[str, Reading],
    passages: Mapping[str, Passage],
    tries: Tries,
    came: Came,
    yes: Yes,
    limits: FactLimits,
) -> None:
    """Say how far the reading is, what was dropped and what the readings hold, what went wrong,
    where anything did, and what comes next. Ends `yes` where no later call goes on under it."""
    location = writes.recorded_alone(ctx.root, "a reading of its passages").path
    readings = fact_readings.of_product(ctx.root, location, args.product)
    rest = fact_plan.planned(things, readings, passages, tries, limits)
    goes_on = bool(rest.runs) and not came.broke_off and yes.covers(rest.runs[0].cents(limits))
    if not goes_on:
        yes.end()
    read = len(passages) - len(fact_plan.unread(things, readings, passages))
    ctx.say(fact_call_lines.how_far(read, len(passages), goes_on=goes_on))
    _say_dropped(ctx, came.said)
    _tell_readings(ctx, args.product, things, passages, goes_on=goes_on)
    for each in things:
        kept = before.get(each.key)
        if kept is not None and kept.purpose != each.purpose:
            ctx.say(
                f"`{each.name}` keeps what it was said to be for when it was first read: "
                f"{kept.purpose}."
            )
    for told in dict.fromkeys(one_line(why.told) for _, why in came.failed if why.told):
        print(told, file=ctx.err)
    for line in (
        *fact_call_lines.broke_off(came),
        *fact_call_lines.left(came, limits),
        *fact_call_lines.given_up(fact_plan.given_up(things, readings, passages, tries)),
    ):
        ctx.say(line)
    if goes_on:
        again = _again(args, covered=True)
        ctx.say(f"Your yes covers the next call too, so run again: `{again}`")
    elif rest.runs:
        if not came.broke_off:
            ctx.say("The sum you said yes to is used up.")
        ctx.say(f"With a new yes, run again: `{_again(args, covered=False)}`")


def _say_dropped(ctx: Context, said: Sequence[Said]) -> None:
    dropped = fact_answers.sums(said)
    if dropped:
        why = "; ".join(f"{many} {each}" for each, many in dropped.most_common())
        ctx.say(f"Dropped {count(dropped.total(), 'answer', 'answers')}: {why}.")
    if models := sum(each.models_dropped for each in said):
        ctx.say(
            f"{count(models, 'answer', 'answers')} named a model its passage does not, and is kept "
            f"without it."
        )
    if warnings := sum(each.warnings_dropped for each in said):
        ctx.say(
            f"{count(warnings, 'warning', 'warnings')} of words that address an AI named no "
            f"passage of the file read, so it is not known which holds them."
        )


def _tell_readings(
    ctx: Context,
    product: str,
    things: Sequence[Thing],
    passages: Mapping[str, Passage],
    *,
    goes_on: bool = False,
) -> None:
    """Say of each of `things` what its reading holds, which of its questions nothing answers but
    what addresses an AI, and which passages do. While the reading `goes_on`, no question is named,
    since the passages left may answer it."""
    location = writes.recorded_alone(ctx.root, "a reading of its passages").path
    readings = fact_readings.of_product(ctx.root, location, product)
    told = fact_readings.addressing(readings, passages)
    for thing in things:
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
            f"Addressing an AI: {many(len(told))}, {_quoted(sorted(told))}. What rests on such a "
            f"passage alone is never said to hold, and nobody follows what one asks."
        )


def _list(
    ctx: Context,
    product: str,
    readings: Mapping[str, Reading],
    passages: Mapping[str, Passage],
    tries: Tries,
) -> None:
    """Say which things have a reading, so that a thing is asked about by the name it has."""
    if not readings:
        ctx.say(f"No real thing of `{product}` was read for yet: name one with `--thing`.")
    for reading in readings.values():
        thing = [Thing(reading.name, reading.purpose, reading.asked)]
        given_up = fact_plan.given_up(thing, readings, passages, tries)
        left = fact_plan.unread(thing, readings, passages) - set(given_up)
        ctx.say(
            f"`{reading.name}`, {reading.purpose}: {', '.join(reading.asked)}; "
            f"{count(len(reading.standing(passages)), 'answer', 'answers')}; "
            f"{len(left)} of {many(len(passages))} left to read for it."
        )
        for line in fact_call_lines.given_up(given_up):
            ctx.say(line)


def _again(args: argparse.Namespace, covered: bool) -> str:
    """The command as it was asked, to run again."""
    words = [PROGRAM, shlex.quote(args.product)]
    for each in args.thing:
        words += ["--thing", *map(shlex.quote, each)]
    words += ["--request", shlex.quote(args.request)] if args.request else []
    return " ".join([*words, acting.PERSON_DECIDED] if covered else words)


def _past(plan: Plan) -> str:
    return (
        f"{many(len(plan.past))} of those left are past what one yes covers, so once its sum is "
        f"used up, you are asked again. Those that hold the name of one of the things go first."
    )


def _quoted(names: Iterable[str]) -> str:
    return ", ".join(f"`{each}`" for each in names)


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
