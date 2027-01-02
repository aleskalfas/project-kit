#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — element takes-after new, `pkit product element takes-after new
<element> <used-thing> --take <words> [--models <id>...] [--person-decided]`: write that an element
takes after a used thing of a field place, with the models of it that are meant, none for the thing
in general, and what to take from it, on the person's yes to their words (product-development
DEC-016 point 1). An order wheel may take after the lever of an old machine, a repair note after a
mend that stays in sight, a class's opening after the first turn of a dance.

The link is written in the product's file of links, `<product>--takes-after.yaml`, apart from the
elements, with who said so and the moment, and with what the field says of the thing and its pieces
as it now stands, which the question shows. It says so where the file names an element, a used thing
or a model that no commit holds yet, since it is then committed no earlier than they are.

Refused, writing nothing: an element or a used thing the product does not hold, an element retired,
a used thing set aside or whose place is, a model the product's list lacks or that is set aside, a
second link of the element to the thing, and, for an element of the product, a used thing the
product leaves out on purpose, and an element said to be invented, with nothing new named (DEC-020
point 3). The element's id is read by its number. The person's word: asked at a terminal, needed off
one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.real_use.takes_after import takes_after_commits, takes_after_lines, takes_after_writes
from _lib.records import acting
from _lib.records.acting import Context
from _lib.records.elements import element_writes


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product element takes-after new",
        description="Write that an element takes after a real thing, a used thing of a field "
        "place, and what to take from it, on your yes to your words. Asked at a terminal, needed "
        "off one.",
        epilog="Example: pkit product element takes-after new cafe--el-001-order-wheel "
        "cafe--fp-001-baristas-side--ut-001 --take 'One slow pull, then it goes back by itself' "
        "--models cafe--mo-002-gaggia-classica",
    )
    made.add_argument("element", help="The element's id, such as `cafe--el-001-order-wheel`.")
    made.add_argument(
        "thing",
        help="The used thing it takes after, by its id, such as "
        "`cafe--fp-001-baristas-side--ut-001`.",
    )
    takes_after_writes.WORDS.add_flags(made, required=True)
    made.add_argument(
        "--models",
        nargs="+",
        default=[],
        metavar="MODEL",
        help="The models of the thing you mean, each by its id, such as "
        "`cafe--mo-002-gaggia-classica`, or its name. Leave it out for the thing in general.",
    )
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    take = takes_after_writes.WORDS.given(args)["take"]
    with element_writes.acting_on(ctx, args.element) as acted:
        planned = takes_after_writes.new(ctx, acted, str(args.thing), args.models, take)
        waits = takes_after_commits.of_file(ctx.root, acted.held, acted.product, planned.record)
        acting.act(
            ctx,
            acted.files,
            f"Wrote that `{acted.id}` takes after `{planned.after.thing.id}`: "
            f"`{planned.record.rel}`.",
            question=takes_after_lines.asks_new(planned),
            decided=args.person_decided,
        )
        for line in waits:
            ctx.say(line)


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
