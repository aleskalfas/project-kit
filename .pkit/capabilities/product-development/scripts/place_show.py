#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — place show, `pkit product place show [<product>]`: the page of
a product's field places, which a person reads on a phone as on a wide screen (DEC-012 point 6):
each place with its account, its used things and its questions, each statement with how sure it is,
by the place's fact review, and the passages it cites folded away, what was left out of a part
beside it (DEC-017 points 3 and 5), the field pictures the things name, and the elements of the
product that take after one, with what the person said to take (DEC-016 point 1), what each thing
was made of, at any depth, is a piece of and was acted on by, each a tap away (DEC-020 point 6), and
what is known of it at one level of the field, its own first (DEC-021 point 5); and, before them,
where the person chose models to compare, each control across those models and each model with all
its controls and what is still missing of it (DEC-014 point 4). It writes the page
into the agent workspace and nothing into the product's folder, and opens it in the browser the
person uses for pages, or says where it lies.

It refuses while version control does not leave that folder out, since the page holds pictures.

Exit codes:
  0  built, a picture removed, or whose file is not in this checkout, named in it as such
  1  refused, nothing written
  2  usage error"""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib.application import running
from _lib.application.second_look import picture_unnumbered
from _lib.application.status import record_lines
from _lib.common.writes import Refused
from _lib.pages import person_page
from _lib.pages.places import places_page
from _lib.pictures import part_pictures
from _lib.real_use import kept_pictures
from _lib.real_use.models import field_comparison, field_models, thing_levels
from _lib.real_use.places import (
    field_place_sureness,
    field_places,
    thing_relations,
    things_at_places,
)
from _lib.real_use.takes_after import takes_after
from _lib.records.acting import Context


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product place show",
        description="Build the page that shows how the field a product explored worked, place by "
        "place and control by control in each model you compare, each statement with how sure it "
        "is and its passages, and open it in your browser. The page loads "
        "nothing and runs no script, and nothing of the product is changed.",
        epilog="Example: pkit product place show cafe",
    )
    made.add_argument(
        "product",
        nargs="?",
        help="The product's id, such as `cafe`. Needed where the location holds several.",
    )
    made.add_argument(
        "--no-open", action="store_true", help="Build the page and say where it lies, no more."
    )
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    found = record_lines.seen(ctx.root)
    if found is None or not found.held.products:
        raise Refused("the location holds no product: `pkit product new-product <id>` starts one")
    product = record_lines.product_asked(found.held, args.product)
    places = field_places.of_product(ctx.root, found.held, product)
    if not places:
        raise Refused(f"`{product}` holds no field place")
    part_pictures.refuse_unless_left_out(ctx.root, field_places.WORKSPACE)
    sureness = field_place_sureness.of_product(ctx.root, found.held, product)
    named = list(things_at_places.by_picture(places, sureness))
    kept = kept_pictures.named(ctx.root, found.held, named)
    models = field_models.of_product(ctx.root, found.held, product)
    comparison = field_comparison.of(found.held, models, places, sureness)
    unnumbered = picture_unnumbered.why(found.held, kept)
    links = takes_after.of_product(ctx.root, found.held, product)
    page = places_page.of(
        product,
        places,
        sureness,
        comparison,
        relations=thing_relations.of_places(places, sureness),
        levels=thing_levels.of_places(found.held, models, sureness, places),
        kept=kept,
        unnumbered=unnumbered,
        links=links,
        on=ctx.on,
    )
    rel = person_page.write(ctx.root, field_places.WORKSPACE, product, page)
    ctx.say(f"Built the page of the field places of `{product}`, as they now stand: `{rel}`.")
    for each in named:
        if each not in kept:
            ctx.say(f"{each} is not shown: no record holds it.")
        elif kept[each].missing:
            ctx.say(f"{each} is not shown: {kept[each].missing}.")
    person_page.hand_over(ctx, rel, opens=not args.no_open)


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
