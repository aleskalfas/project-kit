"""Whether selection is on, read from the switch kept with the selector (ADR-114 points 7 to 9).

The switch is `switch.json`, beside this module, and the selector reads its own copy,
the base's. It holds `{"selection": "off"}`, or, once planted faults have proven the
selector, `{"selection": "on", "proven": "<digest>"}`. The digest covers the files the
proof proved: the selector, its run-all cases, the recorder and the traced run's
workflow, as the commit holds them (`proven_digest`). A change to any of them leaves
the digest behind, so selection is off again until a change sets it on anew with the
proof's new digest. The proof command prints the digest to write.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

#: The tree the selector lies in: in CI, the base's.
ROOT = Path(__file__).resolve().parents[2]

SWITCH = "scripts/suite_selection/switch.json"

#: The files the proof proves, by the folders and files that hold them.
PROVEN = (
    "scripts/suite_selection",
    "tests/reach",
    ".github/workflows/test-reach.yml",
)

DIGEST_FORMAT = "pkit-selection-proof 1"

ON, OFF = "on", "off"


class Unreadable(Exception):
    """The switch, or what it covers, cannot be read, and why."""


@dataclass(frozen=True)
class Switch:
    """Whether selection is on, and why not where it is off."""

    on: bool
    why: str


def read(root: Path = ROOT, commit: str = "HEAD") -> Switch:
    """The switch at `commit` of `root`, checked against the digest of what the proof
    covers there."""
    try:
        said = json.loads(_git(root, "show", f"{commit}:{SWITCH}"))
    except ValueError as exc:
        raise Unreadable(f"{SWITCH} is not JSON") from exc
    held = cast("Mapping[str, Any]", said) if isinstance(said, Mapping) else {}
    selection = held.get("selection")
    if selection == OFF:
        return Switch(False, "selection is off: planted faults have not proven the selector yet")
    if selection != ON:
        raise Unreadable(f"{SWITCH} says neither `on` nor `off`")
    proven = held.get("proven")
    if proven != proven_digest(root, commit):
        return Switch(
            False,
            "the selector, its run-all cases, the recorder or the traced run's workflow "
            "changed since planted faults proved them, so selection is off until a proof "
            "passes again",
        )
    return Switch(True, "selection is on")


def proven_digest(root: Path = ROOT, commit: str = "HEAD") -> str:
    """The digest of each file the proof covers, as `commit` holds it: its mode, its
    path and its blob, the switch itself left out."""
    listed = _git(root, "ls-tree", "-r", "--full-tree", commit, "--", *PROVEN)
    hashed = hashlib.sha256(f"{DIGEST_FORMAT}\n".encode())
    for line in sorted(listed.splitlines()):
        meta, _, path = line.partition("\t")
        if path == SWITCH:
            continue
        mode, _kind, blob = meta.split()
        hashed.update(f"{mode} {blob} {path}\n".encode())
    return f"sha256:{hashed.hexdigest()}"


def set_at(root: Path = ROOT, commit: str = "HEAD") -> str:
    """The newest commit, up to `commit`, that wrote the switch."""
    found = _git(root, "log", "-1", "--format=%H", commit, "--", SWITCH).strip()
    if not found:
        raise Unreadable(f"no commit up to {commit} wrote {SWITCH}")
    return found


def _git(root: Path, *args: str) -> str:
    try:
        done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=False)
    except OSError as exc:
        raise Unreadable(f"git could not be run: {exc}") from exc
    if done.returncode != 0:
        raise Unreadable(f"git {args[0]} failed: {done.stderr.strip()}")
    return done.stdout
