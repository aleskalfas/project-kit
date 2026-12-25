"""The boot of the system a command runs in, by itself (ADR-103 point 1, "The boot by
itself"; ADR-125 point 2).

A record that stays in the clone, such as an entry in the register of its runs,
keeps the boot it was written in, and a later command compares it with its own:
two systems that share a folder may not see each other's locks, so a lock tells
of a run only within one boot.

`read` gives the boot by a source that reads the same inside the harness's
sandbox and outside it: on Linux the boot's own identity, and on macOS the start
time of the system's first process, since the boot's identity is refused inside
the sandbox there. It needs neither the machine's identity nor a remote.

It is no part of a process's name (`recorded_processes`), and goes on no
tracker: it is not derived for the repository, as a name's parts are.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from project_kit.recorded_processes import System

#: The version of the document `pkit recorded-process boot` prints.
DOCUMENT_VERSION = 1

#: The id of the process the operating system starts first, which runs until the
#: machine stops.
FIRST_PROCESS = 1


@dataclass(frozen=True)
class Boot:
    """The boot a command runs in, one line of text to compare whole, or None with why
    it could not be read."""

    value: str | None
    why: str | None = None

    def document(self) -> dict[str, Any]:
        return {"schema_version": DOCUMENT_VERSION, "boot": self.value, "why": self.why}


def read(system: System) -> Boot:
    """The boot this command runs in. Its text starts with the source's name, so values
    of two sources never compare as one boot."""
    if system.platform == "linux":
        identity = system.space().boot
        if identity is None:
            return Boot(None, "the boot's identity does not read")
        return Boot(f"linux-boot-id:{identity}")
    if system.platform == "darwin":
        first = system.entry(FIRST_PROCESS)
        if first.start is None:
            why = first.why or "the process table gives none"
            return Boot(None, f"the first process's start time does not read: {why}")
        return Boot(f"macos-first-process:{first.start}")
    return Boot(None, f"pkit reads no boot on {system.platform}")
