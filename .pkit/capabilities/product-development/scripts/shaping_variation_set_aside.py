#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — shaping variation set-aside, `pkit product shaping variation
set-aside <id> --why [--person-decided]`: set a variation that is tried aside on the person's word,
with why (DEC-006 point 4): a state added after its states before, with who set it aside and the
moment. Its shaping points stay as they are, and it may be tried again, or split off as a product of
its own, from its whole skeleton as it stood at this moment (point 6). Refused for a variation the
location does not hold, and one that is not tried. The person's judgement: asked at a terminal,
needed off one."""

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
        prog="pkit product shaping variation set-aside",
        description="Set a variation aside, with why. It may be tried again, or split off later. "
        "The person's judgement: asked at a terminal, needed off one.",
    )
    made.add_argument("id", help="The variation's id, such as `bike-repair--va-001-repair-van`.")
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    files = writes.Files(ctx.root, writes.for_writing(ctx.root))
    held = recording.held(files)
    record = shaping_writes.variation(held, args.id)
    state = shaping_writes.latest_name(record.data)
    if state != shaping.TRIED:
        raise Refused(
            f"the variation `{args.id}` is {shaping.called(state)}, and only one tried is set aside"
        )
    entry = {shaping.STATE: shaping.SET_ASIDE, shaping.WHY: why}
    data = shaping_writes.with_state(held, record.data, shaping_writes.stamped(ctx, entry))
    shaping_writes.write(
        ctx,
        files,
        held,
        [Record(record.rel, data)],
        f"Set the variation `{args.id}` aside: `{record.rel}`. It may be tried again, or split "
        f"off as a product of its own.",
        question=f"Set the variation `{args.id}`, "
        f"{shaping_writes.quoted(record.data.get(shaping.IDEA, ''))}, aside, because "
        f"{shaping_writes.quoted(why)}?",
        decided=args.person_decided,
    )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
