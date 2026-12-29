#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — sketch set-aside, `pkit product sketch set-aside <id> --why
[--person-decided]`: set a sketch aside on the person's word, with why, who and the moment (DEC-007
point 1). It stays, with every version, takes no new one, and is never said to need a look, until
the person takes it up again. Refused for a sketch the location does not hold, and one set aside
already. The person's word: asked at a terminal, needed off one."""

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
        prog="pkit product sketch set-aside",
        description="Set a sketch aside, with why. It stays, takes no new version and needs no "
        "look, until you take it up again. The person's word: asked at a terminal, needed off one.",
        epilog="Example: pkit product sketch set-aside bike-repair--sk-001-booking-screen --why "
        "'Riders will book by phone'",
    )
    made.add_argument("id", help="The sketch's id, such as `bike-repair--sk-001-booking-screen`.")
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    with recording.acting_on(ctx.root, args.id, ids.SKETCH_NAMESPACE) as acted:
        data = sketch_decided.set_aside(ctx, acted.id, acted.record.data, why)
        acted.files.put(acted.record.rel, data)
        acting.act(
            ctx,
            acted.files,
            f"Set the sketch `{acted.id}` aside: `{acted.record.rel}`.",
            question=f"Set the sketch `{acted.id}` aside, because {quoted(why)}?",
            decided=args.person_decided,
        )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
