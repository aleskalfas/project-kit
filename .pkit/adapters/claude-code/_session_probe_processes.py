"""How the probe of a session names processes and tells what a command runs under
(`probe-session.py`).

A process is named and read by the backbone's own commands, never here. What a command
descends from, and the program a process runs, are read from the operating system, since the
backbone does not read them yet (ADR-125 point 3).
"""

from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from _probe_places import call_pkit

#: Where the harness names its session's process, as `session.yaml` declares.
PROCESS_ENV = "CLAUDE_PID"

#: DRAFT, for `session.yaml`: where the harness names the program its session's process runs.
#: With it a command shows that the process is the harness's by more than its id (ADR-125
#: point 3). The backbone reads no such key yet, and refuses one it does not know:
#:
#:     process:
#:       variable: CLAUDE_PID
#:       program_variable: CLAUDE_CODE_EXECPATH
PROGRAM_ENV = "CLAUDE_CODE_EXECPATH"

#: The first process of a process space, which every command in a sandbox descends from, so it
#: never counts as the session's.
FIRST_PROCESS = 1

PROC = Path("/proc")
PATH_BYTES = 4096


# ---- through the backbone ------------------------------------------------------------------


def session_document(pkit: list[str], pid: int | None = None) -> dict[str, Any]:
    """What `pkit harness session` says here, or, with `pid`, what it says of that process as
    the session's, which is how the backbone gives a process's name."""
    env = None if pid is None else {**os.environ, PROCESS_ENV: str(pid)}
    text, why = call_pkit(pkit, "harness", "session", "--json", env=env)
    if text is None:
        return {"found": None, "why": why, "process": None, "process_why": why}
    return json.loads(text)


def name_of(pkit: list[str], pid: int) -> tuple[str | None, str | None]:
    """The name the backbone gives the process `pid` from here, or None with why."""
    document = session_document(pkit, pid)
    return document["process"], document["process_why"] or document["why"]


def state_of(pkit: list[str], name: str) -> tuple[str, str]:
    """Whether the backbone reads the named process as running or ended from here, and why."""
    text, why = call_pkit(
        pkit, "recorded-process", "read", "--json", given=json.dumps({"names": [name]})
    )
    if text is None:
        return "not read", why
    [answer] = json.loads(text)["answers"]
    return answer["state"], answer["why"]


def compared(pkit: list[str], left: str, right: str) -> tuple[str, str]:
    """Whether the backbone takes two names for one process, and why."""
    text, why = call_pkit(
        pkit, "recorded-process", "compare", "--json", given=json.dumps({"pairs": [[left, right]]})
    )
    if text is None:
        return "not read", why
    [pair] = json.loads(text)["pairs"]
    return pair["answer"], pair["why"]


# ---- from the operating system -------------------------------------------------------------


def parent_of(pid: int) -> int | None:
    if sys.platform == "linux":
        try:
            stat = (PROC / str(pid) / "stat").read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None
        return int(stat.rpartition(")")[2].split()[1])
    try:
        done = subprocess.run(
            ["/bin/ps", "-o", "ppid=", "-p", str(pid)], capture_output=True, text=True, timeout=10
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return int(done.stdout) if done.stdout.strip().isdigit() else None


def program_of(pid: int) -> str | None:
    """The program the process `pid` runs, by its real path."""
    if sys.platform == "linux":
        try:
            return os.readlink(PROC / str(pid) / "exe")
        except OSError:
            return None
    path = ctypes.create_string_buffer(PATH_BYTES)
    if ctypes.CDLL(None).proc_pidpath(pid, path, PATH_BYTES) <= 0:
        return None
    return os.path.realpath(os.fsdecode(path.value))


def ancestors(pid: int) -> list[int] | None:
    """The processes `pid` descends from, the nearest first, up to the first of this process
    space, or None where one could not be read."""
    chain: list[int] = []
    while pid != FIRST_PROCESS:
        parent = parent_of(pid)
        if parent is None:
            return None
        if parent == 0:  # its parent lies outside this process space
            break
        chain.append(parent)
        pid = parent
    return chain


def descent(declared: int | None, program: str | None) -> tuple[bool | None, str]:
    """Whether this command can show that the process `declared` is the session's: it descends
    from it, it is no first process, and it runs `program`. None where it cannot be read."""
    if declared is None:
        return False, "no process is declared"
    chain = ancestors(os.getpid())
    if chain is None:
        return None, "what the command descends from could not be read"
    if declared == FIRST_PROCESS or declared not in chain:
        return False, "the command does not descend from the declared process"
    if not program:
        return False, f"`{PROGRAM_ENV}` names no program"
    runs = program_of(declared)
    if runs is None:
        return None, "the program the declared process runs could not be read"
    if runs != os.path.realpath(program):
        return False, "the declared process runs another program than the one named"
    return True, "the command descends from it, and it runs the program named"
