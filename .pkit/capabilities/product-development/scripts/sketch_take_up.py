#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — sketch take-up, `pkit product sketch take-up <id> --why
[--person-decided]`: take a sketch that is set aside up again on the person's word, with why, who
and the moment (DEC-007 point 1). It may be drawn again, and needs a look where what it was drawn
from changed, meanwhile or before, which the command says. Refused for a sketch the location does
not hold, and one not set aside. The person's word: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common import ids
from _lib.records import acting, kinds, recording
from _lib.records.acting import Context
from _lib.records.shaping.shaping_writes import quoted
from _lib.sketches import sketch_decided


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product sketch take-up",
        description="Take a sketch that is set aside up again, with why. The person's word: asked "
        "at a terminal, needed off one.",
        epilog="Example: pkit product sketch take-up bike-repair--sk-001-booking-screen --why "
        "'Riders asked for the screen after all'",
    )
    made.add_argument("id", help="The sketch's id, such as `bike-repair--sk-001-booking-screen`.")
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    with recording.acting_on(ctx.root, args.id, ids.SKETCH_NAMESPACE) as acted:
        data = sketch_decided.taken_up(ctx, acted.id, acted.record.data, why)
        acted.files.put(acted.record.rel, data)
        acting.act(
            ctx,
            acted.files,
            f"Took the sketch `{acted.id}` up again: `{acted.record.rel}`.",
            question=f"Take the sketch `{acted.id}` up again, because {quoted(why)}?",
            decided=args.person_decided,
        )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
