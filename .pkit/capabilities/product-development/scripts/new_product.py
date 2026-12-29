#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — new-product, `pkit product new-product <id>`: start a product,
its folder `products/<id>/` with its `evidence.yaml`, where its factors' studies are kept from its
start (DEC-002 points 3, 6 and 8); the id is the slug the person gives, which the folder and each of
the product's records carry; the first write records the location; content, so it asks nothing."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib.application import running
from _lib.common import ids, layout, writes
from _lib.common.writes import Refused
from _lib.records import acting, recording
from _lib.records.acting import Context


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product new-product",
        description="Start a product: its folder, with the evidence file its factors' studies go "
        "in. Its id is the folder's name, and every id of its records begins with it.",
    )
    made.add_argument(
        "id",
        help="The product's id, lower-case words joined by single hyphens, such as `habit-app`.",
    )
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    product = str(args.id)
    if not ids.is_segment(product):
        raise Refused(
            f"the product's id `{product}` is no lower-case words of letters and digits joined by "
            f"single hyphens, the first beginning with a letter, such as `habit-app`"
        )
    files = writes.Files(ctx.root, writes.for_writing(ctx.root))
    held = recording.held(files)
    folder = layout.product_folder(files.location, product)
    if product in held.products or (ctx.root / folder).exists():
        raise Refused(f"`{folder}/` exists already: the product `{product}` is started")
    files.start(f"{folder}/{layout.EVIDENCE}", writes.EMPTY_EVIDENCE)
    acting.content(
        ctx,
        files,
        f"Started the product `{product}`: `{folder}/`. Its id is fixed: every id of its records "
        f"begins with it.",
    )


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
