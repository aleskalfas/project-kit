#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — element kind-of new, `pkit product element kind-of new <product>
[--kind-of <element> <general>]... [--in-place-of <part> <general-part>]... [--leaves-out <element>
<general-part>]... [--not-built-by-itself <element>]... --why [--person-decided]`: write which
elements of a product are a kind of another, and what differs in each, on one yes of the person's to
all of it (product-development DEC-021 point 3), such as a children's bicycle with a pedal brake in
place of the hand brake, and without the bell. Each is kept in the file of the element it is said
of, whose history keeps why, who and the moment. New elements say it as they are written, by
`element new-together`.

A kind takes over what the general element is for, how it works, its parts and what it acts on; its
own words stand instead, and its other parts are added. Nothing taken over is copied, or contained
twice. A sketch or a kept view whose element's words this changes, or that shows, as a kind's, a
part it does not take over now, needs a look.

Refused, writing nothing: an element the product does not hold, or retired; a second general
element, or a second part to stand in place of; an element that would go back to itself through what
elements contain and what they are a kind of; and a part that stands in place of, or leaves out, one
that would not be taken over anyway. Ids are read by their numbers. The person's word: asked once at
a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common import numbering, writes
from _lib.common.writes import Files, Refused
from _lib.records import acting, kinds, recording
from _lib.records.acting import Context
from _lib.records.elements import kind_of_writes
from _lib.records.shaping.shaping_writes import quoted


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product element kind-of new",
        description="Write which elements of a product are a kind of another, and what differs in "
        "each, on one yes to all of it. Asked at a terminal, needed off one.",
        epilog="Example: pkit product element kind-of new bikes --kind-of "
        "bikes--el-005-childrens-bike bikes--el-001-bike --in-place-of bikes--el-006-pedal-brake "
        "bikes--el-002-hand-brake --leaves-out bikes--el-005-childrens-bike bikes--el-003-bell "
        "--why 'Small hands cannot pull a lever'",
    )
    made.add_argument("product", help="The product's id, such as `bikes`.")
    kind_of_writes.add_flags(made, by="its id")
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why, product = kinds.WHY.given(args)["why"], str(args.product)
    given = kind_of_writes.given(args)
    if not given.named:
        raise Refused(f"give one at least of {kind_of_writes.ANY_FLAG}")
    with numbering.locked(ctx.root):
        files = Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        recording.product_held(held, product)
        said = "; ".join(kind_of_writes.put(ctx, files, held, product, given, why))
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
