#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — edit-factor, `pkit product edit-factor <id> [--title]
[--statement] [--kind] [--person-decided]`: change the words of a factor of a product's context,
each given field replacing its words whole, its id never changing (DEC-002 points 7 and 8); the file
is written only where its content changes, and each verdict that judged it as it stood then counts
for nothing until the person gives it again, which the command says; a change to its statement is
the person's judgement (DEC-001 point 3), asked at a terminal and needed off one, and records who
gave it and the day (DEC-002 points 2 and 10), and a change to its title or kind alone is content,
so it asks nothing."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib.application import running
from _lib.common import ids
from _lib.records import editing, kinds
from _lib.records.acting import Context


def parser() -> argparse.ArgumentParser:
    return editing.parser(kinds.FACTOR, ids.FACTOR_NAMESPACE, "habit-app--fa-001")


def run(args: argparse.Namespace, ctx: Context) -> None:
    editing.edit(ctx, args, kinds.FACTOR, ids.FACTOR_NAMESPACE)


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
