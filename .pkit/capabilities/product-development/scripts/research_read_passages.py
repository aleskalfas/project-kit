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
product's passages, shared over as many runs as they need, one file each (`fact_reviewer`). A run
gets the things' names, what each is for and the questions, and nothing of any proposal.

An answer is kept only where its quote stands in the passage it names and is not too short to show
anything, and the rest are counted aloud. What each run came to is kept as soon as it ended, and
joined to the things' readings (`fact_readings`) once the call's runs have ended. A later call reads
only passages added or changed since, those a cut or a failed run left, those an answer was dropped
from for its quote, those of a run that gave as many answers as one may, in smaller files, and those
of a thing or a question not read for yet.

Exit codes:
  0  answered: what was read, and what the time left for the next call, or that nothing was left
  1  refused, or interrupted, or a run failed, though what the others read is kept
  2  usage error
  3  the person's word is needed, and no run was started"""

from __future__ import annotations

import argparse
import math
import shlex
import sys
import time
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from _lib.application import running
from _lib.common import ids, layout, numbering, writes
from _lib.common.looking_run import NO_TIME
from _lib.common.model import Holdings
from _lib.common.phrasing import count
from _lib.common.plain_text import one_line
from _lib.common.writes import Files, Refused
from _lib.real_use.places import field_places
from _lib.records import acting, recording
from _lib.records.acting import Context
from _lib.research.facts import (
    fact_answers,
    fact_limits,
    fact_passages,
    fact_questions,
    fact_readings,
    fact_reviewer,
)
from _lib.research.facts.fact_answers import Said
from _lib.research.facts.fact_limits import FactLimits
from _lib.research.facts.fact_passages import Passage
from _lib.research.facts.fact_questions import Thing
from _lib.research.facts.fact_readings import Reading
from _lib.research.facts.fact_reviewer import Asked, NotRead, Plan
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


@dataclass
class Came:
    """What the runs of one call came to."""

    plan: Plan
    said: list[Said] = field(default_factory=list)
    read: int = 0
    not_to_the_end: int = 0
    missing: Mapping[int, NotRead] = field(default_factory=dict)
    interrupted: bool = False

    def not_read(self) -> Counter[str]:
        """How many passages were not read, by why the runs they were for gave nothing."""
        found: Counter[str] = Counter()
        for at, why in self.missing.items():
            found[str(why)] += len(self.plan.runs[at].passages)
        return found

    @property
    def failed(self) -> list[NotRead]:
        """Why each run that started gave nothing."""
        return [each for each in self.missing.values() if each.why != NO_TIME]

    def to_read_again(self) -> int:
        """From how many passages an answer was dropped for its quote."""
        return len({slug for each in self.said for slugs in each.again.values() for slug in slugs})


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
    if not things:
        _list(ctx, args.product, readings, passages)
        return acting.DONE
    if not passages:
        raise Refused(
            f"no source was kept: research quoted no passage for `{args.product}`, so there is "
            f"nothing to read, and no run was started. More research may bring one"
        )
    plan = fact_reviewer.planned(things, readings, passages, limits)
    if not plan.runs:
        _take_in(ctx, args.product, "Joined what an earlier call left waiting to")
        ctx.say(f"Nothing is left to read: all {_many(len(passages))} were read for each thing.")
        _tell_readings(ctx, args.product, things, passages)
        return acting.DONE
    acting.consent(
        ctx, _question(args.product, things, readings, plan, limits), args.person_decided
    )

    came = Came(plan)
    _read(ctx.root, args.product, came, limits)
    _take_in(ctx, args.product, "Kept what was read in")
    _keep_why_nothing_was_read(ctx, args.product, things, came)
    _say(ctx, args, things, readings, passages, came, limits)
    whole = came.read and not came.interrupted and not came.failed
    return acting.DONE if whole else acting.REFUSED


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
    """The question that takes the person's yes, with what it may cost at most."""
    runs = len(plan.runs)
    dollars = runs * limits.cents / 100
    waves = math.ceil(runs / limits.at_once)
    minutes = math.ceil(waves * (limits.seconds + limits.ending) / 60)
    calls = math.ceil(runs / limits.runs_a_call)
    in_calls = (
        f" One call starts only the runs its time allows, so it may take {calls} calls of this "
        f"command, and your one yes covers them."
        if calls > 1
        else ""
    )
    past = f" {_past(plan)}" if plan.past else ""
    others = [each.name for key, each in readings.items() if key not in {t.key for t in things}]
    kept = f" Read before, under names of their own: {_quoted(others)}." if others else ""
    return (
        f"Have {_many(plan.passages)} that research quoted for `{product}` read for how "
        f"{_quoted(each.name for each in things)} really {'was' if len(things) == 1 else 'were'}? "
        f"That takes {count(runs, 'run', 'runs')} of an agent, about {dollars:.2f} "
        f"US dollars at the most, and some {count(minutes, 'minute', 'minutes')} at the most."
        f"{in_calls} The passages go to the model's provider again. The agent is told nothing of "
        f"what the sketch is to say.{past}{kept}"
    )


# --- the runs, and what is kept -------------------------------------------------------------------


def _read(root: Path, product: str, came: Came, limits: FactLimits) -> None:
    """Have the plan's runs read, and keep what each came to as soon as it ended. No lock is held
    while an agent reads."""

    def keep(asked: Asked, said: Said) -> None:
        fact_readings.keep_waiting(root, product, fact_reviewer.parts(product, asked, said))
        came.said.append(said)
        came.read += len(asked.passages)
        came.not_to_the_end += len(asked.passages) if said.full else 0

    by = time.monotonic() + limits.call
    try:
        came.missing = fact_reviewer.read_all(root, came.plan.runs, by, limits, keep)
    except KeyboardInterrupt:
        came.interrupted = True


