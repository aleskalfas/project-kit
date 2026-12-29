#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — element new-scene, `pkit product element new-scene <product>
--element <name> <purpose>... [--person-decided]`: write several scene elements of a product, each
with a name and a purpose alone, on one yes of the person's to all their words (DEC-007 point 3),
such as the rider, the street and the traffic a sketch needs. Each is written as `element new`
writes one, marked scene, all or none; what one stands for, its container and how it works are given
after, by `element change` and `element move`. Refused as `element new` refuses, and for a name
given twice. The person's word: asked once at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common.writes import Refused
from _lib.records import acting
from _lib.records.acting import Context
from _lib.records.elements import element_writes, elements


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product element new-scene",
        description="Write several scene elements of a product, each with a name and a purpose, "
        "on one yes to all their words. Asked at a terminal, needed off one.",
    )
    made.add_argument("product", help="The product's id, such as `bike-repair`.")
    made.add_argument(
        "--element",
        required=True,
        action="append",
        nargs=2,
        metavar=("NAME", "PURPOSE"),
        help="A scene element's name and what it is for; give it once for each element.",
    )
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    drafted: dict[str, dict[str, str]] = {}
    for name, given in args.element:
        purpose = given.strip()
        if not purpose:
            raise Refused(f"the element `{name}` is given with no purpose: write what it is for")
        if name in drafted:
            raise Refused(f"the name `{name}` is given twice, and names one element")
        drafted[name] = {elements.MARK: elements.SCENE, elements.PURPOSE: purpose}
    element_writes.write_new(
        ctx, str(args.product), lambda held: drafted, decided=args.person_decided
    )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
