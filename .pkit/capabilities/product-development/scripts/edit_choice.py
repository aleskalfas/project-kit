#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — edit-choice, `pkit product edit-choice <id> [--title]
[--statement] [--rests-on <id>...] [--person-decided]`: change a product choice, each given field
replacing its words whole and the records given replacing those it rested on, its id never changing
(DEC-002 points 6 and 7); the file is written only where its content changes, and then keeps again
the fingerprint of each record it rests on as it now stands; a change to what it rests on is the
person's judgement (DEC-001 point 3), asked at a terminal and needed off one, and records who gave
it and the day (DEC-002 points 2 and 10), and a change to its title or statement alone is content,
so it asks nothing."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib import acting, editing, ids, kinds, resting
from _lib.acting import Context


def parser() -> argparse.ArgumentParser:
    return editing.parser(kinds.CHOICE, ids.CHOICE_NAMESPACE, "habit-app--ch-001", kinds.RESTS)


def run(args: argparse.Namespace, ctx: Context) -> None:
    editing.edit(ctx, args, kinds.CHOICE, ids.CHOICE_NAMESPACE, resting.on_choice, kinds.RESTS)


def main() -> int:
    return acting.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
