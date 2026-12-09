#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""visual-communication capability — status: where the visual work lies, and each piece
with its state and its lock, grouped by series (DEC-002 point 1, DEC-003 point 8, DEC-085
points 1 and 2).

Shows the location, and whether a command recorded it in the capability's configuration
or it is the default, `visual/`, not recorded yet; then each piece of the location, with
its state and its lock. A piece is a folder of the location's `pieces/` that holds files,
and its `piece.yaml` says its state and its lock. The files are listed as git sees them.

Where the location holds a series, each series comes first, in name order, its pieces in
reading order, each after its position; an entry whose piece the location lacks says so,
and a pinned one that its number is reserved. A series file that cannot be read as one is
named, for `pkit visual check` to say why. Then come the pieces in no series. The series
are read through `_lib/series.py`.

It only reads, and needs no network.

Usage:
  pkit visual status

Exit codes:
  0  shown, no visual work included
  1  the location cannot be read: the configuration cannot be read, or records a location
     that is refused or whose folder is missing
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))

from _lib import location as loc
from _lib import series as sr
from _lib.copies import DRAFT, final, lock_stays, no_lock
from _lib.files import binding_problem
from _lib.libraries import Held
from _lib.reading import ReadError, read_yaml
from _lib.root import CONFIG, project_root

#: The folder of the location that holds the pieces, one folder each.
PIECES = "pieces"


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="pkit visual status",
        description="Show the location and each piece with its state and its lock.",
    )
    parser.parse_args()
    root = project_root()
    try:
        found = loc.for_reading(root)
        pieces = _pieces(root, found.path) if found is not None else []
    except (loc.LocationRefused, loc.GitFailed) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if found is None:
        print(
            f"location: none — {CONFIG} records none, and `{loc.DEFAULT}/` holds no visual "
            f"work; the first command that writes takes `{loc.DEFAULT}` and records it"
        )
        return 0
    if found.recorded:
        print(f"location: {found.path} (recorded in {CONFIG})")
    else:
        print(
            f"location: {found.path} (the default, not recorded yet; the first command that "
            f"writes there records it in {CONFIG})"
        )
    for line in _listing(root, found.path, dict(pieces)):
        print(line)
    return 0


def _listing(root: Path, location: str, pieces: dict[str, str]) -> list[str]:
    """The pieces, each with what it shows: grouped by series where the location holds one,
    each series' in reading order after their positions, then those in no series."""
    every = sr.read_all(root, location)
    read = {series.name for series in every}
    unread = [name for name in sr.names(root, location) if name not in read]
    if not every and not unread:
        return _pieces_said("pieces", list(pieces.items()))
    lines: list[str] = []
    listed: set[str] = set()
    for series in every:
        lines.append(f"series {series.name}:")
        if not series.entries:
            lines.append("  no piece")
        for entry, at in sr.standing(series):
            listed.add(entry.piece)
            lines.append(f"  {at.text} {entry.piece}: {_entry_said(entry, pieces)}")
    for name in unread:
        rel = sr.file_of(location, name)
        lines.append(f"series file {rel}: not read as a series; `pkit visual check` says why")
    rest = [(name, shown) for name, shown in pieces.items() if name not in listed]
    return lines + _pieces_said("pieces in no series", rest)


def _pieces_said(heading: str, pieces: list[tuple[str, str]]) -> list[str]:
    if not pieces:
        return [f"{heading}: none"]
    return [f"{heading}:", *(f"  {name}: {shown}" for name, shown in pieces)]


def _entry_said(entry: sr.Entry, pieces: dict[str, str]) -> str:
    """What an entry of a series shows: its piece's state and lock, or that the location
    lacks it, its number reserved where it is pinned."""
    if entry.piece in pieces:
        return pieces[entry.piece]
    if entry.pin is not None:
        return "not in the location; its number is reserved, a removed final piece's"
    return "not in the location"


def _pieces(root: Path, location: str) -> list[tuple[str, str]]:
    """Each piece of the location, by name, with its state and its lock in words, each
    version it locks named by its place too, where the location holds it."""
    prefix = f"{location}/{PIECES}/"
    names = sorted(
        {rel[len(prefix) :].split("/")[0] for rel in loc.files(root, f"{location}/{PIECES}")}
    )
    held = Held(root, location)
    return [(name, _piece(root / prefix / name / "piece.yaml", held)) for name in names]


def _piece(path: Path, held: Held) -> str:
    """A piece's state and its lock, from its `piece.yaml`, in words."""
    if not path.is_file():
        return "no piece.yaml"
    try:
        data = read_yaml(path)
    except ReadError as exc:
        return f"piece.yaml cannot be read: {exc}"
    problem = binding_problem(data, "piece")
    if problem is not None:
        return f"piece.yaml {problem}"
    state = str(data.get("state", "no state"))
    if state == DRAFT and data.get("pinned") is True:
        state += ", pinned"
    lock = data.get("lock")
    if isinstance(lock, dict) and lock:
        return f"{state}; lock {held.lock_said(lock)}"
    is_final = final(data, path.parent)
    if lock_stays(data, is_final):
        return f"{state}; no lock ({no_lock(is_final)})"
    return f"{state}; no lock yet (its first render writes one)"


if __name__ == "__main__":
    sys.exit(main())
