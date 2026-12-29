#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — edit-principle, `pkit product edit-principle <id> [--title]
[--statement] [--field] [--mechanism] [--in-full] [--where-it-holds] [--clear <field>]`: change a
principle's words, each given field replacing its words whole, its id never changing (DEC-002 points
5 and 7); the file is written only where its content changes, and each verdict that judged it as it
stood then counts for nothing until the person gives it again, which the command says; content, so
it asks nothing."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib.application import running
from _lib.common import ids
from _lib.records import editing, kinds
from _lib.records.acting import Context


def parser() -> argparse.ArgumentParser:
    return editing.parser(kinds.PRINCIPLE, ids.PRINCIPLE_NAMESPACE, "habits-lab--pri-007")


def run(args: argparse.Namespace, ctx: Context) -> None:
    editing.edit(ctx, args, kinds.PRINCIPLE, ids.PRINCIPLE_NAMESPACE)


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
