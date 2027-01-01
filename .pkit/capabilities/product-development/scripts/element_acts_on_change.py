#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — element acts-on change, `pkit product element acts-on change
<element> <other> --how <words> --why [--person-decided]`: change how an element acts on another, in
a word or two, on the person's yes (product-development DEC-020 point 3). The history of the element
that acts keeps what stood before, why, who and the moment. To have it act on another element, write
that, and drop this.

Refused for an element that does not act on the other, and a `how` of more than a word or two. Ids
are read by their numbers. The person's word: asked at a terminal, needed off one."""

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
        prog="pkit product element acts-on change",
        description="Change how an element acts on another, in a word or two, with why. Asked at a "
        "terminal, needed off one.",
        epilog="Example: pkit product element acts-on change lamp--el-001-knob lamp--el-002-light "
        "--how dims --why 'It starts at its brightest'",
    )
    made.add_argument(
        "element", help="The element that acts, by its id, such as `lamp--el-001-knob`."
    )
    made.add_argument("other", help="The one it acts on, by its id, such as `lamp--el-002-light`.")
    made.add_argument(
        "--how", required=True, help="How it acts on it, in a word or two, such as `dims`."
    )
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why, how = kinds.WHY.given(args)["why"], acts_on_writes.short(str(args.how))
    with element_writes.acting_on(ctx, args.element) as acted:
        element_writes.write(
            ctx,
            acted,
            acts_on_writes.reworded(ctx, acted, str(args.other), how, why),
            f"Changed how `{acted.id}` acts on `{args.other}`",
            question=f"Write that `{acted.id}` {how} `{args.other}`, in place of how it did, "
            f"because {quoted(why)}?",
            decided=args.person_decided,
        )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
