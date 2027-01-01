#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — element new-together, `pkit product element new-together
<product> --element <name> product|scene <purpose>... [--how-it-works <name> <words>]...
[--container <name> <container>]... [--acts-on <name> <other> <how>]... [--kind-of <name>
<general>]... [--in-place-of <name> <general-part>]... [--leaves-out <name> <general-part>]...
[--not-built-by-itself <name>]... [--takes-after <name>
<used-thing> <take>]... [--models <name> <used-thing> <model>]... [--invented <name> [<what is
new>]]... [--left-out <used-thing> [<why>]]... [--person-decided]`: write several elements of a
product, product and scene alike, on one yes of the person's to all their words (DEC-007 point 3),
such as the panel, the lamp on it and the guest a sketch needs. Each is written as `element new`
writes one, all or none. What contains one is an element the product holds, by its id, or another of
the same call, by its name, in whatever order they are given. What a scene element stands for is
given after, by `element change`.

The same yes may cover a whole part of the product model (DEC-020 point 4): what each new element
acts on, one of the call or one the product holds; which more general element it is a kind of, and
what differs in it, as `element kind-of new` writes it, such a kind taking over what it is for where
its purpose is given as `''` (DEC-021 point 3); what an element takes after, as `element
takes-after new` writes it, and what is invented, or new in it, as `element invented new` does, each
of an element of the call, by its name, or of one the product holds, by its id; and what the product
leaves out on purpose, as `left-out new` does.

Refused as `element new` and each of those commands refuses, and for a name given twice, a name no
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
from _lib.real_use.origins import part_writes
from _lib.real_use.origins.part_writes import Part
from _lib.records import acting
from _lib.records.acting import Context
from _lib.records.elements import (
    acts_on_writes,
    element_drafts,
    element_writes,
    elements,
    kind_of_writes,
)

HOW_IT_WORKS = f"--{elements.HOW_IT_WORKS}"
CONTAINER = f"--{elements.CONTAINER}"
TAKES_AFTER = "--takes-after"
MODELS = "--models"
INVENTED = "--invented"
LEFT_OUT = "--left-out"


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
        "then what it is for, `''` for one that takes that over from the element it is a kind of; "
        "give it once for each element.",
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
    _part_flags(made)
    acting.person_decided(made)
    return made


def _part_flags(made: argparse.ArgumentParser) -> None:
    """Add the flags by which one yes covers a whole part of the product model."""
    made.add_argument(
        "--acts-on",
        action="append",
        nargs=3,
        default=[],
        metavar=("NAME", "OTHER", "HOW"),
        help="What an element of this call acts on, by its name: another of this call, by its "
        "name, or one the product holds, by its id; and how, in a word or two, such as "
        "`brightens`; give it once for each.",
    )
    kind_of_writes.add_flags(made, by="its name in this call")
    made.add_argument(
        TAKES_AFTER,
        action="append",
        nargs=3,
        default=[],
        metavar=("NAME", "USED-THING", "TAKE"),
        help="What an element takes after: the element, by its name in this call, or by its id, "
        "the used thing, by its id, and what to take from it, in your words; give it once for "
        "each.",
    )
    made.add_argument(
        MODELS,
        action="append",
        nargs=3,
        default=[],
        metavar=("NAME", "USED-THING", "MODEL"),
        help=f"A model meant of a used thing `{TAKES_AFTER}` names, by its id or its name; give it "
        f"once for each, and leave it out for the thing in general.",
    )
    made.add_argument(
        INVENTED,
        action="append",
        nargs="+",
        default=[],
        metavar=("NAME", "WHAT-IS-NEW"),
        help="An element that is invented, by its name in this call, or by its id, and what is new "
        "or different in it, in your words, needed where it takes after a real thing; give it once "
        "for each.",
    )
    made.add_argument(
        LEFT_OUT,
        action="append",
        nargs="+",
        default=[],
        metavar=("USED-THING", "WHY"),
        help="A used thing the product leaves out on purpose, by its id, and why, where you give "
        "it; give it once for each.",
    )


def _part(args: argparse.Namespace) -> Part:
    return Part(
        acts_on=acts_on_writes.pairs(args.acts_on),
        kinds=kind_of_writes.given(args),
        takes_after=part_writes.after(args.takes_after, args.models, (TAKES_AFTER, MODELS)),
        invented=part_writes.worded(INVENTED, args.invented),
        left_out=part_writes.worded(LEFT_OUT, args.left_out),
    )


def run(args: argparse.Namespace, ctx: Context) -> None:
    product = str(args.product)
    part = _part(args)
    drafts = element_drafts.drafted(
        ((name, mark, purpose) for name, mark, purpose in args.element), part.kinds.kind_of
    )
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

    part_writes.write(ctx, product, fields, part, within=within, decided=args.person_decided)


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
