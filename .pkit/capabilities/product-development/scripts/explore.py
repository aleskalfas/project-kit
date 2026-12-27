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
the person kept first and those they retired with why, and the sketches, requests, behaviour notes,
shaping points and product choices that show or name it; each sketch with every version; what
happened, in order; and what needs a look, as `status` lists it (DEC-007 points 3 to 6; DEC-008
points 1, 3 and 7). It writes the page into the agent workspace and nothing into the product's
folder, and opens it in the browser the person uses for pages, or says where it lies."""

from __future__ import annotations

import argparse
import os
import sys
import webbrowser
from datetime import date
from pathlib import Path

from _lib import acting, explorer_document, explorer_file, explorer_page, record_lines
from _lib.acting import Context
from _lib.model import Holdings
from _lib.writes import Refused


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
    product = _product(found.held, args.product)
    document = explorer_document.of(ctx.root, found.held, product)
    rel = explorer_file.write(ctx.root, product, explorer_page.of(document))
    ctx.say(f"Built the page that shows `{product}`, as its files now stand: `{rel}`.")
    if args.no_open or not _opened(ctx.root / rel):
        ctx.say(f"Open it in your browser: {(ctx.root / rel).resolve().as_uri()}")


def _product(held: Holdings, asked: str | None) -> str:
    """The product to show: the one `asked` for, or the only one `held`."""
    products = sorted(held.products)
    named = ", ".join(f"`{each}`" for each in products)
    if asked is not None:
        if asked not in held.products:
            raise Refused(f"`{held.location}/` holds no product `{asked}`; it holds {named}")
        return asked
    if len(products) > 1:
        raise Refused(f"name the product to show: `{held.location}/` holds {named}")
    return products[0]


def _opened(page: Path) -> bool:
    """Whether the browser the person uses for pages took `page`. With no screen to open a window
    on, the standard library would start a browser of the terminal's, which would hold the command
    and could not run the page, so none is started there."""
    screen = any(os.environ.get(name) for name in ("DISPLAY", "WAYLAND_DISPLAY", "BROWSER"))
    if sys.platform.startswith("linux") and not screen:
        return False
    try:
        return webbrowser.open(page.resolve().as_uri())
    except (webbrowser.Error, OSError):
        return False


def main() -> int:
    return acting.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
