"""The files a change adds, changes and removes, from one commit to another (ADR-114 point 3).

The change is every file that differs between the map's commit and the merge the run
tests. A rename is a removal and an addition, so git is asked for no renames. Each
file keeps its mode on either side, so a file made executable reads as one.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

ADDED, CHANGED, REMOVED = "added", "changed", "removed"

#: The mode git gives an executable file, and one it gives a symbolic link.
EXECUTABLE = "100755"
LINK = "120000"

_STATUS = {"A": ADDED, "M": CHANGED, "T": CHANGED, "D": REMOVED}


class Unknown(Exception):
    """The change cannot be told, and why."""


@dataclass(frozen=True)
class Changed:
    """A file the change adds, changes or removes, and its mode on either side, `""`
    where that side holds none."""

    path: str
    how: str
    old_mode: str = ""
    new_mode: str = ""

    @property
    def executable(self) -> bool:
        return EXECUTABLE in (self.old_mode, self.new_mode)


def between(repository: Path, since: str, until: str) -> list[Changed]:
    """Each file that differs between `since` and `until` in `repository`."""
    try:
        done = subprocess.run(
            ["git", "diff", "--raw", "--no-renames", "-z", since, until, "--"],
            cwd=repository,
            capture_output=True,
            check=False,
        )
    except OSError as exc:
        raise Unknown(f"git could not be run: {exc}") from exc
    if done.returncode != 0:
        said = done.stderr.decode("utf-8", "replace").strip().splitlines()
        raise Unknown(
            f"git cannot tell the change from {since[:12]} to {until[:12]}"
            + (f": {said[-1]}" if said else "")
        )
    return parse_raw(done.stdout.decode("utf-8", "surrogateescape"))


def holds(repository: Path, older: str, newer: str) -> bool:
    """Whether `newer` holds `older`, being it or one of its descendants, in `repository`."""
    done = subprocess.run(
        ["git", "merge-base", "--is-ancestor", older, newer],
        cwd=repository,
        capture_output=True,
        check=False,
    )
    return done.returncode == 0


def parse_raw(output: str) -> list[Changed]:
    """The files `git diff --raw --no-renames -z` lists."""
    fields = output.split("\0")
    found: list[Changed] = []
    at = 0
    while at + 1 < len(fields) and fields[at]:
        meta, path = fields[at], fields[at + 1]
        parts = meta.lstrip(":").split()
        if len(parts) != 5 or parts[4][:1] not in _STATUS:
            raise Unknown(f"git listed a change this reader does not know: {meta!r}")
        old_mode, new_mode, how = parts[0], parts[1], _STATUS[parts[4][:1]]
        found.append(
            Changed(
                path,
                how,
                "" if how == ADDED else old_mode,
                "" if how == REMOVED else new_mode,
            )
        )
        at += 2
    return found
