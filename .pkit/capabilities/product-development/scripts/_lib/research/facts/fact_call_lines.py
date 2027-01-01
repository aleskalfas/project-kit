"""How one call of the reading of a product's passages is told (DEC-015 points 3 and 8): how far the
reading is, what was dropped, what went wrong, where anything did, and which passages are read
again, or are not, and why. That passages are left, or go into smaller files, is told as what comes
next, and never as an error."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Sequence

from _lib.common.phrasing import count
from _lib.research.facts import fact_answers
from _lib.research.facts.fact_answers import Said
from _lib.research.facts.fact_call import Came
from _lib.research.facts.fact_limits import FactLimits


def how_far(read: int, passages: int, *, goes_on: bool) -> str:
    """How many of `passages` are read, and that the command is to be run again where the person's
    yes `goes_on`."""
    on = "; run it again to go on" if goes_on else ""
    return f"Read {read} of the {many(passages)}{on}."


def dropped(said: Sequence[Said]) -> list[str]:
    """What of all that the runs `said` was dropped, and why; nothing where nothing was."""
    lines = []
    if gone := fact_answers.sums(said):
        why = "; ".join(f"{number} {each}" for each, number in gone.most_common())
        lines.append(f"Dropped {count(gone.total(), 'answer', 'answers')}: {why}.")
    if models := sum(each.models_dropped for each in said):
        lines.append(
            f"{count(models, 'answer', 'answers')} named a model its passage does not, and is kept "
            f"without it."
        )
    if warnings := sum(each.warnings_dropped for each in said):
        lines.append(
            f"{count(warnings, 'warning', 'warnings')} of words that address an AI named no "
            f"passage of the file read, so it is not known which holds them."
        )
    return lines


def broke_off(came: Came) -> list[str]:
    """What went wrong in the call `came`; nothing where nothing did."""
    interrupted = ["Interrupted. What had ended is kept, and the rest was not read."]
    failed = [f"Not read, {many(number)}: {why}." for why, number in came.not_read().items()]
    return [*(interrupted if came.interrupted else []), *failed]


def left(came: Came, limits: FactLimits) -> list[str]:
    """What the call `came` leaves to read again, and which passages may say more than was read."""
    lines = []
    if came.in_smaller:
        lines.append(
            f"To read in smaller files, {many(len(came.in_smaller))}: each file held more on this "
            f"than one run has the time or the room to say. What was answered stays."
        )
    if came.quoted_again:
        lines.append(
            f"Left to read again, {many(len(came.quoted_again))}: an answer from each was dropped "
            f"for its quote, and another reading may quote it right."
        )
    if came.more:
        lines.append(
            f"Read, and may say more, {many(len(came.more))}, {_quoted(came.more)}: each was read "
            f"alone and still gave as many answers as one run may, {limits.answers}."
        )
    return lines


def given_up(slugs: Collection[str], goes_on: str) -> list[str]:
    """That no run is asked for the passages `slugs` any more under a yes given before, which the
    flag `goes_on` stands for, and when one is; nothing where there are none."""
    if not slugs:
        return []
    return [
        f"Not read, and given up on, {many(len(slugs))}, {_quoted(slugs)}: a run on each alone "
        f"took longer than one has, twice, as every run does while the network is down. A new yes "
        f"has it tried again, which this command asks for when it is run without `{goes_on}`. So "
        f"do new words of the passage."
    ]


def many(passages: int) -> str:
    return count(passages, "passage", "passages")


def _quoted(slugs: Iterable[str]) -> str:
    return ", ".join(f"`{each}`" for each in sorted(slugs))
