#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — new-factor, `pkit product new-factor <product> --title
--statement --kind change|shift|condition [--person-decided]`: add a factor of a product's context
other than a principle, judged for this product at this time, its id the product's and the next
number never given, `<product>--fa-<NNN>`, written in the product's folder (DEC-002 points 6 and 8);
that it bears on the product is the person's judgement (DEC-001 point 3), so it is asked at a
terminal and needed off one, and the file records who gave it and the day (DEC-002 points 2 and
10); it prints the id it gives."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib.application import running
from _lib.records import starting
from _lib.records.acting import Context


def parser() -> argparse.ArgumentParser:
    return starting.parser(
        starting.FACTOR,
        "Add a factor of a product's context other than a principle: a change under way, a "
        "shift in what people do, or a condition that may not last. The person's judgement: "
        "asked at a terminal, needed off one.",
    )


def run(args: argparse.Namespace, ctx: Context) -> None:
    starting.start(ctx, args, starting.FACTOR)


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
