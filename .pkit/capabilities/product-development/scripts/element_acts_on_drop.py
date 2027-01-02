#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — element acts-on drop, `pkit product element acts-on drop
<element> <other> --why [--person-decided]`: have an element act on another no longer, on the
person's yes (product-development DEC-020 point 3). The history of the element that acted keeps what
stood before, why, who and the moment. Where it is a kind of another and says nothing else of what
it acts on, it takes that over from the general one again, and the question and the answer say what
(DEC-021 point 3).

Refused for an element that does not act on the other. Ids are read by their numbers. The person's
word: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.records import acting, kinds
from _lib.records.acting import Context
from _lib.records.elements import acts_on_writes, element_writes
from _lib.records.shaping.shaping_writes import quoted


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product element acts-on drop",
        description="Have an element act on another no longer, with why. Asked at a terminal, "
        "needed off one.",
        epilog="Example: pkit product element acts-on drop lamp--el-001-knob lamp--el-002-light "
        "--why 'The light follows the daylight now'",
    )
    made.add_argument(
        "element", help="The element that acts, by its id, such as `lamp--el-001-knob`."
    )
    made.add_argument("other", help="The one it acts on, by its id, such as `lamp--el-002-light`.")
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    with element_writes.acting_on(ctx, args.element) as acted:
        after = acts_on_writes.dropped(ctx, acted, str(args.other), why)
        again = acts_on_writes.again(acted, after)
        element_writes.write(
            ctx,
            acted,
            after,
            f"Dropped that `{acted.id}` acts on `{args.other}`",
            question=f"Drop that `{acted.id}` acts on `{args.other}`, because {quoted(why)}?"
            f"{f' {again}.' if again else ''}",
            decided=args.person_decided,
        )
        if again:
            ctx.say(f"{again}.")


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
