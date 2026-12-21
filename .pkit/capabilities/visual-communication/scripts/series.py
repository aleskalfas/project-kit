#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""visual-communication capability — series: make a series, add, move, take out and follow the
rename of a piece in it, write its pins back from the records of exports, and compare a change
with what the default branch holds (DEC-085 points 1, 4 and 6, DEC-017 point 7, DEC-002
points 7 and 9).

A series lists pieces in reading order, in `series/<name>.yaml` in the location, and each
piece's position is where it stands in that list, which the capability derives
(`_lib/series.py`). So a person orders pieces without writing a number:

- `make <series> <piece>...` writes a new series listing the pieces in the order given. It may
  take the name of a piece among them, as a series `pkit` may hold a deck `pkit`.
- `add <series> <piece>` puts a piece into the series, last, or `--after` or `--before` a piece
  it lists.
- `move <series> <piece>` puts a piece it lists `--after` or `--before` another.
- `take-out <series> <piece>` takes a piece out, one the location still holds or one removed.
- `rename <old> <new>` follows a piece's rename, once its folder is renamed, in each series
  that lists it, a pinned entry keeping its pin.
- `write-pins <series>` writes the series' pins back from the records of exports: each final
  piece it lists pinned at the position its version handed out carries, and the pin taken
  off each piece the location holds that is not final. It leaves alone the pin of an entry
  the location lacks, a removed final piece's reserved number, and refuses where the pins
  the records give are out of order, since it mends nothing the records themselves give. A
  pair at one number the records give it writes as they give it, and names where its
  entries lack `shared: true`. Every command keeps an entry's `shared: true` where it stands.
- `compare [--base <ref>]` compares the change, its working tree, with what the default
  branch holds, series by series, and writes nothing (`_lib/series_compare.py`). It fails a
  change that brings a piece's entry to a number where the merge pins another piece's
  entry, and one that takes out a pinned entry no other entry the default branch pins there
  keeps, each naming its way out. The base is `--base`, else `$PKIT_CHECK_BASE`, else the
  default branch, as the backbone resolves it.

Each says which file it wrote and what it did, then the series' pieces in reading order, each
with its position, then what it leaves for a person to mend. It refuses, naming the way out,
before anything is written: a name that breaks a piece's name's shape; a piece the location
lacks, put into a series; a piece a series lists already; a final piece put into a series,
since its files went out with no position to pin; a final or pinned piece moved or taken
out, since its number never moves; a series made under the name of a piece outside it, and
the piece that shares a series' name taken out while the location holds it; an order that
leaves a piece no free number before a later pin, or pins out of order, naming a place that
leaves neither, such as after the later pin; and pins to write back that are those the
series holds already (`_lib/series_writing.py`).

It writes in the location, so where the configuration records none it takes `visual/` and
records it before its first write, or the path `--location` names. A change rewrites the
series' `pieces` alone, every other byte of the file kept. It writes as one change: a write
that fails leaves every file as it was before the run, or names each it could not put back.

Usage:
  pkit visual series make <series> <piece>... [--location <path>]
  pkit visual series add <series> <piece> [--after <piece> | --before <piece>] [--location <path>]
  pkit visual series move <series> <piece> (--after <piece> | --before <piece>) [--location <path>]
  pkit visual series take-out <series> <piece> [--location <path>]
  pkit visual series rename <old> <new> [--location <path>]
  pkit visual series write-pins <series> [--location <path>]
  pkit visual series compare [--base <ref>]

Exit codes:
  0  written; for `compare`, it passed, or compared nothing
  1  refused: nothing is written. Or a write failed: it names the file, and every file is as
     it was before the run, or each it could not put back is named. For `compare`, the change
     fails, or no answer could be read, such as a base that resolves to no commit
  2  a usage error
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))

