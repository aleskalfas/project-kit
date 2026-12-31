"""How a command writes (DEC-001 point 3; DEC-002 points 2 and 10): content, such as a principle's
words, is written with no question and no record of who or when; a judgement, such as a verdict on a
study, only on the person's word, given by `--person-decided`, which an agent passes once the person
answered in its own conversation, or by a yes at a terminal, and with neither nothing is done and
the question is printed. A judgement records who made it, git's `user.name`, and the day, which the
command's script reads where it starts and hands in, so no module here reads the clock; a command
that sets a state of a shaping point or a variation hands in the moment too, so the states of a
product's shaping keep their order (product-development DEC-006 point 2). Each write
is built, held to the check, which the command is started with (`running`), and to the data
validation, and written; then it says what it did, the location or origin it recorded, the warnings
it adds, and each error already in the files, which it left."""

from __future__ import annotations

import argparse
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any, TextIO

from _lib.common import config, writes
from _lib.common.root import CONFIG, project_root
from _lib.common.writes import Files, Refused
from _lib.records import fingerprint, holding
from _lib.records.holding import Check, Held

#: The exit codes every command shares.
DONE = 0
REFUSED = 1  # what a check that found something ends with too
USAGE = 2
ASKED = 3

#: The flag by which an agent says the person decided, once they answered in the session.
PERSON_DECIDED = "--person-decided"


class Asked(Exception):
    """Nobody could be asked, and nothing says the person decided: the question, printed, and
    nothing done."""

    def __init__(self, question: str) -> None:
        super().__init__(question)
        self.question = question


def _standard_input() -> str:
    """The text standard input holds. Raises Refused where it is not UTF-8."""
    if sys.stdin is None:
        return ""
    try:
        return sys.stdin.buffer.read().decode("utf-8")
    except UnicodeDecodeError as exc:
        raise Refused(f"standard input is not UTF-8: {exc}") from exc


@dataclass
class Context:
    """What a command runs with: the project, the day it acts on, whether a person sits at the
    terminal and how they are asked, where it prints, who acts, and the check each write is held
    to, which has no default, so that no write skips it; and, for a command that sets a state, the
    moment it acts at, and how a command that takes long words on standard input reads them."""

    root: Path
    on: date
    terminal: bool
    ask: Callable[[str], bool]
    out: TextIO
    err: TextIO
    whom: Callable[[], str | None]
    check: Check
    at: datetime | None = None
    given: Callable[[], str] = _standard_input
    _who: str | None = field(default=None, init=False)

    @property
    def who(self) -> str:
        """Who acts: git's `user.name`. Raises Refused where none is set, since a judgement records
        who made it."""
        if self._who is None:
            name = (self.whom() or "").strip()
            if not name:
                raise Refused(
                    "a judgement records who made it, and git names nobody: set git's user.name, "
                    "`git config user.name <your name>`"
                )
            self._who = name
        return self._who

    @property
    def moment(self) -> datetime:
        """The moment the command acts at. Raises Refused where its script handed in none."""
        if self.at is None:
            raise Refused("this command sets a state, and its script handed in no moment")
        return self.at

    def say(self, line: str = "") -> None:
        print(line, file=self.out)


def git_user(root: Path) -> str | None:
    """Git's `user.name` for the project at `root`, or None."""
    try:
        done = subprocess.run(
            ["git", "config", "user.name"], cwd=root, capture_output=True, text=True, check=False
        )
    except OSError:
        return None
    return (done.stdout.strip() or None) if done.returncode == 0 else None


def _ask_at_terminal(question: str) -> bool:
    try:
        answer = input(f"{question} [y/N] ")
    except EOFError:
        print()
        return False
    return answer.strip().lower() in ("y", "yes")


def _at_terminal(stream: TextIO | None) -> bool:
    try:
        return stream is not None and stream.isatty()
    except (AttributeError, ValueError, OSError):
        return False


def real_context(on: date, at: datetime | None, check: Check) -> Context:
    """The context a command runs in: the project it is installed in, the day `on`, and the moment
    `at` where it sets a state, that its script read where it started, git's user, and the `check`
    its writes are held to."""
    root = project_root()
    return Context(
        root=root,
        on=on,
        terminal=_at_terminal(sys.stdin),
        ask=_ask_at_terminal,
        out=sys.stdout,
        err=sys.stderr,
        whom=lambda: git_user(root),
        check=check,
        at=at,
    )


