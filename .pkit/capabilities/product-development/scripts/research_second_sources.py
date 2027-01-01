#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — research second-sources, `pkit product research second-sources
[<product>] [--for <used thing>]... [--words]`: which facts of how a field worked stand on one
website alone (DEC-017 point 5) though something of the person's rests on them, and how another
source would be looked for, in one batch on one yes (DEC-003 point 5). Something rests on a fact
where a sketch of how it was shows its thing, an element takes after it, or the person names it
with `--for`; of a thing made of others, on those of its pieces too; and on a step of how the work
ran where that names such a thing.

It lists each thing with the questions such facts answer, the website each stands on, and the part
of an exploration that would ask them elsewhere, at most ten facts, those nearest to what rests on
them first, and then how many more. With `--words` it adds what each researcher is given, which
says nothing of what the first source says. What was looked for again before is told in a line and
not offered: that is read from the reports, whose parts are named for what they looked for. What
nobody checked is counted, since nobody can say on how many websites it stands.

It starts nothing, spends nothing and writes nothing.

Exit codes:
  0  told, or nothing to tell
  1  refused
  2  usage"""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib.application import running
from _lib.application.second_sources import (
    second_source_asked,
    second_source_facts,
    second_source_lines,
    second_source_searches,
    second_source_uses,
)
from _lib.application.status import record_lines
from _lib.common.plain_text import one_line
from _lib.common.writes import Refused
from _lib.real_use.places import used_thing_named
from _lib.real_use.takes_after import field_said, takes_after
from _lib.records.acting import Context
from _lib.research.facts import fact_passages


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product research second-sources",
        description="List the facts that something of yours rests on though one website alone "
        "tells them, and how another source would be looked for. Starts nothing, spends nothing "
        "and writes nothing.",
        epilog="Example: pkit product research second-sources lamp "
        "--for lamp--fp-001-on-the-table--ut-001",
    )
    made.add_argument(
        "product",
        nargs="?",
        help="The product's id, such as `lamp`. Needed where the location holds several.",
    )
    made.add_argument(
        "--for",
        dest="named",
        action="append",
        default=[],
        metavar="USED-THING",
        help="A thing that something of yours is about to rest on, by its id, such as "
        "`lamp--fp-001-on-the-table--ut-001`. Give it once for each. They come first.",
    )
    made.add_argument(
        "--words",
        action="store_true",
        help="Add what each researcher is given, to hand over as it stands.",
    )
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    seen = record_lines.seen(ctx.root)
    if seen is None or not seen.held.products:
        raise Refused("the location holds no product: `pkit product new-product <id>` starts one")
    held = seen.held
    product = record_lines.product_asked(held, args.product)
    field = field_said.of_product(ctx.root, held, product)
    for thing in args.named:
        used_thing_named.in_use(field.places, product, thing, "`--for`")
    links = takes_after.of_product(ctx.root, held, product)
    used = second_source_uses.of_product(held, field, links, args.named)
    if not used:
        ctx.say(
            f"Nothing of `{product}` rests on a thing of its field places yet. Name one it is "
            f"about to rest on with `--for`."
        )
        return
    passages = fact_passages.of_product(ctx.root, held.location, product)
    found = second_source_facts.of_product(held, field, passages, used)
    offer = second_source_searches.offered(held, product, found.facts)
    if not offer.searches:
        ctx.say("No fact that something of yours rests on is left to look for a second source of.")
    for line in second_source_lines.of(
        offer,
        used,
        {thing: kept.name for thing, (_, kept) in field.things.items()},
        {second_source_asked.place_number(each.id): one_line(each.name) for each in field.places},
        with_words=args.words,
    ):
        ctx.say(line)
    for line in second_source_lines.unchecked(found.unchecked):
        ctx.say(line)


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
