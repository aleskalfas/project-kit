"""What the capability's process predicates answer the engine: the subject read from the
arguments, and the answer printed as the runner reads it (lean-business DEC-003 point 1; the
process area's README, "The predicate runner").

- **A detection** (`answer_detection`): `{state, reason}`, as a process's detection places
  the subject.
- **A gate** (`answer_gate`): `{result, reason}`, as a process's gate judges the move.
- **The day** (`as_of`): a predicate asked on the day its script reads where it starts, or
  the fixed day the test suite gives.

Where the files cannot tell what a predicate is asked (`positions.Unreadable`), it gives no
answer: it says why on standard error and exits `positions.NO_ANSWER`, and the engine reads
the predicate as indeterminate. Where each subject stands, and what each gate judges, is its
process's module's (`desk_stage_positions`, `cycle_positions`, `experiment_positions`).
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Sequence
from datetime import date
from pathlib import Path
from typing import TypeVar

from _lib.positions import NO_ANSWER, Answer, Position, Unreadable
from _lib.root import project_root

_T = TypeVar("_T")


def _subject(argv: Sequence[str], prog: str, what: str) -> str:
    """The subject the engine names: its first argument, before `--json`."""
    parser = argparse.ArgumentParser(prog=prog, description=what)
    parser.add_argument("subject", help="The subject's id, as the process keys it.")
    parser.add_argument(
        "--json",
        action="store_true",
        help="Answer with one JSON object, as the engine reads it. It is the only answer there is.",
    )
    return str(parser.parse_args(list(argv)).subject)


def _no_answer(prog: str, exc: Unreadable) -> int:
    print(f"{prog}: {exc}", file=sys.stderr)
    return NO_ANSWER


def answer_detection(
    argv: Sequence[str], prog: str, what: str, classify: Callable[[Path, str], Position]
) -> int:
    """Answer the engine's `classified` detection of the subject `argv` names, as `classify`
    places it from the project's files: `{state, reason}`, or no answer where the files
    cannot tell."""
    subject = _subject(argv, prog, what)
    try:
        position = classify(project_root(), subject)
    except Unreadable as exc:
        return _no_answer(prog, exc)
    print(json.dumps({"state": position.state, "reason": position.reason}))
    return 0


def answer_gate(
    argv: Sequence[str], prog: str, what: str, judge: Callable[[Path, str], Answer]
) -> int:
    """Answer the engine's deterministic gate on the subject `argv` names, as `judge`
    judges it from the project's files: `{result, reason}`, or no answer where the files
    cannot tell."""
    subject = _subject(argv, prog, what)
    try:
        answer = judge(project_root(), subject)
    except Unreadable as exc:
        return _no_answer(prog, exc)
    print(json.dumps({"result": answer.result, "reason": answer.reason}))
    return 0


def as_of(asked: Callable[[Path, str, date], _T], on: date) -> Callable[[Path, str], _T]:
    """`asked`, reading the day `on`: today, the local date a predicate script reads where
    it starts, or a fixed day the test suite gives (DEC-003 point 1)."""

    def read(root: Path, subject: str) -> _T:
        return asked(root, subject, on)

    return read
