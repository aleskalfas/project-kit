"""How far apart the runners of a run in CI were, read from the tests it shares with
other runs (`tests/slices.py`, the command that writes the table).

Each slice of a run runs on a runner of its own, and one runner can take half as
long again as another. A slice's summed test time cannot tell its runner's speed:
the table the run was cut by may have given the slices unequal shares. So each
slice is compared with other runs instead:

- **A test's typical time** is its median time across the other runs that ran it.
- **A slice's pace** is the time its tests took over their typical times, both
  summed over the tests the other runs ran. A pace of 1.5 is a runner half as slow
  again as the other runs' typical one. A test no other run ran is left out.
- **How far apart the runners were** is the fraction by which the slowest slice's
  pace passes the fastest's.
"""

from __future__ import annotations

import statistics
from collections.abc import Mapping, Sequence


def runners_apart(
    slices: Sequence[Mapping[str, float]], others: Sequence[Mapping[str, float]]
) -> float | None:
    """How far apart the runners of a run were. `slices` holds each slice's test times
    by test id, and `others` each other run's. None where it cannot be told: no other
    run is given, or a slice shares with them no test that took any time there."""
    typical = _typical_times(others)
    paces = [_pace(times, typical) for times in slices]
    known = [pace for pace in paces if pace is not None]
    if not known or len(known) < len(paces):
        return None
    fastest = min(known)
    return max(known) / fastest - 1 if fastest else float("inf")


def _typical_times(runs: Sequence[Mapping[str, float]]) -> dict[str, float]:
    """Each test's median time across the runs that ran it."""
    seen: dict[str, list[float]] = {}
    for times in runs:
        for test, seconds in times.items():
            seen.setdefault(test, []).append(seconds)
    return {test: statistics.median(found) for test, found in seen.items()}


def _pace(times: Mapping[str, float], typical: Mapping[str, float]) -> float | None:
    """The time the tests of `times` took over their typical time, over the tests
    `typical` holds; None where those took no time in the other runs."""
    shared = [test for test in times if test in typical]
    expected = sum(typical[test] for test in shared)
    return sum(times[test] for test in shared) / expected if expected else None
