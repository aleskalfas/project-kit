#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — sketch note set-aside, `pkit product sketch note set-aside
<note> --why [--person-decided]`: set one behaviour note of a sketch aside on the person's word,
with why, who and the moment (DEC-007 point 4). The note is named as it is cited,
`<sketch>--n<number>`. Its words stay in the request that holds them and on the versions that drew
it, and no later version draws it. A changed note is this one set aside and a new one, asked for
with the redraw. Refused for a sketch the location does not hold, a note it does not have, and one
set aside already. The person's word: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common import ids
from _lib.common.writes import Refused
from _lib.records import acting, kinds, recording
from _lib.records.acting import Context
from _lib.records.shaping.shaping_writes import quoted
from _lib.sketches import sketch_decided


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product sketch note set-aside",
        description="Set one behaviour note of a sketch aside, with why, so no later version draws "
        "it. The person's word: asked at a terminal, needed off one.",
        epilog="Example: pkit product sketch note set-aside bike-repair--sk-001-booking-screen--n2 "
        "--why 'Riders choose the slot by phone'",
    )
    made.add_argument(
        "note", help="The note as it is cited, such as `bike-repair--sk-001-booking-screen--n2`."
    )
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    named = ids.read_sketch_note(args.note)
    if named is None:
        raise Refused(
            f"`{args.note}` cites no behaviour note of a sketch: give the sketch's id, then `--n` "
            f"and the note's number, such as `bike-repair--sk-001-booking-screen--n2`"
        )
    sketch_id, number = named
    with recording.acting_on(ctx.root, sketch_id, ids.SKETCH_NAMESPACE) as acted:
        data, words = sketch_decided.note_set_aside(
            ctx, acted.held, acted.id, acted.record.data, number, why
        )
        acted.files.put(acted.record.rel, data)
        acting.act(
            ctx,
            acted.files,
            f"Set the behaviour note `{args.note}` aside: `{acted.record.rel}`.",
            question=f"Set the behaviour note `{args.note}`, {quoted(words)}, aside, because "
            f"{quoted(why)}?",
            decided=args.person_decided,
        )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
