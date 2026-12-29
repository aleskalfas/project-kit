#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — new-quality, `pkit product new-quality <product> --title
--statement`: add a quality the product must have for the interaction its intended experience
states, its id the product's and the next number never given, `<product>--qu-<NNN>`, written in the
product's folder and resting on the experience as it now stands, kept as its fingerprint (DEC-002
points 6 to 8); refused while no experience is stated; content, so it asks nothing, and it prints
the id it gives."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib.application import running
from _lib.records import starting
from _lib.records.acting import Context


def parser() -> argparse.ArgumentParser:
    return starting.parser(
        starting.QUALITY,
        "Add a quality the product must have for the interaction its intended experience "
        "states, such as calm, or forgiving.",
    )


def run(args: argparse.Namespace, ctx: Context) -> None:
    starting.start(ctx, args, starting.QUALITY)


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
