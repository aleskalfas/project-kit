#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — new-choice, `pkit product new-choice <product> --title
--statement --rests-on <id>... [--elements <id>...] [--person-decided]`: record a product choice,
one thing the product is or does, the principle uses, qualities and factors of the product it rests
on, one at least (DEC-001 point 1; DEC-002 points 4, 6 and 7), and the elements of the product it
concerns, which it does not rest on (DEC-007 point 3), its id the product's and the next number
never given, `<product>--ch-<NNN>`, written in the product's folder and keeping the fingerprint of
each record it rests on; an id the location does not hold, or a record of another product, is
refused; what it rests on is the person's judgement (DEC-001 point 3), so it is asked at a terminal
and needed off one, and the file records who gave it and the day (DEC-002 points 2 and 10); it
prints the id it gives."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib.application import running
from _lib.records import starting
from _lib.records.acting import Context


def parser() -> argparse.ArgumentParser:
    return starting.parser(
        starting.CHOICE,
        "Record a product choice, one thing the product is or does, and the principle uses, "
        "qualities and factors it rests on. What it rests on is the person's judgement: asked at "
        "a terminal, needed off one.",
    )


def run(args: argparse.Namespace, ctx: Context) -> None:
    starting.start(ctx, args, starting.CHOICE)


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
