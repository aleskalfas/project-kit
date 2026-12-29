#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — edit-choice, `pkit product edit-choice <id> [--title]
[--statement] [--rests-on <id>...] [--elements <id>...] [--person-decided]`: change a product
choice, each given field replacing its words whole, the records given replacing those it rested on
and the elements given those it concerned, none for none, its id never changing (DEC-002 points 6
and 7; DEC-007 point 3); the file is written only where its content changes, and then keeps again
the fingerprint of each record it rests on as it now stands; a change to what it rests on, or to
the elements it concerns, is the person's judgement (DEC-001 point 3), asked at a terminal and
needed off one, and records who gave it and the day (DEC-002 points 2 and 10), and a change to its
title or statement alone is content, so it asks nothing."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib.application import running
from _lib.common import ids
from _lib.records import editing, kinds, resting
from _lib.records.acting import Context

_NAMES = kinds.NAMES[ids.CHOICE_NAMESPACE]


def parser() -> argparse.ArgumentParser:
    return editing.parser(kinds.CHOICE, ids.CHOICE_NAMESPACE, "habit-app--ch-001", _NAMES)


def run(args: argparse.Namespace, ctx: Context) -> None:
    editing.edit(ctx, args, kinds.CHOICE, ids.CHOICE_NAMESPACE, resting.on_choice, _NAMES)


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
