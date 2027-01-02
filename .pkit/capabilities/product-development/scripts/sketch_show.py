#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — sketch show, `pkit product sketch show <sketch>`: the page that
shows one sketch to a person, with its layers (DEC-018): the drawing alone; a box at each thing that
says what it is for; and, which opens first, what each rests on. In a sketch of how something real
was, that is how many websites say the words in the box, and whether something else said of it is
less sure; in a sketch of an idea, how much of the thing comes from something real. A tap on a box
opens a card, which leads to the quotes and their websites under the drawing.

It reads the sketch's latest version, its request and the latest fact review each time, writes the
page into the agent workspace and nothing into the product's folder, and opens it in the browser the
person uses for pages, or says where it lies. The saved sketch stays as it is. Refused for an id
that names no sketch, and for one whose saved page cannot be read."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib.application import running
from _lib.application.sketch_layers import sketch_layered
from _lib.application.status import record_lines
from _lib.common import ids
from _lib.common.writes import Refused
from _lib.pages import person_page
from _lib.pages.sketch_layers import sketch_layers_page
from _lib.records import recording
from _lib.records.acting import Context

#: The folder of the pages, a file for each sketch, relative to the project root.
WORKSPACE = ".agent-workspace/product-development/sketch-layers"


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product sketch show",
        description="Build the page that shows a sketch with its layers: the drawing, what each "
        "thing in it does, and what that rests on. Opens it in your browser. The page loads "
        "nothing, and nothing of the product is changed.",
        epilog="Example: pkit product sketch show bike-repair--sk-001-booking-screen",
    )
    made.add_argument(
        "sketch", help="The sketch's id, such as `bike-repair--sk-001-booking-screen`."
    )
    made.add_argument(
        "--no-open", action="store_true", help="Build the page and say where it lies, no more."
    )
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    seen = record_lines.seen(ctx.root)
    if seen is None:
        raise Refused("the location holds no sketch")
    hit = recording.found(seen.held, args.sketch, (ids.SKETCH_NAMESPACE,))
    layered = sketch_layered.of(ctx.root, seen.held, hit.record)
    page = sketch_layers_page.of(layered.document, layered.framed)
    sketch = layered.document.sketch
    rel = person_page.write(ctx.root, WORKSPACE, sketch, page)
    ctx.say(
        f"Built the page that shows `{sketch}` with its layers, as its files now stand: `{rel}`."
    )
    person_page.hand_over(ctx, rel, opens=not args.no_open)


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
