#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — element invented new, `pkit product element invented new
<product> --invented <element> [<what is new>]... [--person-decided]`: write that an element is
invented, or, of one that takes after a real thing, what is new or different in it, several on one
yes of the person's (product-development DEC-020 point 3). An element that takes after a real thing,
with nothing so said, comes from it in full. One with neither reads *not said yet*.

It is written in the product's file of links, `<product>--takes-after.yaml`, apart from the
elements, with who said so and the moment, so no drawing needs a look.

Refused, writing nothing: an element the product does not hold, one retired, one that only sets the
scene, one said to be invented already, and one that takes after a real thing, with nothing said of
what is new in it. Ids are read by their numbers. The person's word: asked once at a terminal,
needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.real_use.origins import part_writes
from _lib.real_use.origins.part_writes import Part
from _lib.records import acting
from _lib.records.acting import Context


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product element invented new",
        description="Write which elements are invented, or what is new in one that takes after a "
        "real thing, on one yes to all of it. Asked at a terminal, needed off one.",
        epilog="Example: pkit product element invented new coat --invented "
        "coat--el-003-collar-light --invented coat--el-002-patch 'It comes off to be washed'",
    )
    made.add_argument("product", help="The product's id, such as `coat`.")
    made.add_argument(
        "--invented",
        required=True,
        action="append",
        nargs="+",
        metavar=("ELEMENT", "WHAT-IS-NEW"),
        help="The element, by its id, and what is new or different in it, in your words, needed "
        "where it takes after a real thing; give it once for each.",
    )
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    part = Part(invented=part_writes.worded("--invented", args.invented))
    part_writes.write_origins(ctx, str(args.product), part, decided=args.person_decided)


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
