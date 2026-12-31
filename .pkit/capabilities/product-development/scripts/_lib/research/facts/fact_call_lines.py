"""How one call of the reading of a product's passages is told (DEC-015 points 3 and 8): how far the
reading is, what went wrong, where anything did, and which passages are read again, or are not, and
why. That passages are left, or go into smaller files, is told as what comes next, and never as an
error."""

from __future__ import annotations

from collections.abc import Collection, Iterable

from _lib.common.phrasing import count
from _lib.research.facts.fact_call import Came
from _lib.research.facts.fact_limits import FactLimits


def how_far(read: int, passages: int, *, goes_on: bool) -> str:
    """How many of `passages` are read, and that the command is to be run again where the person's
    yes `goes_on`."""
    on = "; run it again to go on" if goes_on else ""
    return f"Read {read} of the {many(passages)}{on}."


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


def given_up(slugs: Collection[str]) -> list[str]:
    """That no run is asked for the passages `slugs` any more; nothing where there are none."""
    if not slugs:
        return []
    return [
        f"Not read, and not tried again, {many(len(slugs))}, {_quoted(slugs)}: a run on each alone "
        f"took longer than one has, twice. Once its words change, it is tried anew."
    ]


def many(passages: int) -> str:
    return count(passages, "passage", "passages")


def _quoted(slugs: Iterable[str]) -> str:
    return ", ".join(f"`{each}`" for each in sorted(slugs))
