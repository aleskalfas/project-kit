#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""lean-business:desk-stage — the gate on `shortlisted` -> `shortlisted`, on `shortlist`: may
the person shortlist the variant again, on its canvas and the goal as they stand now?
(lean-business DEC-003 point 2).

Shortlisting again takes the shortlisting's fingerprint anew, so a variant whose canvas or
goal changed is tested again only once the person has judged it again. It needs what the
first shortlisting needs: a yes on all three steps (`gates.shortlisting`), none stale
(`gates.stale_verdicts`), through the same predicate as the move into shortlisted
(`_lib.desk_stage_positions.shortlisting`). A stale shortlisting is what the move renews, so
the gate does not read it.

The engine asks it by `can-move` before the command writes the new shortlisting, and by
`move` after. The write replaces the outcome and leaves the verdicts as they were, so both
read one answer (the process area's README, "Seam-ordering contract").

The desk stage reads no day. `judge` takes one all the same, as every predicate of the
capability does, so that each is asked alike: today, read in `main` and nowhere else
(DEC-003 point 1), or the fixed day the test suite gives by calling `judge` in its own
process. The gate leaves it unread.

READ-ONLY. The engine runs it from the repository's root as

  desk_stage_gate_shortlisted_shortlisted_shortlist.py <idea>--<variant> --json

and reads one JSON object on standard output, `{"result": <bool>, "reason": "..."}`.

Exit codes:
  0  answered
  2  no answer: the subject is no variant's id; its location, its files or its canvas
     cannot be read; or nothing else refuses the move, and the goal's file, or the
     fingerprint of a yes it rests on, cannot be read. Why goes to standard error, and the
     engine refuses the move as indeterminate.
"""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))

from _lib import desk_stage_positions, position_answers, positions

PROG = "desk-stage-gate-shortlisted-shortlisted-shortlist"
WHAT = "May the person shortlist the variant again, on its canvas and the goal as they stand?"


def judge(root: Path, subject: str, on: date) -> positions.Answer:
    """The gate on the variant `subject`, read from the project at `root`. The desk stage
    reads no day, so `on` goes unread."""
    return desk_stage_positions.desk_gate(desk_stage_positions.shortlisting)(root, subject)


def main() -> int:
    return position_answers.answer_gate(
        sys.argv[1:], PROG, WHAT, position_answers.as_of(judge, date.today())
    )


if __name__ == "__main__":
    sys.exit(main())
