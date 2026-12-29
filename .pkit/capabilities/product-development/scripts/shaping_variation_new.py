#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — shaping variation new, `pkit product shaping variation new
<product> --slug --idea [--person-decided]`: write a variation of a product on the person's yes
(DEC-006 point 4): one way of carrying the product's idea out, in a sentence or two, tried, with who
wrote it and the moment. It shares the product's skeleton, adds shaping points of its own and may
replace a skeleton point by one of its own. Its id is the product's, `va`, the next number never
given within the product and the slug, `<product>--va-<NNN>-<slug>`, written to the product's
folder, and the product's shaping copy written again. Refused for a product the location does not
hold, and a slug of another form. The person's word: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common import ids, layout, numbering, writes
from _lib.common.model import Record
from _lib.common.writes import Refused
from _lib.records import acting, kinds, recording
from _lib.records.acting import Context
from _lib.records.shaping import shaping, shaping_writes


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product shaping variation new",
        description="Write a variation of a product, one way of carrying its idea out, tried, on "
        "your yes to its words. Asked at a terminal, needed off one.",
    )
    made.add_argument("product", help="The product's id, such as `bike-repair`.")
    made.add_argument(
        "--slug",
        required=True,
        help="The slug that names it in its id, lower-case words joined by single hyphens, such as "
        "`cargo-bike-mechanic`.",
    )
    kinds.VARIATION.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    idea = kinds.VARIATION.given(args)["idea"]
    product = str(args.product)
    slug = str(args.slug)
    if not ids.is_segment(slug):
        raise Refused(
            f"`{slug}` is no slug: lower-case words of letters and digits, the first beginning "
            f"with a letter, joined by single hyphens, such as `cargo-bike-mechanic`"
        )
    with numbering.locked(ctx.root):
        files = writes.Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        recording.product_held(held, product)
        number = numbering.give(files, held, ids.numbering_of(product, ids.VARIATION_KIND))
        variation_id = ids.slugged_id(product, ids.VARIATION_KIND, number, slug)
        content = {
            "pkit_schema": layout.VARIATION,
            "schema_version": 1,
            "id": variation_id,
            shaping.IDEA: idea,
            shaping.STATES: [shaping_writes.stamped(ctx, {shaping.STATE: shaping.TRIED})],
        }
        rel = layout.product_record_path(files.location, product, variation_id)
        files.put_new(rel, content)
        shaping_writes.write(
            ctx,
            files,
            held,
            [Record(rel, content)],
            f"Wrote the variation `{variation_id}`, tried: `{rel}`, and the product's shaping "
            f"copy, `{layout.shaping_copy_path(files.location, product)}`.",
            question=f"Write the variation `{variation_id}` of the product `{product}`, tried: "
            f"{shaping_writes.quoted(idea)}?",
            decided=args.person_decided,
        )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
