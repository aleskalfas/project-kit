"""What a command that has a field place judged says and returns (product-development DEC-017 points
1 and 4): what is open, what is left for a later call, and that an earlier review stands. It keeps
the digest of what it told, so that the yes that writes is to just that."""

from __future__ import annotations

from collections.abc import Iterable

from _lib.common.model import Holdings
from _lib.common.plain_text import one_line
from _lib.common.writes import Refused
from _lib.real_use.places.review import (
    place_judging,
    place_state,
    place_subjects,
    place_waiting,
    place_whys,
)
from _lib.real_use.places.review.place_commands import AGAIN, Commands
from _lib.real_use.places.review.place_state import State
from _lib.real_use.places.review.place_subjects import Scope, Subject
from _lib.real_use.places.review.place_waiting import Which
from _lib.records import acting
from _lib.records.acting import Context

#: What is said where nothing was left to judge.
NOT_AGAIN = (
    f"These very words were judged already, so nothing was started and nothing paid. `{AGAIN}` has "
    f"them judged once more."
)


def judge(
    ctx: Context,
    held: Holdings,
    scope: Scope,
    which: Which,
    commands: Commands,
    *,
    draft: str,
    decided: bool,
    again: bool,
) -> int:
    """Have the subjects of `scope` judged, and tell what the review says of them: the command's
    exit code. `draft` is the digest of what was shown of the change itself. Raises as
    `place_judging.judge` does."""
    call = place_judging.judge(ctx, held, scope, which, decided=decided, again=again)
    state = place_state.of(held, scope, place_waiting.read(ctx.root, which))
    if call.nothing:
        ctx.say(NOT_AGAIN)
    for line in state.lines(commands.listed_by):
        ctx.say(line)
    if call.stands:
        names = ", ".join(one_line(each) for each in call.stands)
        ctx.say(f"The earlier review stands, of: {names}.")
    if call.left:
        ctx.say(f"Not judged yet, since the call's time or the yes ran out: {_names(call.left)}.")
        ctx.say(f"What was judged is kept. To go on: `{commands.judge}`")
        return acting.REFUSED
    place_waiting.shown(ctx.root, which, state.digest(draft, commands.listed_by))
    if commands.write:
        for line in _next(state, commands):
            ctx.say(line)
    return acting.REFUSED if state.whole.without or call.stands else acting.DONE


def tell_all(ctx: Context, held: Holdings, scope: Scope, which: Which, commands: Commands) -> int:
    """Tell all that what waits as `which` found of `scope`, with every quote, or, where nothing
    waits of a place as it stands, all that its kept review found. Raises Refused where nothing was
    judged."""
    state = place_state.of(held, scope, place_waiting.read(ctx.root, which))
    if state.whole.tried:
        _tell(ctx, state)
        if state.whole.missing:
            names = _names(state.whole.missing)
            ctx.say(f"The words changed since, of: {names}. `{commands.judge}` has them judged.")
        return acting.DONE
    kept = place_state.as_kept(held, scope) if which.as_it_stands else None
    if kept is None:
        raise Refused(f"nothing of this was judged as it now stands: `{commands.judge}`")
    _tell(ctx, kept)
    still_open = place_subjects.as_it_stands(scope, kept.whole.review, again=False).subjects
    if still_open:
        ctx.say(
            f"Not all of it is judged, or passages were added since, of: {_names(still_open)}. "
            f"`{commands.judge}` has them judged."
        )
    return acting.DONE


def _names(subjects: Iterable[Subject]) -> str:
    return ", ".join(one_line(each.name) for each in subjects)


def _tell(ctx: Context, state: State) -> None:
    for line in state.lines(None):
        ctx.say(line)


def _next(state: State, commands: Commands) -> list[str]:
    """What comes next: to mend what goes against the place, or else to write it."""
    told = ["Nothing of the project changed."]
    if state.findings.asking:
        flags = place_whys.flags(state.findings)
        told += [
            "Mend once what goes against it, and have it judged again: only what changed is judged "
            "then. Making a statement a question misleads nobody.",
            f"What still stands against the review then takes the person's why: `{commands.write} "
            f"{flags}`",
        ]
    else:
        told.append(f"To write it: `{commands.write}`")
    return told
