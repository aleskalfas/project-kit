#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — new-principle-use, `pkit product new-principle-use <product>
--principle <id> --mechanism --outcome [--person-decided]`: argue that a principle works in a
product (DEC-001 point 6; DEC-002 points 6, 7 and 9): its principle, and in this product's setting
the mechanism through which its product choices work on people and the outcome expected, its id the
product's and the next number never given, `<product>--pu-<NNN>`, written in the product's folder
with its findings file beside it, which starts empty; it rests on its principle and on the
product's intended experience as they now stand, kept as their fingerprints, so it is refused while
no experience is stated; the argument is the person's judgement (DEC-001 point 3), so it is asked
at a terminal and needed off one, and the file records who gave it and the day (DEC-002 points 2
and 10); it prints the id it gives."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib.application import running
from _lib.records import starting
from _lib.records.acting import Context


def parser() -> argparse.ArgumentParser:
    return starting.parser(
        starting.PRINCIPLE_USE,
        "Argue that a principle works in the product: in its setting, the mechanism through "
        "which its product choices work on people, and the outcome expected. The person's "
        "judgement: asked at a terminal, needed off one.",
    )


def run(args: argparse.Namespace, ctx: Context) -> None:
    starting.start(ctx, args, starting.PRINCIPLE_USE)


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
