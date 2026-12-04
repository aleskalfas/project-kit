#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""lean-business:cycle-lifecycle — the gate on `suspended` -> `in-review`, on `resume`: may
the person's resumption move the cycle into review? (lean-business DEC-003 point 4).

Resuming is the person's move. The person gives the day the cycle resumed, today unless
they name an earlier one, and the move's gate checks that the suspension now has a day of
resuming that DEC-002 point 12's rules allow. The window then falls later by the days the
suspension covered. Where it so ended before the day the resumption is recorded, the
resumption goes into review: the person worked from the day of resuming on, and time that
ran out while they were working is never given back. Where it still holds that day, it
goes to running, by the other move of `resume`. The two moves are one predicate
(`_lib.cycle_positions.resuming_cycle`), asked by `can-move` before the command writes the
resumption, and by `move` after, so it holds on both sides of the write:

- before, the cycle is suspended, with no decision recorded and one suspension ongoing,
  and resumed on the suspension's first day, the earliest day its rules allow, so that it
  covers no day, the window would have ended before today. The reason names the days of
  resuming that leave it ended;
- after, no suspension is ongoing, no break of the rules, through the predicate the check
  shares, names the suspension the cycle resumed from, the window, falling later by the
  days that suspension covered, ended before today, and it had ended before the day the
  resumption was recorded, as the suspensions stood then: a window that still held that
  day took the cycle to running, and the dates moved it into review since.

Today is the local date where it runs, read here and nowhere else (DEC-003 point 1). The
test suite gives a fixed day by calling `judge` in its own process.

READ-ONLY. The engine runs it from the repository's root as

  cycle_lifecycle_gate_suspended_in_review_resume.py <idea>--<cycle> --json

and reads one JSON object on standard output, `{"result": <bool>, "reason": "..."}`.

Exit codes:
  0  answered
  2  no answer: the subject is no cycle's id; its location, its idea's files, its file,
     its review's decision, its suspensions or its window cannot be read; or, where
     nothing is refused, a file or a day the rules weigh cannot be read. Why goes to
     standard error, and the engine refuses the move as indeterminate.
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))

from _lib import cycle_positions, position_answers, positions

PROG = "cycle-lifecycle-gate-suspended-in-review-resume"
WHAT = "May the person's resumption move the cycle from suspended into review?"


def _resuming(subject: cycle_positions.Cycle, on: date) -> positions.Answer:
    return cycle_positions.resuming_cycle(subject, on, positions.IN_REVIEW)


def judge(root: Path, subject: str, on: date) -> positions.Answer:
    """The gate on the cycle `subject` on the day `on`, read from the project at `root`."""
    return cycle_positions.cycle_gate(_resuming)(root, subject, on)


def main() -> int:
    return position_answers.answer_gate(
        sys.argv[1:], PROG, WHAT, position_answers.as_of(judge, date.today())
    )


if __name__ == "__main__":
    sys.exit(main())
