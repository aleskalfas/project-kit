#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — shaping point set-aside, `pkit product shaping point set-aside
<id> --why [--person-decided]`: set a shaping point aside on the person's word, with why the
question, or the idea it stood for, is dropped (DEC-006 point 2): a state added after its states
before, with who set it aside and the moment. It stays, with its path, and rests on nothing: a
replacing point set aside gives the skeleton point back to its variation. Refused for a shaping
point the location does not hold, and one set aside already. The person's judgement: asked at a
terminal, needed off one."""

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
        prog="pkit product shaping point set-aside",
        description="Set a shaping point aside, with why. It stays, with its path. The person's "
        "judgement: asked at a terminal, needed off one.",
    )
    made.add_argument("id", help="The shaping point's id, such as `bike-repair--sp-004-how-fast`.")
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    files = writes.Files(ctx.root, writes.for_writing(ctx.root))
    held = recording.held(files)
    record = shaping_writes.point(held, args.id)
    if shaping_writes.latest_name(record.data) == shaping.SET_ASIDE:
        raise Refused(f"the shaping point `{args.id}` is set aside already")
    entry = {shaping.STATE: shaping.SET_ASIDE, shaping.WHY: why}
    data = shaping_writes.with_state(held, record.data, shaping_writes.stamped(ctx, entry))
    shaping_writes.write(
        ctx,
        files,
        held,
        [Record(record.rel, data)],
        f"Set the shaping point `{args.id}` aside: `{record.rel}`.",
        question=f"Set the shaping point `{args.id}`, "
        f"{shaping_writes.quoted(record.data.get(shaping.QUESTION, ''))}, aside, because "
        f"{shaping_writes.quoted(why)}?",
        decided=args.person_decided,
    )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
