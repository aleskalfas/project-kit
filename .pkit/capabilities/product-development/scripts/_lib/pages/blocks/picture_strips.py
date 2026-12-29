"""Where the numbers of a field picture stand beside it (DEC-013 point 2): each in the strip above
the picture or in the one below it, whichever its places are nearer to, in the order of its places
from left to right, and far enough from the next that the two never touch."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from statistics import fmean

from _lib.pictures.looking import picture_description as form
from _lib.pictures.picture_things import Thing

#: The most numbers in one strip. A description names twelve things at the most, so two hold all.
_MOST = 7

#: In hundredths of a strip's width: how near to its ends the middle of a number may stand, and how
#: far apart the middles of two are. In the narrowest strip the style allows, 240 pixels, that keeps
#: a number of 28 pixels inside the strip and clear of the next.
_FIRST, _LAST = 6.0, 94.0
_APART = 12.5


@dataclass(frozen=True)
class Stand:
    """Where one number stands: in the strip above the picture or in the one below, with its middle
    so far across it, in hundredths."""

    above: bool
    across: float


def of(things: Iterable[Thing]) -> dict[int, Stand]:
    """Where the number of each of `things` that has one stands, by that number."""
    middles = {
        each.number: (fmean(across for across, _ in each.points), fmean(y for _, y in each.points))
        for each in things
        if each.number is not None
    }
    downwards = sorted(middles, key=lambda number: middles[number][1])
    nearer_the_top = sum(down < form.FULL / 2 for _, down in middles.values())
    above = min(max(nearer_the_top, len(downwards) - _MOST), _MOST)
    stands: dict[int, Stand] = {}
    for is_above, held in ((True, downwards[:above]), (False, downwards[above:])):
        held.sort(key=lambda number: middles[number][0])
        wanted = [100 * middles[number][0] / form.FULL for number in held]
        for number, across in zip(held, _apart(wanted), strict=True):
            stands[number] = Stand(is_above, across)
    return stands


def _apart(wanted: Sequence[float]) -> list[float]:
    """The places nearest to those `wanted`, which rise, that lie in the strip and far enough apart.

    With each place counted less the room of those before it, far enough apart is no more than
    never falling, so a run that falls is levelled to its mean."""
    room = min(_APART, (_LAST - _FIRST) / max(len(wanted) - 1, 1))
    runs: list[list[float]] = []
    for before, place in enumerate(wanted):
        run = [place - before * room]
        while runs and fmean(runs[-1]) > fmean(run):
            run = runs.pop() + run
        runs.append(run)
    last = _LAST - (len(wanted) - 1) * room
    level = [min(max(fmean(run), _FIRST), last) for run in runs for _ in run]
    return [place + before * room for before, place in enumerate(level)]
