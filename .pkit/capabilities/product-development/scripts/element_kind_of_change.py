#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — element kind-of change, `pkit product element kind-of change
<element> --general <element> --why [--person-decided]`: have an element be a kind of another
general element than it was, on the person's yes (product-development DEC-021 point 3). Its history
keeps what stood before, why, who and the moment.

Refused for an element that is a kind of nothing, for a general element the product does not hold or
that is retired, where the element would go back to itself, and where a part it leaves out, or has
one of its own in place of, is none of the other's: drop that first. Ids are read by their numbers.
The person's word: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.records import acting, kinds
from _lib.records.acting import Context
from _lib.records.elements import element_writes, kind_of_writes
from _lib.records.shaping.shaping_writes import quoted


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product element kind-of change",
        description="Have an element be a kind of another general element than it was, with why. "
        "Asked at a terminal, needed off one.",
        epilog="Example: pkit product element kind-of change bikes--el-005-childrens-bike "
        "--general bikes--el-009-balance-bike --why 'It has no pedals after all'",
    )
    made.add_argument(
        "element", help="The element that is a kind, by its id, such as `bikes--el-005-tandem`."
    )
    made.add_argument(
        "--general",
        required=True,
        metavar="ELEMENT",
        help="The more general element it is a kind of from now on, by its id.",
    )
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    with element_writes.acting_on(ctx, args.element) as acted:
        [said] = kind_of_writes.reworked(ctx, acted, str(args.general), why)
        acting.act(
            ctx,
            acted.files,
            f"Wrote that {said}: `{acted.record.rel}`.",
            question=f"Write that {said}, because {quoted(why)}?",
            decided=args.person_decided,
        )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
