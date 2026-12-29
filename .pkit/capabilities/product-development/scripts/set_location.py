#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — set-location, `pkit product set-location <path>`: record the
folder that holds the project's principles and products, relative to the repository's top, in the
capability's configuration (DEC-002 point 1); running it is the consent, it is refused for a folder
the location's rules refuse and while the location in use holds files of the capability, which the
person moves first, and naming the location in use records it as it stands."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib.application import running
from _lib.common import config as configuration
from _lib.common import layout, listing, writes
from _lib.common import location as locations
from _lib.common.writes import Refused
from _lib.records import acting
from _lib.records.acting import Context


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product set-location",
        description="Record the folder that holds the project's principles and products, "
        "relative to the repository's top. Running it is the consent.",
    )
    made.add_argument("path", help="The folder, such as `product` or `docs/product`.")
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    path = str(args.path).rstrip("/") or str(args.path)
    found = locations.problem(ctx.root, path)
    if found is not None:
        raise Refused(f"`{path}` cannot hold the principles and products: it {found}")
    try:
        recorded = locations.recorded(ctx.root)
    except configuration.ConfigRefused as exc:
        raise Refused(str(exc)) from exc
    if recorded == path:
        ctx.say(
            f"`{path}/` is recorded already as where the principles and products live; "
            f"nothing changed."
        )
        return
    in_use = recorded if recorded is not None else locations.DEFAULT
    held = _files_in(ctx, in_use) if path != in_use else []
    if held:
        raise Refused(
            f"the principles and products live in `{in_use}/`, which holds `{held[0]}`: move the "
            f"folder to `{path}/` first, then record it"
        )
    files = writes.Files(ctx.root, writes.Target(path, record=True))
    acting.content(ctx, files, f"The principles and products live in `{path}/` from now on.")


def _files_in(ctx: Context, folder: str) -> list[str]:
    """The files of the capability's the folder `folder` holds."""
    if locations.problem(ctx.root, folder) is not None or not (ctx.root / folder).is_dir():
        return []
    try:
        return [
            rel for rel in listing.files(ctx.root, folder) if layout.schema_named(ctx.root, rel)
        ]
    except listing.ListingFailed as exc:
        raise Refused(f"`{folder}/` cannot be read: {exc}") from exc


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