from _lib import files, location, settled
from _lib import series_compare as sc
from _lib import series_writing as sw
from _lib.root import project_root


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="pkit visual series",
        description=(
            "Make a series, add, move, take out and follow the rename of a piece, and write "
            "the pins back from the records of exports."
        ),
    )
    where = argparse.ArgumentParser(add_help=False)
    where.add_argument("--location", help="the location to take and record, where none is")
    commands = parser.add_subparsers(dest="command", required=True, metavar="<command>")
    make = commands.add_parser(
        "make", parents=[where], help="make a series listing pieces in reading order"
    )
    make.add_argument("series", metavar="<series>", help="the series' name")
    make.add_argument("pieces", nargs="+", metavar="<piece>", help="its pieces, in order")
    add = commands.add_parser("add", parents=[where], help="put a piece into a series")
    _named(add)
    _beside(add, required=False)
    move = commands.add_parser("move", parents=[where], help="move a piece within its series")
    _named(move)
    _beside(move, required=True)
    take_out = commands.add_parser("take-out", parents=[where], help="take a piece out of a series")
    _named(take_out)
    rename = commands.add_parser(
        "rename", parents=[where], help="follow a piece's rename in its series"
    )
    rename.add_argument("old", metavar="<old>", help="the piece's name the series lists")
    rename.add_argument("new", metavar="<new>", help="the name its folder now has")
    write_pins = commands.add_parser(
        "write-pins", parents=[where], help="write a series' pins back from the records of exports"
    )
    write_pins.add_argument("series", metavar="<series>", help="the series' name")
    compare = commands.add_parser(
        "compare", help="compare a change with what the default branch holds, series by series"
    )
    compare.add_argument(
        "--base",
        metavar="<ref>",
        help="the base to compare with, in place of $PKIT_CHECK_BASE or the default branch",
    )
    args = parser.parse_args()
    try:
        if args.command == "compare":
            return _compare(project_root(), args.base)
        return _run(project_root(), args)
    except (
        sw.SeriesRefused,
        settled.Unanswered,
        location.LocationRefused,
        location.GitFailed,
        files.WriteFailed,
        OSError,
    ) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


def _named(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("series", metavar="<series>", help="the series' name")
    parser.add_argument("piece", metavar="<piece>", help="the piece's name")


def _beside(parser: argparse.ArgumentParser, *, required: bool) -> None:
    group = parser.add_mutually_exclusive_group(required=required)
    group.add_argument("--after", metavar="<piece>", help="put it after this piece")
    group.add_argument("--before", metavar="<piece>", help="put it before this piece")


def _run(root: Path, args: argparse.Namespace) -> int:
    where = location.for_writing(root, args.location)
    held = sw.Held.read(root, where.path)
    if args.command == "make":
        planned = [sw.make(held, args.series, args.pieces)]
    elif args.command == "add":
        planned = [sw.add(held, args.series, args.piece, after=args.after, before=args.before)]
    elif args.command == "move":
        planned = [sw.move(held, args.series, args.piece, after=args.after, before=args.before)]
    elif args.command == "take-out":
        planned = [sw.take_out(held, args.series, args.piece)]
    elif args.command == "write-pins":
        planned = [sw.write_pins(held, args.series)]
    else:
        planned = sw.rename(held, args.old, args.new)
    change = files.Change(root)
    said = location.record(change, where)
    sw.write(planned, change)
    if said is not None:
        print(said)
    for line in sw.report(planned):
        print(line)
    return 0


def _compare(root: Path, base: str | None) -> int:
    """Compare the change at `root` with the base the backbone answers, and say what it
    found: each note, each warning and each failure on a line of its own, then the run."""
    found = sc.compare(
        root, location.configured(root) or location.DEFAULT, settled.settled(root, base)
    )
    for note in found.notes:
        print(f"note: {note}")
    for warning in found.warnings:
        print(f"warning: {warning}")
    for fail in found.fails:
        print(f"fails: {fail}")
    print(f"{'passed' if found.passed else 'failed'}: {found.said}")
    return 0 if found.passed else 1


if __name__ == "__main__":
    sys.exit(main())
