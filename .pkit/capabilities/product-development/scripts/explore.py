#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — explore, `pkit product explore [<product>]`: the sketch
explorer, one page a person opens to walk through everything a product's sketches are made of: its
element tree, each element with its words, its views, playing and in each state they declare, those
the person kept first and those they retired with why, what it acts on and what acts on it, where it
comes from, what it is a kind of and its parts as they stand in it, and the sketches, requests,
behaviour notes, shaping points and product choices that show or name it; what the product leaves
out on purpose; each sketch with every version; what happened, in order; and what needs a look, as
`status` lists it (DEC-007 points 3 to 6; DEC-008 points 1, 3 and 7; DEC-020 point 6; DEC-021 point
5). Its first page also says how many pictures the product's reports keep, and leads to the page of
them all where that is built, or names the command that builds it (DEC-010 point 10). It writes the
page into the agent workspace and nothing into the product's folder, and opens it in the browser the
person uses for pages, or says where it lies."""

from __future__ import annotations

import argparse
import posixpath
import sys
from datetime import date
from pathlib import Path

from _lib.application import all_pictures, running
from _lib.application.explorer import explorer_document
from _lib.application.status import record_lines
from _lib.common.writes import Refused
from _lib.pages import person_page
from _lib.pages.explorer import explorer_page
from _lib.records.acting import Context

#: The folder of the pages, a file for each product, relative to the project root.
WORKSPACE = ".agent-workspace/product-development/explorer"


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product explore",
        description="Build the page that shows a product's elements, sketches, views, requests and "
        "their history, each linked to the others, and open it in your browser, such as "
        "`pkit product explore bike-repair`. The page only shows: it loads nothing, and nothing of "
        "the product is changed.",
    )
    made.add_argument(
        "product",
        nargs="?",
        help="The product's id, such as `bike-repair`. Needed where the location holds several.",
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
    pictures_page = _way_to_all_pictures(ctx.root, product)
    document = explorer_document.of(ctx.root, found.held, product, pictures_page)
    rel = person_page.write(ctx.root, WORKSPACE, product, explorer_page.of(document))
    ctx.say(f"Built the page that shows `{product}`, as its files now stand: `{rel}`.")
    person_page.hand_over(ctx, rel, opens=not args.no_open)


def _way_to_all_pictures(root: Path, product: str) -> str | None:
    """The address, from the page built here, of the page of all the pictures of `product`, None
    where that is not built. It goes from folder to folder, so a page sent on tells nobody where the
    project lies."""
    page = person_page.lies_at(all_pictures.WORKSPACE, product)
    return posixpath.relpath(page, WORKSPACE) if (root / page).is_file() else None


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
