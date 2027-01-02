#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — status, `pkit product status`: where the principles and the
products stand: one line for each principle with its support worked out from the person's verdicts,
beside it the studies found to go against it and the verdicts given on an earlier version, and under
it each research note serving it that waits on the person, with its day and question; then each
product, whether it states its intended experience, how many qualities, factors, principle uses and
product choices it holds, each of its factors with its support, as a principle's, and its waiting
notes, each principle use with its support from its principle's, beside it the product choices that
act through it and the studies found to go against its principle, each product choice with what it
rests on and, where it is at risk, the principle uses that put it there, each exploration with how
many reports answer it and, under it, each report that waits on the person, each picture its reports
keep that nobody looked at, and each report whose pictures wait for the person's yes to go into the
project, each field place with one line for what in it is contested, left out or not reviewed
(DEC-017 point 7) and its open questions under it, the models of its field, how much is
known of each compared one, and the statements, marks and field pictures nobody was asked about,
which model they are of, its element tree, each element with its mark and what it is for, what acts
on what in it, which elements are a kind of another and what differs in each (DEC-021 point 3),
where each element of the product comes from, and what the product leaves out on
purpose (DEC-020 point 3), its open
sketch requests, each with its question, what it serves and the latest start of a sketcher on it,
its sketches, those set aside marked, and apart those saved unopened, each with why, and those of
how something real was that no fact review judged (DEC-015 point 7), its shaping,
how many skeleton points and variations it holds and the open shaping points of the skeleton and of
each variation tried, and each of its records that needs a look, with why, then what an element
takes after, and its kept views and then its sketches last, in the order to draw them again (DEC-001
point 5; DEC-002 points 7 to 11; DEC-003 point 3; DEC-005 point 3; DEC-006 point 7; DEC-007 points
3, 5 and 6; DEC-008 point 7; DEC-010 point 6; DEC-014 points 2 and 4; DEC-016 point 4);
read-only."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib.application import running
from _lib.application.status import looks, record_lines
from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.phrasing import count
from _lib.pictures import project_picture_lines
from _lib.real_use import field_picture_lines
from _lib.real_use.models import field_comparison, field_model_lines, field_models, picture_models
from _lib.real_use.origins import origin_lines, origins
from _lib.real_use.places import field_place_lines, field_place_sureness, field_places
from _lib.records.acting import Context
from _lib.records.elements import element_lines
from _lib.records.shaping import shaping_lines
from _lib.sketches import sketch_lines
from _lib.sketches.requests import sketch_request_lines
from _lib.sketches.reviews import sketch_picture_lines, sketch_review_lines


def parser() -> argparse.ArgumentParser:
    return argparse.ArgumentParser(
        prog="pkit product status",
        description="List the principles and the products, with their support, the research "
        "notes and reports waiting on you, the product choices at risk, the open questions of each "
        "field place, what waits for you to say which model it is of, the open shaping points, "
        "the element trees, the open sketch requests, the sketches, those saved unopened among "
        "them, and what needs a look. Read-only.",
    )


def run(args: argparse.Namespace, ctx: Context) -> None:
    found = record_lines.seen(ctx.root)
    where = f"`{found.where.path}/`" if found is not None else "the location"
    if found is None or not found.held.principles:
        ctx.say(f"No principles yet in {where}: `pkit product new-principle` starts one.")
    else:
        origin = "recorded" if found.where.recorded else "the default, not recorded yet"
        ctx.say(f"Principles in {where} ({origin}):")
        for principle_id, record in sorted(found.held.principles.items()):
            ctx.say(
                "  "
                + record_lines.listed(ids.PRINCIPLE_NAMESPACE, principle_id, record, found.held)
            )
            for line in record_lines.waiting_notes(found.held, principle_id, "    "):
                ctx.say(line)
    if found is None or not found.held.products:
        ctx.say(f"No products yet in {where}: `pkit product new-product <id>` starts one.")
        return
    ctx.say(f"Products in {where}:")
    for product in sorted(found.held.products):
        _product(ctx, found.held, product)


