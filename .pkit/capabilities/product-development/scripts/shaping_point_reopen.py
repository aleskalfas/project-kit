#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — shaping point reopen, `pkit product shaping point reopen <id>
--why [--note] [--person-decided]`: open a settled or set-aside shaping point again on the person's
word, with why, and a note of where it stands (DEC-006 point 2): a state added after its states
before, with who opened it and the moment, the states before kept. Refused for a shaping point the
location does not hold, and one open already. The person's judgement: asked at a terminal, needed
off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common import writes
from _lib.common.model import Record
from _lib.common.writes import Refused
from _lib.records import acting, kinds, recording
from _lib.records.acting import Context
from _lib.records.shaping import shaping, shaping_writes


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product shaping point reopen",
        description="Open a settled or set-aside shaping point again, with why. The person's "
        "judgement: asked at a terminal, needed off one.",
    )
    made.add_argument("id", help="The shaping point's id, such as `bike-repair--sp-004-how-fast`.")
    kinds.WHY.add_flags(made, required=True)
    made.add_argument("--note", help=kinds.SHAPING_POINT.fields["note"].asks)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    note = kinds.SHAPING_POINT.given(args).get("note")
    files = writes.Files(ctx.root, writes.for_writing(ctx.root))
    held = recording.held(files)
    record = shaping_writes.point(held, args.id)
    if shaping_writes.latest_name(record.data) == shaping.OPEN:
        raise Refused(f"the shaping point `{args.id}` is open already")
    entry = {
        shaping.STATE: shaping.OPEN,
        shaping.WHY: why,
        **({shaping.NOTE: note} if note else {}),
    }
    data = shaping_writes.with_state(held, record.data, shaping_writes.stamped(ctx, entry))
    noted = f", noting {shaping_writes.quoted(note)}" if note else ""
    shaping_writes.write(
        ctx,
        files,
        held,
        [Record(record.rel, data)],
        f"Opened the shaping point `{args.id}` again: `{record.rel}`.",
        question=f"Open the shaping point `{args.id}`, "
        f"{shaping_writes.quoted(record.data.get(shaping.QUESTION, ''))}, again, because "
        f"{shaping_writes.quoted(why)}{noted}?",
        decided=args.person_decided,
    )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
