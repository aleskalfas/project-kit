#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""lean-business capability — research open: open an idea's research folder, where its research
notes and the evidence records they cite are saved (lean-business DEC-006 point 2).

It creates `<location>/<idea>/research/` with an empty `evidence.yaml`, the folder's evidence
scope, which the evidence capability's schema shapes, and the idea's folder where there is
none, so an early scan of a field needs no goal or canvas first (DEC-001 point 7). Run again,
it changes nothing. Where it is the first command to write in the project's location of
ideas, it records that location, as every first write does (DEC-002 point 1), and it does so
on a folder already open where none is recorded, since `research add` writes only where a
command recorded the location.

Running it is the person's consent, as for `set-location`: the skill runs it on the person's
yes to a batch of research, before any researcher starts, since a researcher has no person
in its conversation to consent to where the ideas live (DEC-006, "Why the coach opens the
folder").

Usage:
  pkit lean research open <idea>

Exit codes:
  0  opened, or open already
  1  refused: nothing was written
  2  usage
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))

from _lib import acting, layout, writes
from _lib.acting import Context
from _lib.writes import Refused

#: The evidence file the folder starts with: the evidence capability's wrapped shape, with
#: no record yet (evidence DEC-002).
EMPTY = "schema_version: 1\nrecords: []\n"


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit lean research open",
        description="Open an idea's research folder, where its research notes and the "
        "evidence they cite are saved. Run again, it changes nothing.",
    )
    made.add_argument("idea", help="The idea's id, which names its folder.")
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    files = writes.Files(ctx.root, writes.for_writing(ctx.root))
    idea = str(args.idea)
    try:
        folder = layout.research_folder(files.location, idea)
    except layout.IdRefused as exc:
        raise Refused(str(exc)) from exc
    evidence = f"{folder}/{layout.EVIDENCE}"
    opened = files.exists(evidence)
    if opened and not files.target.record:
        ctx.say(f"The research folder of `{idea}`, `{folder}/`, is open already: nothing changed.")
        return
    if not opened:
        files.put_text(evidence, EMPTY)
    done = (
        f"The research folder of `{idea}`, `{folder}/`, is open already."
        if opened
        else f"Opened the research folder of `{idea}`, `{folder}/`, with its `{layout.EVIDENCE}`."
    )
    acting.content(
        ctx, files, f"{done} `pkit lean research add {idea} --from <file>` saves a note there."
    )


def main() -> int:
    return acting.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
