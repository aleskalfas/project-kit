#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — new-factor, `pkit product new-factor <product> --title
--statement --kind change|shift|condition`: add a factor of a product's context other than a
principle, judged for this product at this time, its id the product's and the next number never
given, `<product>--fa-<NNN>`, written in the product's folder (DEC-002 points 6 and 8); content, so
it asks nothing, and it prints the id it gives."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib import acting, starting
from _lib.acting import Context


def parser() -> argparse.ArgumentParser:
    return starting.parser(
        starting.FACTOR,
        "Add a factor of a product's context other than a principle: a change under way, a "
        "shift in what people do, or a condition that may not last.",
    )


def run(args: argparse.Namespace, ctx: Context) -> None:
    starting.start(ctx, args, starting.FACTOR)


def main() -> int:
    return acting.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
