"""Whether a command can show that a process is the one its harness session runs in
(ADR-103 point 5).

A harness gives its session's process by an id of its own process space. Inside a
sandbox with another space, another process may hold that id. So a command takes the
process for its session's only where it descends from it, the process runs the program
the harness names, and it is not the first of its space, which every command in a
sandbox descends from. A session's name, a reading by the id alone (ADR-103 point 4) and
a helper's entry in the register of a clone's runs (ADR-125 point 3) all rest on it.
"""

from __future__ import annotations

import os

from project_kit.recorded_processes import System
from project_kit.system_boot import FIRST_PROCESS


def why_not_shown(pid: int, program: str, system: System) -> str | None:
    """Why this command cannot show that the process ``pid``, which the harness says runs
    ``program``, is its session's, or None where it can."""
    if pid == FIRST_PROCESS:
        return (
            f"process {pid} is the first of this command's process space, which is never taken "
            "for a session's"
        )
    why = _why_no_descent(pid, system)
    if why is not None:
        return why
    runs = system.program(pid)
    if runs is None:
        return f"the program process {pid} runs could not be read"
    if runs != os.path.realpath(program):
        return f"process {pid} runs another program than the one the harness names"
    return None


def _why_no_descent(ancestor: int, system: System) -> str | None:
    """Why this command is not seen to descend from the process ``ancestor``, or None
    where it does."""
    pid = system.own_pid()
    passed: set[int] = set()
    # An id taken again while the chain is read could lead it round.
    while pid > FIRST_PROCESS and pid not in passed:
        passed.add(pid)
        parent = system.entry(pid).parent
        if parent is None:
            return f"the parent of process {pid} could not be read"
        if parent == ancestor:
            return None
        pid = parent
    return f"this command does not descend from process {ancestor}"
