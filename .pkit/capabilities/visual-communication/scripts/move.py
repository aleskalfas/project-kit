#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
#   "uharfbuzz==0.57.0",
#   "fonttools==4.68.0",
#   "uniseg==0.10.1",
# ]
# ///
"""visual-communication capability — move: move a library, or an owner with all it holds, to
another place, keeping every name (DEC-084 points 3, 4 and 6).

It takes what moves and where it goes: a library by its place, such as `acme/parts`, to another
place under the same kind word, such as `games/acme/parts`; or an owner by its owners, such as
`boardgame/chess`, to other owners, such as `chess`, with every library and owner it holds
(`_lib/moving.py`). The folder moves whole. A library's name does not change, so no lock, no
library version, no entry of the list and no written code changes. The places the pieces give
the moved libraries are rewritten, and their references by name stay (`_lib/repointing.py`).
An owner folder the move leaves empty is removed; one that still holds anything stays.

A brand it moves keeps the base its released versions name: a move that would put it under
another is refused, and its versions not released are rewritten to the base the folders give
it at its new place. A brand that stays, whose base the folders give the move changes, is
rewritten where it has no released version and refused where it has one, unless
`--switch <brand>` names it, by its name or its place: then its next major version is started on
the new base, not released, and its released versions stay as they were (`_lib/rebasing.py`).

It prints each file it rewrites as a diff, then writes, in the working tree alone, with nothing
staged, so the person reviews the diff before it lands. `--dry-run` prints the diff and what the
run would do, and writes nothing.

It refuses a source under `standard` or that holds no library; a target with a reserved word as
an owner, under `standard`, of another kind word, or that holds anything already; an owner moved
into one of its own owners; a folder that holds a link; a library a final piece names by its
place, naming those pieces; and a brand whose base the move would change, as above. Every check
that can refuse runs before the first write, so a refused run writes nothing, the location
included.

It writes in the location, so where the configuration records none it takes `visual/` and
records it before its first write, or the path `--location` names.

Usage:
  pkit visual move <source> <target> [--switch <brand>]... [--dry-run] [--location <path>]

Exit codes:
  0  moved, or a dry run that would move
  1  refused: nothing is written. Or a write failed: it names the file, and every file is as it
     was before the run, or each it could not put back is named
  2  a usage error
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))

from _lib import files, libraries, location, moving, rebasing
from _lib.root import project_root

#: What a dry run says after the diff.
WOULD = "dry run: nothing is written, and a run would:"

#: What a run says once the move lies in the working tree.
LEFT = (
    "moved in the working tree alone, with nothing staged: review the diff, and land it as a "
    "change of its own"
)


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="pkit visual move",
        description="Move a library, or an owner with all it holds, to another place.",
    )
    parser.add_argument(
        "source",
        metavar="<source>",
        help="a library's place, such as `acme/parts`, or an owner, such as `boardgame/chess`",
    )
    parser.add_argument(
        "target",
        metavar="<target>",
        help="where it goes: a place under the same kind word, or the owner's new owners",
    )
    parser.add_argument(
        rebasing.SWITCH,
        action="append",
        default=[],
        metavar="<brand>",
        dest="switch",
        help="a released brand that stays, whose base the move changes on purpose: its next "
        "major version is started on the new base; repeat for each",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print the diff and what the run would do, and write nothing",
    )
    parser.add_argument("--location", help="the location to take and record, where none is")
    args = parser.parse_args()
    asked = moving.Asked(args.source, args.target, tuple(args.switch))
    try:
        return _move(project_root(), asked, args.dry_run, args.location)
    except (
        moving.MoveRefused,
        location.LocationRefused,
        location.GitFailed,
        files.WriteFailed,
    ) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


def _move(root: Path, asked: moving.Asked, dry_run: bool, given: str | None) -> int:
    where = location.for_writing(root, given)
    for line in libraries.unplaced_said(libraries.Held(root, where.path)):
        print(line)
    planned = moving.plan(root, where.path, asked)
    for line in moving.diff(planned):
        print(line)
    if dry_run:
        print(WOULD)
        for line in moving.report(planned):
            print(f"  {line}")
        return 0
    change = files.Change(root)
    said = location.record(change, where)
    moving.write(planned, change)
    if said is not None:
        print(said)
    for line in (*moving.report(planned), LEFT):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
