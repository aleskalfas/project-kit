"""The part of the probe of a session that tells one process from another by its name
(`probe-session.py names`; ADR-100 point 11's second item).

It names a process it started, ends it, and has another process take its id, which it does by
starting processes until the operating system gives one of them that id. Each name and each
reading is the backbone's.
"""

from __future__ import annotations

import contextlib
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from _probe_ending import cleared_up
from _probe_places import FAIL, NOT_READ, PASS, Fact
from _session_probe_processes import compared, name_of, state_of

#: The longest a process the probe started goes on, should the probe be killed first.
LIMIT_SECONDS = 3600
#: Linux gives the next process the id after this one. Root in the process space may set it.
LAST_PID = Path("/proc/sys/kernel/ns_last_pid")
#: The system's own program, never a stand-in earlier on the PATH that ends at once.
SLEEP = "/bin/sleep"
#: How often the search for an id looks at the clock.
STARTS_BETWEEN_LOOKS = 500


def started_with_id(wanted: int, seconds: float) -> tuple[int | None, int]:
    """Start processes until one is given the id `wanted`: that process, which goes on until it
    is ended, or None after `seconds`, with how many were started. Each is spawned, since the
    probe's own forks grow slower with their number on macOS."""
    end = time.monotonic() + seconds
    count = 0
    while True:
        if count % STARTS_BETWEEN_LOOKS == 0:
            if time.monotonic() >= end:
                return None, count
            with contextlib.suppress(OSError):  # only on Linux, and only where root may
                LAST_PID.write_text(str(wanted - 1), encoding="ascii")
        child = os.posix_spawn(SLEEP, ["sleep", str(LIMIT_SECONDS)], {})
        count += 1
        if child == wanted:
            return child, count
        end_child(child)


def end_child(pid: int) -> None:
    with contextlib.suppress(ProcessLookupError):
        os.kill(pid, signal.SIGKILL)
    with contextlib.suppress(ChildProcessError):
        os.waitpid(pid, 0)


def verdict(answer: str, wanted: str) -> str:
    return PASS if answer == wanted else FAIL


def judge_names(pkit: list[str], seconds: float) -> list[Fact]:
    """Each fact about a process's name, the search for an ended process's id given `seconds`."""
    with cleared_up() as clearing:
        sleep = f"import time; time.sleep({LIMIT_SECONDS})"
        first = subprocess.Popen([sys.executable, "-c", sleep], stdin=subprocess.DEVNULL)
        clearing.callback(first.wait)
        clearing.callback(first.kill)
        name, why = name_of(pkit, first.pid)
        again, _ = name_of(pkit, first.pid)
        if name is None or again is None:
            return [(FAIL, "the backbone names a process", why or "no reason given")]
        facts: list[Fact] = []

        def add(says: str, seen: tuple[str, str], wanted: str) -> None:
            facts.append((verdict(seen[0], wanted), says, ": ".join(seen)))

        add("two reads of one process give one name", compared(pkit, name, again), "one")
        add("a process that goes on reads as running", state_of(pkit, name), "running")
        first.kill()
        first.wait()
        add("the same name reads as ended once it has ended", state_of(pkit, name), "ended")

        says = "it still reads as ended once another process has its id"
        other, count = started_with_id(first.pid, seconds)
        if other is None:
            facts.append((NOT_READ, says, f"none of {count} processes was given the id"))
            return facts
        clearing.callback(end_child, other)
        add(says, state_of(pkit, name), "ended")
        its_name, why = name_of(pkit, other)
        if its_name is None:
            facts.append((FAIL, "the backbone names that other process", why or "no reason given"))
            return facts
        add(
            "that other process, by its own name, reads as running",
            state_of(pkit, its_name),
            "running",
        )
        add("the two names name two processes", compared(pkit, name, its_name), "two")
        return facts
