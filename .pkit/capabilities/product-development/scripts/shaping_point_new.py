#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — shaping point new, `pkit product shaping point new <product>
--slug --question [--option <text>]... [--variation <id>...] [--replaces <id>] [--informed-by
<id>...] [--elements <id>...] [--note] [--person-decided]`: write a shaping point of a product on
the person's yes (DEC-006 point 2): one question, the options weighed, the variations it belongs to,
none for a skeleton point, the skeleton point it replaces, where it is a variation's, and the
explorations and reports that inform it, the elements it concerns, open, with who wrote it and the
moment. Its id is the product's, `sp`, the next number never given within the product and the slug,
`<product>--sp-<NNN>-<slug>`, written to the product's folder, and the product's shaping copy
written again. The question is written once: a changed question is a new shaping point. Refused for
a product the location does not hold, a slug of another form, a variation of another product or one
folded in or split off, a replacing point of no variation, one replacing a point that is not the
skeleton's, is set aside, or that another replacing point of its variation replaces, and an
exploration, a report or an element of another product. The person's word: asked at a terminal,
needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime
from typing import Any

from _lib.application import running
from _lib.common import ids, layout, numbering, writes
from _lib.common.model import Record
from _lib.common.writes import Refused
from _lib.records import acting, kinds, recording
from _lib.records.acting import Context
from _lib.records.shaping import shaping, shaping_writes


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product shaping point new",
        description="Write a shaping point of a product, one question, open, on your yes to its "
        "words. Asked at a terminal, needed off one.",
    )
    made.add_argument("product", help="The product's id, such as `bike-repair`.")
    made.add_argument(
        "--slug",
        required=True,
        help="The slug that names its question in its id, lower-case words joined by single "
        "hyphens, such as `how-fast-we-arrive`.",
    )
    kinds.SHAPING_POINT.add_flags(made, required=True)
    made.add_argument(
        "--option",
        action="append",
        metavar="TEXT",
        help="An option weighed, in a sentence; give it once for each option.",
    )
    kinds.BELONGS.add_flag(made, required=False)
    kinds.REPLACES.add_flag(made, required=False)
    made.add_argument(
        "--informed-by",
        nargs="+",
        metavar="ID",
        help="The explorations and the reports of the product that inform it, by their ids.",
    )
    kinds.CONCERNS.add_flag(made, required=False)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    fields = kinds.SHAPING_POINT.given(args)
    product = str(args.product)
    slug = str(args.slug)
    if not ids.is_segment(slug):
        raise Refused(
            f"`{slug}` is no slug: lower-case words of letters and digits, the first beginning "
            f"with a letter, joined by single hyphens, such as `how-fast-we-arrive`"
        )
    options = shaping_writes.options(args.option)
    with numbering.locked(ctx.root):
        files = writes.Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        recording.product_held(held, product)
        belongs = recording.referenced(
            held, product, kinds.BELONGS, kinds.BELONGS.given(args) or []
        )
        variation_ids = kinds.BELONGS.ids(belongs)
        shaping_writes.not_ended(held, variation_ids)
        target = (kinds.REPLACES.given(args) or [None])[0]
        if target is not None:
            shaping_writes.replaceable(held, product, target, variation_ids)
        informed = shaping_writes.informing(held, product, args.informed_by or [])
        concerned = recording.referenced(
            held, product, kinds.CONCERNS, kinds.CONCERNS.given(args) or []
        )
        number = numbering.give(files, held, ids.numbering_of(product, ids.SHAPING_POINT_KIND))
        point_id = ids.slugged_id(product, ids.SHAPING_POINT_KIND, number, slug)
        content: dict[str, Any] = {
            "pkit_schema": layout.SHAPING_POINT,
            "schema_version": 1,
            "id": point_id,
            shaping.QUESTION: fields["question"],
            **({shaping.OPTIONS: options} if options else {}),
            **belongs,
            **(
                {shaping.REPLACES: ids.reference(ids.SHAPING_POINT_NAMESPACE, target)}
                if target is not None
                else {}
            ),
            **informed,
            **concerned,
        }
        opened = {shaping.STATE: shaping.OPEN, **_note(fields)}
        content = shaping_writes.with_state(held, content, shaping_writes.stamped(ctx, opened))
        rel = layout.product_record_path(files.location, product, point_id)
        files.put_new(rel, content)
        shaping_writes.write(
            ctx,
            files,
            held,
            [Record(rel, content)],
            f"Wrote the shaping point `{point_id}`, open: `{rel}`, and the product's shaping copy, "
            f"`{layout.shaping_copy_path(files.location, product)}`.",
            question=_question(point_id, product, content, variation_ids, target),
            decided=args.person_decided,
        )


def _note(fields: dict[str, str]) -> dict[str, str]:
    return {shaping.NOTE: fields["note"]} if "note" in fields else {}


def _question(
    point_id: str,
    product: str,
    content: dict[str, Any],
    variation_ids: list[str],
    target: str | None,
) -> str:
    """The question that takes the person's yes to the shaping point's words."""
    options = shaping.options_of(content)
    weighed = (
        f", weighing {', '.join(shaping_writes.quoted(each) for each in options)}"
        if options
        else ", weighing no option yet"
    )
    where = (
        f", of the variation{'s' if len(variation_ids) > 1 else ''} "
        f"{', '.join(f'`{each}`' for each in variation_ids)}"
        if variation_ids
        else ", of the skeleton"
    )
    replacing = f", replacing `{target}`" if target is not None else ""
    informing = [*shaping.explorations_of(content), *shaping.reports_of(content)]
    informed = f", informed by {', '.join(f'`{each}`' for each in informing)}" if informing else ""
    return (
        f"Write the shaping point `{point_id}` of the product `{product}`, open: "
        f"{shaping_writes.quoted(content[shaping.QUESTION])}{weighed}{where}{replacing}"
        f"{informed}{kinds.CONCERNS.clause(content)}? Its question is written once: a changed "
        f"question is a new shaping point."
    )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
