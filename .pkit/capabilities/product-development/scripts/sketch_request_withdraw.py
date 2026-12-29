#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — sketch request withdraw, `pkit product sketch request withdraw
<id> --why [--person-decided]`: withdraw a sketch request on the person's word, with why (DEC-007
point 5): a state added after the one it was written with, with who withdrew it and the moment. It
stays, with its words, and nothing is drawn from it any more. Refused for a request the location
does not hold, and one withdrawn already. The person's word: asked at a terminal, needed off
one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common import ids
from _lib.records import acting, kinds, recording
from _lib.records.acting import Context
from _lib.records.shaping import shaping, shaping_writes
from _lib.records.shaping.shaping_writes import quoted
from _lib.sketches.requests import sketch_drawable, sketch_request_asking
from _lib.sketches.requests import sketch_requests as requests


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product sketch request withdraw",
        description="Withdraw a sketch request, with why. It stays, with its words. The person's "
        "word: asked at a terminal, needed off one.",
        epilog="Example: pkit product sketch request withdraw bike-repair--rq-001-booking-screen "
        "--why 'Riders will book by phone'",
    )
    made.add_argument("id", help="The request's id, such as `bike-repair--rq-001-booking-screen`.")
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    with recording.acting_on(ctx.root, args.id, ids.SKETCH_REQUEST_NAMESPACE) as acted:
        data = acted.record.data
        sketch_drawable.still_open(acted.id, data)
        entry = shaping_writes.stamped(ctx, {shaping.STATE: requests.WITHDRAWN, shaping.WHY: why})
        acted.files.put(acted.record.rel, shaping_writes.with_state(acted.held, data, entry))
        acting.act(
            ctx,
            acted.files,
            f"Withdrew the sketch request `{acted.id}`: `{acted.record.rel}`.",
            question=f"Withdraw the sketch request `{acted.id}`, "
            f"{sketch_request_asking.about(data)}, because {quoted(why)}?",
            decided=args.person_decided,
        )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
