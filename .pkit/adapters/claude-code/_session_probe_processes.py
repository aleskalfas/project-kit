"""How the probe of a session names processes and tells what a command runs under
(`probe-session.py`).

A process is named and read by the backbone's own commands, never here, and so is whether a
command shows that a process is its session's (ADR-125 point 3). What a process descends from
is read here from the operating system too, so the probe tells the session it started from
another without the backbone's word.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from _probe_places import call_pkit

#: Where the harness names its session's process, as `session.yaml` declares.
PROCESS_ENV = "CLAUDE_PID"

#: The first process of a process space, which descends from none in it.
FIRST_PROCESS = 1

PROC = Path("/proc")


# ---- through the backbone ------------------------------------------------------------------


def session_document(pkit: list[str]) -> dict[str, Any]:
    """What `pkit harness session` says here."""
    text, why = call_pkit(pkit, "harness", "session", "--json")
    if text is None:
        return {"found": None, "why": why, "process": None, "process_why": why}
    return json.loads(text)


def name_of(pkit: list[str], pid: int) -> tuple[str | None, str | None]:
    """The name the backbone gives the process `pid` from here, or None with why."""
    text, why = call_pkit(
        pkit, "recorded-process", "name", "--json", given=json.dumps({"ids": [pid]})
    )
    if text is None:
        return None, why
    [named] = json.loads(text)["names"]
    return named["name"], named["why"]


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
