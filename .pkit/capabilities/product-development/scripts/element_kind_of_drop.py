#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — element kind-of drop, `pkit product element kind-of drop
<product> [--kind-of <element>]... [--in-place-of <part>]... [--leaves-out <element>
<general-part>]... [--not-built-by-itself <element>]... --why [--person-decided]`: take back what
was said of elements that are a kind of another, on one yes of the person's to all of it
(product-development DEC-021 point 3): that one is a kind of another, that a part stands in place of
a general one, that a general part is left out, or that an element is not built by itself. Each
file's history keeps what stood before, why, who and the moment.

Refused, writing nothing: what was not said; an element that is no kind any longer and says nothing
of its own of what it is for; and one that is no kind any longer while it leaves parts out, or has
some in place of others: drop those in the same call. Ids are read by their numbers. The person's
word: asked once at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common import numbering, writes
from _lib.common.writes import Files, Refused
from _lib.records import acting, kinds, recording
from _lib.records.acting import Context
from _lib.records.elements import kind_of, kind_of_writes
from _lib.records.elements.kind_of_writes import Gone
from _lib.records.shaping.shaping_writes import quoted


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product element kind-of drop",
        description="Take back what was said of elements that are a kind of another, with why, on "
        "one yes to all of it. Asked at a terminal, needed off one.",
        epilog="Example: pkit product element kind-of drop bikes --leaves-out "
        "bikes--el-005-childrens-bike bikes--el-003-bell --why 'It has a bell after all'",
    )
    made.add_argument("product", help="The product's id, such as `bikes`.")
    one = (
        (kind_of.KIND_OF, "ELEMENT", "An element that is a kind of another no longer"),
        (kind_of.IN_PLACE_OF, "PART", "A part that stands in place of another no longer"),
        (kind_of.NOT_BUILT, "ELEMENT", "An element that is built by itself too"),
    )
    for key, metavar, asks in one:
        made.add_argument(
            kind_of_writes.FLAGS[key],
            action="append",
            default=[],
            metavar=metavar,
            help=f"{asks}, by its id; give it once for each.",
        )
    made.add_argument(
        kind_of_writes.FLAGS[kind_of.LEAVES_OUT],
        action="append",
        nargs=2,
        default=[],
        metavar=("ELEMENT", "GENERAL-PART"),
        help="A kind, by its id, and a part of the general element it leaves out no longer, by its "
        "id; give it once for each.",
    )
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why, product = kinds.WHY.given(args)["why"], str(args.product)
    gone = Gone(
        tuple(dict.fromkeys(args.kind_of)),
        tuple(dict.fromkeys(args.in_place_of)),
        kind_of_writes.left(args.leaves_out),
        tuple(dict.fromkeys(args.not_built_by_itself)),
    )
    if gone == Gone():
        raise Refused(f"give one at least of {kind_of_writes.ANY_FLAG}")
    with numbering.locked(ctx.root):
        files = Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        recording.product_held(held, product)
        said = "; ".join(kind_of_writes.dropped(ctx, files, held, product, gone, why))
        acting.act(
            ctx,
            files,
            f"Wrote of the product `{product}`: {said}.",
            question=f"Write of the product `{product}` that {said}, because {quoted(why)}?",
            decided=args.person_decided,
        )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
