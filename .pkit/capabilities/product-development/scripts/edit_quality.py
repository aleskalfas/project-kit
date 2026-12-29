#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — edit-quality, `pkit product edit-quality <id> [--title]
[--statement]`: change a quality's words, each given field replacing its words whole, its id never
changing (DEC-002 points 7 and 8); the file is written only where its content changes, and then
keeps again the fingerprint of the product's intended experience as it now stands; content, so it
asks nothing."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib.application import running
from _lib.common import ids
from _lib.records import editing, kinds, resting
from _lib.records.acting import Context


def parser() -> argparse.ArgumentParser:
    return editing.parser(kinds.QUALITY, ids.QUALITY_NAMESPACE, "habit-app--qu-001")


def run(args: argparse.Namespace, ctx: Context) -> None:
    editing.edit(ctx, args, kinds.QUALITY, ids.QUALITY_NAMESPACE, resting.on_experience)


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
