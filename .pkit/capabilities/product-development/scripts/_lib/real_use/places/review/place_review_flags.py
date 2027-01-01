"""The flags by which the commands that write a field place answer its review, and by which those
that have one judged ask for it once more or list all it found (product-development DEC-017 points 3
and 4)."""

from __future__ import annotations

import argparse

from _lib.common.writes import Refused
from _lib.real_use.places.review.place_commands import AGAIN, FINDINGS, JUDGE
from _lib.real_use.places.review.place_taken import UNREVIEWED, Given
from _lib.real_use.places.review.place_whys import DESPITE, LEFT_OUT


def judging(parser: argparse.ArgumentParser) -> None:
    """Add the flags of a command that has a place judged."""
    parser.add_argument(
        AGAIN,
        action="store_true",
        help="Have what was judged already judged once more, such as once research quoted more. It "
        "costs what the first judging did, and always asks.",
    )
    parser.add_argument(
        FINDINGS,
        action="store_true",
        help="Start nothing, and list all that was found, each with the passages it rests on, what "
        "is left out and misleads nobody among it.",
    )


def answering(parser: argparse.ArgumentParser) -> None:
    """Add the flags of a command that writes a place."""
    parser.add_argument(
        DESPITE,
        action="append",
        nargs=2,
        default=[],
        metavar=("FINDING", "WHY"),
        help="Why it is kept, or left out, against a finding of its review, by the finding's name, "
        "such as `statement-4`, `mark-2` or `left-out-1`, in your words; give it once for each.",
    )
    parser.add_argument(
        LEFT_OUT,
        action="append",
        nargs=2,
        default=[],
        metavar=("FINDING", "WORDS"),
        help="What is left out, for a finding such as `left-out-1`, in the guide's words, which "
        "are shown wherever that part is; beside the why, once for each.",
    )
    parser.add_argument(
        UNREVIEWED,
        action="store_true",
        help="You want no review, for this one write. What was not judged then reads *not "
        "reviewed*, and you are shown all of it, each statement beside its passage.",
    )


def given(args: argparse.Namespace) -> Given:
    """What `args` answers the review with."""
    return Given(args.despite, args.left_out, args.unreviewed)


def refuse_again_alone(args: argparse.Namespace) -> None:
    """Raise Refused where `args`, of a command that writes too, asks for a judging once more, and
    for no judging."""
    if args.again:
        raise Refused(f"`{AGAIN}` has words judged once more: give it with `{JUDGE}`")
