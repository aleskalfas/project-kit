"""The merged heads a clone recorded as it landed them (ADR-113 point 2; ADR-061 point 1).

When the backbone's deletion of a merged pull request's head branch reads the pull
request merged at the head its caller names, it records that head in the clone it runs
in, whether it then deletes the branch, finds it gone or keeps it. The clone's cleanup
reads the record to tell a worktree finished: its branch's tip is the recorded head or
an ancestor of it, so every commit on the branch merged.

The record is a reference of pkit's own, `refs/pkit/merged/<branch>`, `<branch>` being
the head branch's name on the hosting service. It is written with a reflog entry, whose
time is when it was recorded, which the cleanup reads to delete a record 90 days after
it was written. A reference git refuses, as where its name clashes as a folder with
another record's (`fix` beside `fix/one`), records nothing and is a warning: the
deletion's outcome stands.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

#: Where the records live, one reference for each head branch's name.
PREFIX = "refs/pkit/merged/"


@dataclass(frozen=True)
class MergedHead:
    """One record: the head branch's name, the head it merged at, and when it was
    recorded, in seconds since the epoch (None where its reflog does not say)."""

    branch: str
    head: str
    recorded_at: int | None


def record(cwd: Path, branch: str, head: str) -> str | None:
    """Record that `branch` merged at `head` in the clone `cwd` lies in. None once
    recorded; otherwise git's reason, for a warning, and nothing recorded."""
    if not branch or not head:
        return "no head branch or head to record"
    try:
        completed = subprocess.run(
            [
                "git",
                "update-ref",
                "--create-reflog",
                "-m",
                f"pkit: {branch} merged at {head}",
                f"{PREFIX}{branch}",
                head,
            ],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:
        return f"git could not be run: {exc}"
    if completed.returncode != 0:
        said = completed.stderr.strip().splitlines()
        return said[0] if said else f"git exited {completed.returncode}"
    return None


def read(cwd: Path) -> dict[str, MergedHead]:
    """Every record of the clone `cwd` lies in, by its branch's name."""
    try:
        listed = subprocess.run(
            ["git", "for-each-ref", "--format=%(refname)%09%(objectname)", PREFIX],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return {}
    if listed.returncode != 0:
        return {}
    common = _common_dir(cwd)
    found: dict[str, MergedHead] = {}
    for line in listed.stdout.splitlines():
        name, _, head = line.partition("\t")
        branch = name.removeprefix(PREFIX)
        when = _recorded_at(common, name) if common is not None else None
        found[branch] = MergedHead(branch, head, when)
    return found


def delete(cwd: Path, branch: str, head: str) -> bool:
    """Delete the record of `branch`, only while it still names `head`."""
    try:
        completed = subprocess.run(
            ["git", "update-ref", "-d", f"{PREFIX}{branch}", head],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return False
    return completed.returncode == 0


def _common_dir(cwd: Path) -> Path | None:
    try:
        completed = subprocess.run(
            ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
            cwd=cwd,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return None
    text = completed.stdout.strip()
    return Path(text) if completed.returncode == 0 and text else None


def _recorded_at(common: Path, refname: str) -> int | None:
    """When the reference `refname` was last written, from its reflog's last line:
    `<old> <new> <who> <email> <seconds> <zone>\\t<message>`."""
    try:
        lines = (common / "logs" / refname).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return None
    if not lines:
        return None
    head, _, _ = lines[-1].partition("\t")
    parts = head.split()
    try:
        return int(parts[-2])
    except (IndexError, ValueError):
        return None
