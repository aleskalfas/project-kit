"""Ending what is left of a working run and of its checks, and saying whether nothing is
(ADR-073 point 1, ADR-100 point 2).

Before the kept clone is checked, no process of the run may be left that could write in it.
`remember` writes what identifies the run, before anything of it starts, in the folder of
the run's record. `end_all` reads that, ends each process it confirms as the run's, and
answers True only once a whole walk of the processes finds none.

**A process is the run's** where one of these holds, each of which no other run's process
meets, since the clone's path and the run's id are random:

- its sandbox mounts the clone: every process of a sandbox the run's shell or a check ran in;
- its environment carries the run's id as the marker of a run: the harness, its hooks, and
  what they started outside a sandbox;
- its command line names a file of the folder the run's settings lie in: the harness and
  the sandbox runtime, whatever became of their environment;
- it descends from one of those.

**It fails closed.** It answers False where it cannot tell: on a platform but Linux, from
another process namespace than the run's, or where a process hides what it is, in a
namespace of its own, started after the run, and no readable parent of it in there shows
that it is another program's.

It imports the standard library, Python 3.9's, as the runner.
"""

from __future__ import annotations

import contextlib
import json
import os
import signal
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any, NamedTuple

PROC = Path("/proc")

#: The file, in the folder of the run's settings, that holds what identifies the run.
IDENTITY = "sandbox.json"

#: How often the processes are walked before the runner gives up, and how long between.
ROUNDS = 40
PAUSE_SECONDS = 0.1

_PARENT_FIELD, _START_FIELD, _STATE_FIELD = 4, 22, 3
_EXITED = frozenset("ZXx")


class Identity(NamedTuple):
    """What tells the run's processes: its marker and its clone; the boot and the process
    namespace it started in; and its runner's start, before which no process of it began."""

    marker: str
    clone: str
    boot: str
    namespace: str
    since: int


class _Process(NamedTuple):
    """One process as the system shows it. `own` is whether it is the run's by what it
    shows, None where it hides that; `nested` whether it has a namespace of its own."""

    pid: int
    parent: int
    start: int
    nested: bool
    own: bool | None


def remember(folder: Path, marker: str, clone: str, proc: Path = PROC) -> None:
    """Write what identifies the run into *folder*, before anything of it starts. Raises
    `OSError` or `ValueError` where the system does not give it."""
    identity = Identity(
        marker,
        os.path.realpath(clone),
        _boot(proc),
        os.readlink(proc / "self" / "ns" / "pid"),
        _numbers(proc, "self")[1],
    )
    (folder / IDENTITY).write_text(json.dumps(identity._asdict()), encoding="utf-8")


def end_all(
    folder: Path,
    proc: Path = PROC,
    platform: str = sys.platform,
    kill: Callable[[int, int], None] = os.kill,
) -> bool:
    """End every process of the run whose settings lie in *folder*, and say whether none is
    left. Where the folder holds no identity, nothing of the run was started."""
    if not platform.startswith("linux"):
        return False
    try:
        text = (folder / IDENTITY).read_text(encoding="utf-8")
    except FileNotFoundError:
        return True
    except OSError:
        return False
    try:
        identity = Identity(**json.loads(text))
        if _boot(proc) != identity.boot:
            return True  # the machine started again since, and ended them all
        if os.readlink(proc / "self" / "ns" / "pid") != identity.namespace:
            return False
        for _ in range(ROUNDS):
            left, unsure = _members(identity, str(folder), proc)
            if not left and not unsure:
                return True
            for pid in left:
                with contextlib.suppress(ProcessLookupError):
                    kill(pid, signal.SIGKILL)
            time.sleep(PAUSE_SECONDS)
    except (OSError, ValueError, TypeError):
        pass
    return False


def _members(identity: Identity, folder: str, proc: Path) -> tuple[list[int], list[int]]:
    """The processes of the run that live, and those that cannot be told."""
    processes = {
        found.pid: found
        for name in os.listdir(proc)
        if name.isdigit()
        for found in [_process(int(name), identity, folder, proc)]
        if found is not None
    }
    spared = _line_of(os.getpid(), processes)
    left: list[int] = []
    unsure: list[int] = []
    for pid, process in processes.items():
        if pid in spared:
            continue
        line = [processes[each] for each in _line_of(pid, processes)]
        if any(each.own for each in line if each.pid not in spared):
            left.append(pid)
        elif process.own is None and process.nested:
            # A sandbox's processes lie below the one that made its namespace, which shows
            # what it is unless it hides too.
            if all(each.own is None for each in line if each.nested):
                unsure.append(pid)
    return left, unsure


def _line_of(pid: int, processes: dict[int, _Process]) -> list[int]:
    """The process and each of its parents, as far as they are known."""
    line: list[int] = []
    while pid in processes and pid not in line:
        line.append(pid)
        pid = processes[pid].parent
    return line


def _process(pid: int, identity: Identity, folder: str, proc: Path) -> _Process | None:
    """The process *pid*, or None where it ended, or began before the run did."""
    try:
        parent, start, state = _numbers(proc, str(pid))
        nested = _nested(proc / str(pid))
    except (FileNotFoundError, ProcessLookupError):
        return None
    if state in _EXITED:
        return None
    if start < identity.since:
        return _Process(pid, parent, start, nested, False)
    return _Process(pid, parent, start, nested, _is_own(proc / str(pid), identity, folder))


def _is_own(process: Path, identity: Identity, folder: str) -> bool | None:
    """Whether what the process shows makes it the run's, None where it shows too little."""
    hidden = False
    marker = os.fsencode(f"PKIT_AGENT_RUN={identity.marker}")
    for read in (
        lambda: marker in (process / "environ").read_bytes().split(b"\0"),
        lambda: _names_a_file_of(folder, (process / "cmdline").read_bytes()),
        lambda: _mounts(identity.clone, (process / "mountinfo").read_bytes()),
    ):
        try:
            if read():
                return True
        except (FileNotFoundError, ProcessLookupError):
            return False
        except OSError:
            hidden = True
    return None if hidden else False


def _names_a_file_of(folder: str, command_line: bytes) -> bool:
    inside = os.fsencode(folder) + b"/"
    return any(word.startswith(inside) for word in command_line.split(b"\0"))


def _mounts(clone: str, mounts: bytes) -> bool:
    """Whether the process's own view of the files mounts the clone, as a sandbox that lets
    its commands write there does. The system writes a space in a path as an escape."""
    wanted = os.fsencode(clone)
    for line in mounts.splitlines():
        fields = line.split(b" ")
        if len(fields) > 4:
            place = fields[4].replace(b"\\040", b" ")
            if place == wanted or place.startswith(wanted + b"/"):
                return True
    return False


def _nested(process: Path) -> bool:
    """Whether the process has an id in a process namespace below this one."""
    for line in (process / "status").read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("NSpid:"):
            return len(line.split()) > 2
    return False


def _numbers(proc: Path, name: str) -> tuple[int, int, str]:
    """The process's parent, its start in the system's ticks, and its state."""
    text = (proc / name / "stat").read_text(encoding="utf-8", errors="replace")
    fields: list[Any] = text.rpartition(")")[2].split()
    offset = _STATE_FIELD
    return (
        int(fields[_PARENT_FIELD - offset]),
        int(fields[_START_FIELD - offset]),
        fields[0],
    )


def _boot(proc: Path) -> str:
    return (proc / "sys/kernel/random/boot_id").read_text(encoding="utf-8").strip()
