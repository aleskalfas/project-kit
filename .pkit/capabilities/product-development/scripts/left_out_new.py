#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — left-out new, `pkit product left-out new <product> --left-out
<used-thing> [<why>]... [--person-decided]`: write which real things the product leaves out on
purpose, each a used thing of a field place, with why where the person gives it, several on one yes
(product-development DEC-020 point 3): an old lamp's wick, a coat's second row of buttons, the kiss
that ended a dance. So a choice can be told from an oversight.

It is written in the product's file of links, `<product>--takes-after.yaml`, with who said so and
the moment. The field place stays as it is.

Refused, writing nothing: a used thing the product's field places do not hold, one set aside or
whose place is, one left out already, and one that an element of the product takes after. The
person's word: asked once at a terminal, needed off one."""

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
        prog="pkit product left-out new",
        description="Write which real things the product leaves out on purpose, each with why "
        "where you give it, on one yes to all of it. Asked at a terminal, needed off one.",
        epilog="Example: pkit product left-out new lamp --left-out lamp--fp-001-oil-lamp--ut-002 "
        "'Nothing burns in ours'",
    )
    made.add_argument("product", help="The product's id, such as `lamp`.")
    made.add_argument(
        "--left-out",
        required=True,
        action="append",
        nargs="+",
        metavar=("USED-THING", "WHY"),
        help="The used thing left out, by its id, and why, in your words, where you give it; give "
        "it once for each.",
    )
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    part = Part(left_out=part_writes.worded("--left-out", args.left_out))
    part_writes.write_origins(ctx, str(args.product), part, decided=args.person_decided)


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
