#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — sketch style change, `pkit product sketch style change <product>
--section <heading> --words <text> [--person-decided]`: change how a product's sketches look, one
section of its style file at a time, on the person's yes to its words (DEC-007 point 6), the words
given replacing the section's whole. The file keeps who and the moment. A product with no style file
yet gets one first, a copy of the one the capability ships, with its reference drawing, and one
whose drawing is missing gets that; this command never changes a drawing that stands. Sketches asked
for later follow the change, and earlier ones stay as drawn. Refused for a product the location does
not hold, a section the style does not have, and words that hold a heading. The person's word: asked
at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from datetime import date, datetime

from _lib.application import running
from _lib.common import layout, numbering, writes
from _lib.records import acting, recording
from _lib.records.acting import Context
from _lib.records.shaping import shaping_writes
from _lib.records.shaping.shaping_writes import quoted
from _lib.sketches import sketch_style


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product sketch style change",
        description="Change how a product's sketches look, one section of its style file at a "
        "time. The person's word: asked at a terminal, needed off one.",
        epilog="Example: pkit product sketch style change bike-repair --section Lines --words "
        "'Main shapes are 2 units thick, and details 1.4, with round ends and corners.'",
    )
    made.add_argument("product", help="The product's id, such as `bike-repair`.")
    made.add_argument(
        "--section", required=True, help="The heading of the section to change, such as `Lines`."
    )
    made.add_argument(
        "--words",
        required=True,
        metavar="TEXT",
        help="The section's new words, in Markdown, replacing those it holds whole.",
    )
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    product = str(args.product)
    words = sketch_style.section_words(str(args.words))
    with numbering.locked(ctx.root):
        files = writes.Files(ctx.root, writes.for_writing(ctx.root))
        recording.product_held(recording.held(files), product)
        style = sketch_style.ensured(ctx, files, product)
        wrote = sketch_style.started(files, product)
        heading, before = style.section(str(args.section))
        rel = layout.style_path(files.location, product)
        if before == words:
            ctx.say(f"The section `{heading}` of how the sketches of `{product}` look reads so.")
            ctx.say("Nothing was changed.")
            return
        entry = shaping_writes.stamped(ctx, {sketch_style.SECTION: heading})
        changed = replace(
            style, words=style.with_section(heading, words), history=(*style.history, entry)
        )
        sketch_style.put_words(files, product, changed)
        acting.act(
            ctx,
            files,
            (f"Wrote {wrote}. " if wrote else "")
            + f"Changed the section `{heading}` of how the sketches of `{product}` look: `{rel}`. "
            f"The reference drawing does not follow it.",
            question=f"Change the section `{heading}` of how the sketches of `{product}` look to "
            f"read {quoted(words)}, where it reads {quoted(before)}?"
            + (f" It writes {wrote}, too." if wrote else ""),
            decided=args.person_decided,
        )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