#: What a command does, and its exit code where it ends otherwise than done, such as a check that
#: found something.
Run = Callable[[argparse.Namespace, Context], int | None]


def invoke(parser: argparse.ArgumentParser, run: Run, argv: Sequence[str], ctx: Context) -> int:
    """Run the command `run` with `argv`, as `parser` reads it, in `ctx`; its exit code."""
    args = parser.parse_args(list(argv))
    try:
        code = run(args, ctx)
    except Asked as exc:
        print(exc.question, file=ctx.out)
        print(
            f"Nothing was done: the person's word is needed. At a terminal the command asks it; "
            f"an agent passes {PERSON_DECIDED} only once the person answered.",
            file=ctx.err,
        )
        return ASKED
    except Refused as exc:
        print(f"{parser.prog}: refused: {exc}", file=ctx.err)
        return REFUSED
    return DONE if code is None else code


def person_decided(parser: argparse._ActionsContainer) -> None:
    """Add the flag by which an agent says the person decided."""
    parser.add_argument(
        PERSON_DECIDED,
        dest="person_decided",
        action="store_true",
        help="The person decided, in the session: an agent passes it only once the person "
        "answered the question the command asks.",
    )


def consent(ctx: Context, question: str, decided: bool) -> None:
    """Go on where `decided` says the person decided, or the person at the terminal answers yes.
    Raises Refused on a no, and Asked where nobody can be asked."""
    if decided:
        return
    if not ctx.terminal:
        raise Asked(question)
    if not ctx.ask(question):
        raise Refused("you answered no, so nothing was written")


def judged(ctx: Context, data: Mapping[str, Any]) -> dict[str, Any]:
    """The record `data` as a judgement of the person's writes it: with who made it and the day,
    beside its content, where no fingerprint covers them."""
    return {**data, fingerprint.BY: ctx.who, fingerprint.ON: ctx.on.isoformat()}


def content(ctx: Context, files: Files, done: str) -> None:
    """Write content: held, then written, with no question. `done` says what was written."""
    held = without_errors(ctx, files)
    writes.commit(ctx.root, files.written(), files.gone, files.folders, files.images)
    report(ctx, files, held, done)


def act(ctx: Context, files: Files, done: str, *, question: str, decided: bool) -> None:
    """Record a judgement of the person's: held, asked, then written. `done` says what was
    recorded."""
    held = without_errors(ctx, files)
    consent(ctx, question, decided)
    writes.commit(ctx.root, files.written(), files.gone, files.folders, files.images)
    report(ctx, files, held, done)


def without_errors(ctx: Context, files: Files) -> Held:
    """Hold the write `files` to the check `ctx` runs with. Raises Refused where it would add an
    error, naming each."""
    held = holding.hold(files, ctx.check)
    if held.added:
        count = len(held.added)
        named = "\n".join(finding.text() for finding in held.added)
        raise Refused(f"the write would add {count} error{'' if count == 1 else 's'}:\n{named}")
    return held


def report(ctx: Context, files: Files, held: Held, done: str) -> None:
    """Say what a write did, the values it recorded, the warnings it adds and the errors already in
    the files."""
    ctx.say(done)
    if files.target.record:
        ctx.say(
            f"Recorded where the principles and products live, `{files.location}/`, in `{CONFIG}`. "
            f"To keep them elsewhere, move the folder and change its `location:` line."
        )
    if config.ORIGIN in files.settings:
        ctx.say(
            f"Recorded the origin of this repository's principles, "
            f"`{files.settings[config.ORIGIN]}`, in `{CONFIG}`: every principle's id begins "
            f"with it, and it never changes."
        )
    for finding in held.warnings:
        ctx.say(finding.text())
    if held.standing:
        count = len(held.standing)
        ctx.say(
            f"Already in the files, and left as they were: "
            f"{count} error{'' if count == 1 else 's'}, which `pkit product check` names:"
        )
        for finding in held.standing:
            ctx.say(finding.text())
