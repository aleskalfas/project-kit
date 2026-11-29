#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""lean-business capability — record-estimate: record the person's own estimate of the number
an experiment's result is held against, made alone before it is declared: their guess, or a
deliberate skip where they have no guess to give (lean-business DEC-005; DEC-002 point 9;
DEC-003 points 3 and 5).

An act, not content: an estimate an agent drafts in the person's name is not made alone,
so it takes the person's word (DEC-003 point 5). It is recorded under git's user.name. A
guess records its value and no day; a skip records the day it was given, so it can never
be taken for an estimate someone forgot (DEC-005 point 1). The question before a guess is
saved reads the number back, so a typo is caught before it becomes final.

Each person gives one estimate on an experiment, a guess or a skip, and it is final: a
second by the same person is refused, whichever either is (DEC-005 point 3). Refused once
the experiment is declared, and while its cycle is suspended, naming `resume`.

Usage:
  pkit lean record-estimate <experiment> <value> [--person-decided]
  pkit lean record-estimate <experiment> --no-guess [--person-decided]

Exit codes:
  0  written
  1  refused, or answered no: nothing was written
  2  usage
  3  nobody could be asked: the question is printed, and nothing was written
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Mapping
from datetime import date
from pathlib import Path

from ruamel.yaml.comments import CommentedSeq

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))

from _lib import acting, editing, experiments, gates, writes
from _lib.acting import Context
from _lib.experiments import ORDER
from _lib.writes import Refused

#: The flag by which the person says they have no guess to give.
NO_GUESS = "--no-guess"


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit lean record-estimate",
        description="Record your own estimate of the number an experiment's result is held "
        "against, made alone before it is declared: your guess, or --no-guess where you "
        "have none to give. Each person gives one, and it is final.",
    )
    made.add_argument("experiment", help="The experiment's id, `<idea>--<experiment>`.")
    estimate = made.add_mutually_exclusive_group(required=True)
    estimate.add_argument("value", type=float, nargs="?", help="Your guess, a number.")
    estimate.add_argument(
        NO_GUESS,
        dest="no_guess",
        action="store_true",
        help="You have no guess to give: record a deliberate skip, with today's date, which "
        "counts as your estimate.",
    )
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    files = writes.Files(ctx.root, writes.for_writing(ctx.root))
    experiment = experiments.open_experiment(files, str(args.experiment))
    experiments.unfrozen(experiment, "its estimates are those made before it")
    experiments.refuse_if_suspended(ctx, experiment.plain(), "an estimate")
    who = ctx.who
    given = gates.estimates_of(experiment.plain(), who)
    if given:
        earlier = experiment.plain()["estimates"][given[0]]
        what = "a deliberate skip" if "skipped" in _m(earlier) else "a guess"
        raise Refused(
            f"{who} gave an estimate for `{experiment.id}` already, {what}: each person gives "
            f"one, a guess or a deliberate skip, and it is final"
        )
    held = experiment.data.get("estimates")
    estimates = held if isinstance(held, CommentedSeq) else editing.seq()
    if args.no_guess:
        estimates.append(editing.mapping([("by", who), ("skipped", ctx.on)]))
        done = f"Recorded that {who} has no guess for `{experiment.id}`, today, {ctx.on}."
        question = (
            f"No guess for `{experiment.id}`: record that you have none to give? It counts as "
            f"your estimate, and it is final once saved."
        )
    else:
        value = editing.number(args.value)
        estimates.append(editing.mapping([("by", who), ("value", value)]))
        done = f"Recorded {who}'s estimate for `{experiment.id}`: {value}."
        question = (
            f"Your guess: {value}. Save it? It is your estimate for `{experiment.id}`, made "
            f"alone, before seeing anyone else's, and it is final once saved."
        )
    editing.place(experiment.data, "estimates", estimates, ORDER)
    files.put(experiment.rel, experiment.doc)
    acting.act(ctx, files, done, question=question, decided=args.person_decided)


def _m(value: object) -> Mapping[str, object]:
    return value if isinstance(value, Mapping) else {}


def main() -> int:
    return acting.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
