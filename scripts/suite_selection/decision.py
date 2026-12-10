"""The selection, from the map, the change, the cases that run all and the switch (ADR-114).

This module decides and reads nothing: the command that runs it (`select`) reads the
map, the change, GitHub and the switch, and hands it plain values.

- **A case of point 4** runs the whole suite, and nothing is computed.
- **Otherwise the selection is computed** (point 3). A changed file selects each test
  that reaches it. An added file selects each test that places it, and a removed file
  each that reaches or places it. A test the map does not know is never left out, and
  a test a lost process made reach everything is always kept. A file no test reaches
  or places runs the whole suite.
- **While selection is off,** or a miss stands, the whole suite runs, and the
  selection computed is handed on as the would-be one (point 9).
"""

from __future__ import annotations

from collections.abc import Sequence

from scripts.suite_selection.change import ADDED, CHANGED, REMOVED, Changed
from scripts.suite_selection.document import Selection
from scripts.suite_selection.reach_map import ReachMap

#: How many files or reasons a why names before it counts the rest.
NAMED = 5


def whole(why: str) -> Selection:
    """The whole suite runs, as `why` says."""
    return Selection(False, why)


def select(
    reach: ReachMap,
    change: Sequence[Changed],
    run_all: Sequence[str],
    *,
    off: str | None,
    map_run: str = "",
) -> Selection:
    """What the run runs of the suite. `run_all` holds the reasons a case of point 4
    found in the change; `off` says why selection is off, or a miss stands, or is None."""
    if run_all:
        return whole(f"the whole suite runs, since {named(run_all)}")
    kept = reach.everything()
    unplaced: list[str] = []
    for entry in change:
        found: set[str] = set()
        if entry.how in (CHANGED, REMOVED):
            found |= reach.reaching(entry.path)
        if entry.how in (ADDED, REMOVED):
            found |= reach.placing(entry.path)
        if not found:
            unplaced.append(f"`{entry.path}` ({_unplaced(entry.how)})")
        kept |= found
    if unplaced:
        return whole(f"the whole suite runs, since the map cannot place {named(unplaced)}")
    left_out = sorted(test for test in reach.tests if test not in kept)
    if off is not None:
        return Selection(False, off, left_out, reach.commit, map_run)
    return Selection(
        True,
        f"{len(reach.tests) - len(left_out)} of the {len(reach.tests)} tests the map knows "
        f"can reach the change, and run with every test the map does not know",
        left_out,
        reach.commit,
        map_run,
    )


def _unplaced(how: str) -> str:
    return {
        CHANGED: "changed, and no test reaches it",
        ADDED: "added, and nothing places it",
        REMOVED: "removed, and no test reached or placed it",
    }[how]


def named(items: Sequence[str]) -> str:
    """The first `NAMED` of `items`, and how many more."""
    shown = ", ".join(items[:NAMED])
    more = len(items) - NAMED
    return shown + (f", and {more} more" if more > 0 else "")
