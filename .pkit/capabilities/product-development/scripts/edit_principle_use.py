#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — edit-principle-use, `pkit product edit-principle-use <id>
[--mechanism] [--outcome] [--person-decided]`: change a principle use's argument, each given field
replacing its words whole, its id and its principle never changing (DEC-002 points 7 and 9); the
file is written only where its content changes, and then keeps again the fingerprints of its
principle and of the product's intended experience as they now stand; the argument is the person's
judgement (DEC-001 point 3), so each change is asked at a terminal and needed off one, and records
who gave it and the day (DEC-002 points 2 and 10)."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib.application import running
from _lib.common import ids
from _lib.records import editing, kinds, resting
from _lib.records.acting import Context


def parser() -> argparse.ArgumentParser:
    return editing.parser(kinds.PRINCIPLE_USE, ids.PRINCIPLE_USE_NAMESPACE, "habit-app--pu-001")


def run(args: argparse.Namespace, ctx: Context) -> None:
    editing.edit(ctx, args, kinds.PRINCIPLE_USE, ids.PRINCIPLE_USE_NAMESPACE, resting.on_argument)


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