def _product(ctx: Context, held: Holdings, product: str) -> None:
    """A product's lines: what it holds, then each factor with its support and its waiting notes,
    each principle use with its support, each product choice with what it rests on and whether it is
    at risk, each exploration with how many reports answer it and, under it, each waiting report,
    each kept picture nobody looked at and each report whose pictures wait for the person's yes,
    each field place with what of its review is open and its open questions, the models of its
    field, its element tree, its open sketch requests, its sketches, those saved unopened again
    apart, and those drawn from words the research model has changed since, its shaping, and each
    record that needs a look."""
    stated = ids.experience_id(product) in held.of_kind(ids.EXPERIENCE_NAMESPACE)
    qualities = held.of_product(product, ids.QUALITY_NAMESPACE)
    factors = held.of_product(product, ids.FACTOR_NAMESPACE)
    principle_uses = held.of_product(product, ids.PRINCIPLE_USE_NAMESPACE)
    choices = held.of_product(product, ids.CHOICE_NAMESPACE)
    explorations = held.of_product(product, ids.EXPLORATION_NAMESPACE)
    said = [
        "intended experience stated" if stated else "no intended experience yet",
        count(len(qualities), "quality", "qualities"),
        count(len(factors), "factor", "factors"),
        count(len(principle_uses), "principle use", "principle uses"),
        count(len(choices), "product choice", "product choices"),
        count(len(explorations), "exploration", "explorations"),
    ]
    ctx.say(f"  {product}  {'; '.join(said)}")
    for factor_id, record in factors.items():
        ctx.say(f"    {record_lines.listed(ids.FACTOR_NAMESPACE, factor_id, record, held)}")
        for line in record_lines.waiting_notes(held, factor_id, "      "):
            ctx.say(line)
    for use_id, record in principle_uses.items():
        ctx.say(f"    {record_lines.listed_use(use_id, record, held)}")
    for choice_id, record in choices.items():
        ctx.say(f"    {record_lines.listed_choice(choice_id, record, held)}")
    for exploration_id, record in explorations.items():
        ctx.say(f"    {record_lines.listed_exploration(exploration_id, record, held)}")
        for line in record_lines.waiting_notes(held, exploration_id, "      "):
            ctx.say(line)
        for line in field_picture_lines.unseen(held, exploration_id, "      "):
            ctx.say(line)
        for line in project_picture_lines.waiting(held, exploration_id, "      "):
            ctx.say(line)
    places = field_places.of_product(ctx.root, held, product)
    sureness = field_place_sureness.of_product(ctx.root, held, product)
    for line in field_place_lines.status_lines(places, sureness, "    "):
        ctx.say(line)
    models = field_models.of_product(ctx.root, held, product)
    for line in field_model_lines.status_lines(
        field_comparison.of(held, models, places, sureness),
        places,
        picture_models.unasked(held, models, product),
        "    ",
    ):
        ctx.say(line)
    for line in element_lines.status_lines(held, product, "    "):
        ctx.say(line)
    keeps = origins.kept(ctx.root, held, product)
    for line in origin_lines.summary(held, product, keeps, "    "):
        ctx.say(line)
    for line in sketch_request_lines.open_lines(held, product, "    "):
        ctx.say(line)
    for line in sketch_lines.product_lines(held, product, "    "):
        ctx.say(line)
    for line in sketch_lines.unopened_lines(held, product, "    "):
        ctx.say(line)
    for line in sketch_lines.older_lines(ctx.root, held, product, "    "):
        ctx.say(line)
    for line in sketch_review_lines.unreviewed_lines(held, product, "    "):
        ctx.say(line)
    for line in sketch_picture_lines.unreviewed_lines(ctx.root, held, product, "    "):
        ctx.say(line)
    for line in shaping_lines.status_lines(held, product, "    "):
        ctx.say(line)
    for line in record_lines.needing_a_look(looks.of_product(ctx.root, held, product), "    "):
        ctx.say(line)


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
