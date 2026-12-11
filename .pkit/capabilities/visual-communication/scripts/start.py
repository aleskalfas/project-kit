#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""visual-communication capability — start: start a library of a kind under an owner, the
owners that are new made with it (DEC-084 points 1, 3, 4 and 6).

It takes a place, such as `boardgame/chess/brand`, and writes there the library's first
version, `1.0.0`, not released, and lists it in `libraries/libraries.yaml` from the source
`project` (`_lib/starting.py`). The library's name is the one proposed from its place, such as
`boardgame-chess-brand`, or the one `--name` gives. A brand names as its base the brand the
folders give it: the nearest brand above it, or, for the topmost brand of a chain at any depth,
`standard/brand`, unless `--no-base` asks for none.

A brand it starts above a brand that stays where it lies gives that brand another base by the
folders. Each version of such a brand not released is rewritten to name it, in the start's
diff. A brand with a released version is refused, unless `--switch <brand>` names it, by its
name or its place: then its next major version is started on the new base, not released, and
its released versions stay as they were (`_lib/rebasing.py`).

It writes in the location, so where the configuration records none it takes `visual/` and
records it before its first write, or the path `--location` names. It refuses a place that is
no project's own, under `standard`, of `foundations` or with a reserved word as an owner; a
place that holds a library already; a name taken; a brand whose base the location lacks; and
a released brand that stays whose base the start would change, unswitched. Every check that can
refuse runs before the first write, so a refused run writes nothing, the location included.

Usage:
  pkit visual start <place> [--name <name>] [--no-base] [--switch <brand>]...
                    [--location <path>]

Exit codes:
  0  started
  1  refused: nothing is written. Or a write failed: it names the file, and every file is as
     it was before the run, or each it could not put back is named
  2  a usage error
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))

from _lib import files, libraries, location, rebasing, starting
from _lib.root import project_root


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="pkit visual start",
        description="Start a library of a kind under an owner: its first version, not released.",
    )
    parser.add_argument(
        "place",
        metavar="<place>",
        help="the library's place, its owners then its kind word, such as `acme/brand`",
    )
    parser.add_argument(
        "--name", metavar="<name>", help="the library's name, if not the one its place proposes"
    )
    parser.add_argument(
        "--no-base",
        action="store_true",
        help="a brand with no brand above it builds on none, not on `standard/brand`",
    )
    parser.add_argument(
        rebasing.SWITCH,
        action="append",
        default=[],
        metavar="<brand>",
        dest="switch",
        help="a released brand that stays, whose base the start changes on purpose: its next "
        "major version is started on the new base; repeat for each",
    )
    parser.add_argument("--location", help="the location to take and record, where none is")
    args = parser.parse_args()
    asked = starting.Asked(args.place, args.name, args.no_base, tuple(args.switch))
    try:
        return _start(project_root(), asked, args.location)
    except (
        starting.StartRefused,
        location.LocationRefused,
        location.GitFailed,
        files.WriteFailed,
    ) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


def _start(root: Path, asked: starting.Asked, given: str | None) -> int:
    where = location.for_writing(root, given)
    for line in libraries.unplaced_said(libraries.Held(root, where.path)):
        print(line)
    planned = starting.plan(root, where.path, asked)
    change = files.Change(root)
    said = location.record(change, where)
    starting.write(planned, change)
    if said is not None:
        print(said)
    for line in starting.report(planned):
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
