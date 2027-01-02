#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — element acts-on new, `pkit product element acts-on new <product>
--acts-on <element> <other> <how>... --why [--person-decided]`: write that one element of a product
acts on another, and how, in a word or two, such as a knob that brightens a light, several on one
yes of the person's (product-development DEC-020 point 3). Each is kept in the file of the element
that acts, whose history keeps why, who and the moment. What acts on an element is worked out from
the others, and written nowhere. New elements say what they act on as they are written, by
`element new-together`.

Where the element is a kind of another, what it says here stands instead of what the general one
acts on, and the question and the answer say what that was (DEC-021 point 3).

A sketch or a kept view that shows the element that acts needs a look, since its words changed.

Refused, writing nothing: an element the product does not hold, or retired, one that would act on
itself, a pair written already, or given twice, and a `how` of more than a word or two. Ids are read
by their numbers. The person's word: asked once at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common import numbering, writes
from _lib.common.writes import Files
from _lib.records import acting, kinds, recording
from _lib.records.acting import Context
from _lib.records.elements import acts_on_writes
from _lib.records.shaping.shaping_writes import quoted


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product element acts-on new",
        description="Write which elements of a product act on which, each in a word or two, on one "
        "yes to all of it. Asked at a terminal, needed off one.",
        epilog="Example: pkit product element acts-on new lamp --acts-on lamp--el-001-knob "
        "lamp--el-002-light brightens --why 'One turn of the knob is all it takes'",
    )
    made.add_argument("product", help="The product's id, such as `lamp`.")
    made.add_argument(
        "--acts-on",
        required=True,
        action="append",
        nargs=3,
        metavar=("ELEMENT", "OTHER", "HOW"),
        help="The element that acts, by its id, the one it acts on, by its id, and how, in a word "
        "or two, such as `brightens`; give it once for each.",
    )
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why, product = kinds.WHY.given(args)["why"], str(args.product)
    given = acts_on_writes.pairs(args.acts_on)
    with numbering.locked(ctx.root):
        files = Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        recording.product_held(held, product)
        written = acts_on_writes.put(ctx, files, held, product, given, why)
        said = "; ".join(each.told for each in written.pairs)
        instead = "".join(f" {each}." for each in written.no_longer)
        acting.act(
            ctx,
            files,
            f"Wrote what acts on what: {said}.{instead}",
            question=f"Write of the product `{product}` that {said}, because {quoted(why)}?"
            f"{instead}",
            decided=args.person_decided,
        )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
