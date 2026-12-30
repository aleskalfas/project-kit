#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — element new-together, `pkit product element new-together
<product> --element <name> product|scene <purpose>... [--how-it-works <name> <words>]...
[--container <name> <container>]... [--person-decided]`: write several elements of a product,
product and scene alike, on one yes of the person's to all their words (DEC-007 point 3), such as
the panel, the lamp on it and the guest a sketch needs. Each is written as `element new` writes one,
all or none. What contains one is an element the product holds, by its id, or another of the same
call, by its name, in whatever order they are given. What a scene element stands for is given after,
by `element change`. Refused as `element new` refuses, and for a name given twice, a name no
`--element` gives, and one that would contain itself. The person's word: asked once at a terminal,
needed off one."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Mapping
from datetime import date, datetime
from typing import Any

from _lib.application import running
from _lib.common.model import Holdings
from _lib.records import acting
from _lib.records.acting import Context
from _lib.records.elements import element_drafts, element_writes, elements

HOW_IT_WORKS = f"--{elements.HOW_IT_WORKS}"
CONTAINER = f"--{elements.CONTAINER}"


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product element new-together",
        description="Write several elements of a product, product and scene alike, on one yes to "
        "all their words, all or none. Asked at a terminal, needed off one.",
        epilog="Example: pkit product element new-together cafe --element order-panel product "
        "'Takes the order' --element ready-lamp product 'Says the order is taken' --element "
        "table-guest scene 'Orders' --container ready-lamp order-panel --how-it-works ready-lamp "
        "'Lights half a second after the choice'",
    )
    made.add_argument("product", help="The product's id, such as `cafe`.")
    made.add_argument(
        "--element",
        required=True,
        action="append",
        nargs=3,
        metavar=("NAME", "MARK", "PURPOSE"),
        help="An element's name, as `element new` takes one, then its mark, `product` or `scene`, "
        "then what it is for; give it once for each element.",
    )
    made.add_argument(
        HOW_IT_WORKS,
        action="append",
        nargs=2,
        default=[],
        metavar=("NAME", "WORDS"),
        help="How an element of this call works, by its name, where that is known; give it once "
        "for each.",
    )
    made.add_argument(
        CONTAINER,
        action="append",
        nargs=2,
        default=[],
        metavar=("NAME", "CONTAINER"),
        help="What contains an element of this call, by its name: another of this call, by its "
        "name, or one the product holds, by its id; give it once for each.",
    )
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    product = str(args.product)
    drafts = element_drafts.drafted((name, mark, purpose) for name, mark, purpose in args.element)
    works = element_drafts.of_each(HOW_IT_WORKS, args.how_it_works, drafts)
    containers = element_drafts.of_each(CONTAINER, args.container, drafts)
    within = element_drafts.within_call(containers, drafts)

    def fields(held: Holdings) -> Mapping[str, Mapping[str, Any]]:
        return {
            name: {
                **words,
                **({elements.HOW_IT_WORKS: works[name]} if name in works else {}),
                **(
                    element_writes.contained_by(held, product, containers[name])
                    if name in containers and name not in within
                    else {}
                ),
            }
            for name, words in drafts.items()
        }

    element_writes.write_new(ctx, product, fields, within=within, decided=args.person_decided)


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