def _keep_why_nothing_was_read(
    ctx: Context, product: str, things: Sequence[Thing], came: Came
) -> None:
    """Where runs failed, keep why for each thing that still has no reading, so that a sketch of it
    can say why nothing could review it."""
    if not came.failed:
        return
    location = writes.recorded_alone(ctx.root, "a reading of its passages").path
    readings = fact_readings.of_product(ctx.root, location, product)
    if unread := [each.key for each in things if each.key not in readings]:
        why = came.failed[0]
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
    came: Came,
    limits: FactLimits,
) -> None:
    """Say what was read and what was not, with why; what was dropped; and what comes next."""
    ctx.say(
        f"Read {came.read} of the {_many(came.plan.passages + len(came.plan.past))} left to read."
    )
    _say_dropped(ctx, came.said)
    _tell_readings(ctx, args.product, things, passages)
    for each in things:
        kept = before.get(each.key)
        if kept is not None and kept.purpose != each.purpose:
            ctx.say(
                f"`{each.name}` keeps what it was said to be for when it was first read: "
                f"{kept.purpose}."
            )
    if came.interrupted:
        ctx.say("Interrupted. What had ended is kept, and the rest was not read.")
    for why, many in came.not_read().items():
        ctx.say(f"Not read, {_many(many)}: {why}.")
    for told in dict.fromkeys(one_line(each.told) for each in came.missing.values() if each.told):
        print(told, file=ctx.err)
    if came.plan.past:
        ctx.say(_past(came.plan))
    again = came.to_read_again()
    if again:
        ctx.say(
            f"Left to read again, {_many(again)}: an answer from each was dropped for its quote, "
            f"and another reading may quote it right."
        )
    if came.not_to_the_end:
        ctx.say(
            f"Not read to the end, {_many(came.not_to_the_end)}: an agent gave as many answers as "
            f"one run may, {limits.answers}, so what else they say may be missing. They are left "
            f"to read again, fewer at a time, and what was answered stays."
        )
    again = again or came.not_to_the_end
    if came.missing or came.interrupted or came.plan.past or again:
        # The yes covered each run once, so it covers still only those that never started.
        never_started = all(each.why == NO_TIME for each in came.missing.values())
        covered = never_started and not (came.interrupted or came.plan.past or again)
        yes = "The yes covers them, so run" if covered else "With a new yes, run"
        ctx.say(f"{yes} again: `{_again(args, covered)}`")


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
    ctx: Context, product: str, things: Sequence[Thing], passages: Mapping[str, Passage]
) -> None:
    """Say of each of `things` what its reading holds, which of its questions nothing answers but
    what addresses an AI, and which passages do."""
    location = writes.recorded_alone(ctx.root, "a reading of its passages").path
    readings = fact_readings.of_product(ctx.root, location, product)
    told = fact_readings.addressing(readings, passages)
    for thing in things:
        reading = readings.get(thing.key)
        if reading is None:
            ctx.say(f"`{thing.name}`: nothing was read for it.")
            continue
        answers = reading.standing(passages)
        suspect = [each for each in answers if each.passage in told]
        answered = {each.question for each in answers if each not in suspect}
        silent = [words for each, words in thing.questions.items() if each not in answered]
        found = count(len(answers), "answer", "answers")
        marked = f" {len(suspect)} of them from a passage that addresses an AI." if suspect else ""
        said = f"{marked} No answer yet to: {' '.join(silent)}" if silent else marked
        ctx.say(f"`{thing.name}`: {found} from {_many(len({a.passage for a in answers}))}.{said}")
    if told:
        ctx.say(
            f"Addressing an AI: {_many(len(told))}, {_quoted(sorted(told))}. What rests on such a "
            f"passage alone is never said to hold, and nobody follows what one asks."
        )


def _list(
    ctx: Context, product: str, readings: Mapping[str, Reading], passages: Mapping[str, Passage]
) -> None:
    """Say which things have a reading, so that a thing is asked about by the name it has."""
    if not readings:
        ctx.say(f"No real thing of `{product}` was read for yet: name one with `--thing`.")
    for reading in readings.values():
        left = {
            each.slug
            for kind, questions in reading.asked.items()
            for each in reading.unread(kind, questions, passages)
        }
        ctx.say(
            f"`{reading.name}`, {reading.purpose}: {', '.join(reading.asked)}; "
            f"{count(len(reading.standing(passages)), 'answer', 'answers')}; "
            f"{len(left)} of {_many(len(passages))} left to read for it."
        )


def _again(args: argparse.Namespace, covered: bool) -> str:
    """The command as it was asked, to run again."""
    words = [PROGRAM, shlex.quote(args.product)]
    for each in args.thing:
        words += ["--thing", *map(shlex.quote, each)]
    words += ["--request", shlex.quote(args.request)] if args.request else []
    return " ".join([*words, acting.PERSON_DECIDED] if covered else words)


def _past(plan: Plan) -> str:
    return (
        f"{_many(len(plan.past))} of those left are past what one yes covers, and are not read "
        f"on it. Those that hold the name of one of the things go first."
    )


def _many(passages: int) -> str:
    return count(passages, "passage", "passages")


def _quoted(names: Iterable[str]) -> str:
    return ", ".join(f"`{each}`" for each in names)


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
