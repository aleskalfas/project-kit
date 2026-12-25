"""The lock a caller passes the run command, held until the command ends (ADR-125 point 1).

A run of the review or the drift command holds a lock on a file beside its
entry in the register of a clone's runs, and passes it to the run command of
each reviewer or fixer it starts, by a descriptor that command inherits. A later
command that cannot read those processes tries the lock: taken, the run goes on.

`hold` takes that lock here. Nothing releases it: the operating system does as
the command ends, however it ends. No process the command starts gets the
descriptor, so none holds the lock once the command has ended.

The lock is `flock`'s, which belongs to the open file and not to a process. So
the caller and each run command it passes the descriptor to hold one lock, and
it is free only once the last of them has ended.
"""

from __future__ import annotations

import fcntl
import os
import stat


class CannotHold(Exception):
    """The lock at a descriptor cannot be held, with why."""


def hold(descriptor: int) -> None:
    """Hold the lock of the file the caller passed at `descriptor` until this process
    ends, and keep the descriptor from every program it starts. Never waits.
    Raises `CannotHold` where the caller passed no regular file there, or where
    the lock cannot be taken, as where a run the caller is no part of holds it."""
    try:
        mode = os.fstat(descriptor).st_mode
        # A descriptor this process opened itself is not inheritable (PEP 446), so
        # one that is not came from no caller.
        passed = os.get_inheritable(descriptor)
    except OSError:
        mode, passed = 0, False
    if not passed:
        raise CannotHold(f"the caller passed no file at descriptor {descriptor}")
    if not stat.S_ISREG(mode):
        raise CannotHold(f"what the caller passed at descriptor {descriptor} is no regular file")
    os.set_inheritable(descriptor, False)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError as exc:
        raise CannotHold("another run holds it") from exc
    except OSError as exc:
        raise CannotHold(f"the system did not give it: {exc.strerror}") from exc
