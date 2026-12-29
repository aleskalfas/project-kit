"""What `seats` says of this clone's slots and of the session it runs in (DEC-082 points
7, 8 and 10; [pkit:ADR-100] point 9, "Checked once in each session").

The agent reads its pace with `seats` before its first subagent. So the listing says too
how many of the clone's slots are taken, what holds them, each hold apart with its way out,
and whether the command found the session of the project's harness it runs in. Where it
found none, no command can tell the agent's call from a person's, and the agent keeps its
own count.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

from _lib import processes, register, register_files, register_lines
from _lib.pace import Pace

#: What follows for an agent whose call no command can tell.
OWN_COUNT = (
    "so no command holds the agent's calls to these slots or enters them, and an agent keeps "
    "its own count of what it runs (DEC-082 points 7 and 10)"
)


def show(capability_root: Path, pace: Pace | None, *, run: Callable[..., Any]) -> bool:
    """Print the slots taken and free at ``pace``, None where this clone runs at none until
    its seat is confirmed, what holds them, and whether a session was found. False where
    the register could not be read."""
    folder = register.folder_of(capability_root)
    try:
        count = register.count(folder, run=run)
    except register_files.Unsafe as exc:
        print(
            f"slots: the register of this clone's runs cannot be read: {exc}. Nothing starts on "
            "the agent's call until a person has looked at it."
        )
        print(session_line(processes.session(run=run)))
        return False
    if pace is None:
        print(
            f"slots: {register_lines.slots(count.taken)} taken, and none free until this "
            "clone's seat is confirmed"
        )
    else:
        print(f"slots: {register_lines.taken(count, pace.slots)}")
    for line in [*register_lines.going(count), *register_lines.apart(count, folder)]:
        print(f"  {line}")
    print(session_line(processes.session(run=run)))
    return True


def session_line(session: processes.Session) -> str:
    """Whether the command found the session it runs in, and what follows for the agent."""
    if session.found:
        said = "session: found, so the commands hold the agent's calls to these slots"
        if session.process is None:
            said += (
                f". Its process has no name here ({session.process_why}), so a helper's entry "
                "stands until its lead ends it"
            )
        return f"{said}."
    if session.adapter is None:
        return f"session: none can be looked for ({session.why}), {OWN_COUNT}."
    return f"session: none found ({session.why}), {OWN_COUNT}."
