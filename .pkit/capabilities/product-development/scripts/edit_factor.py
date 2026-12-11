#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — edit-factor, `pkit product edit-factor <id> [--title]
[--statement] [--kind]`: change the words of a factor of a product's context, each given field
replacing its words whole, its id never changing (DEC-002 points 7 and 8); the file is written only
where its content changes, and each verdict that judged it as it stood then counts for nothing until
the person gives it again, which the command says; content, so it asks nothing."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib import acting, editing, ids, kinds
from _lib.acting import Context


def parser() -> argparse.ArgumentParser:
    return editing.parser(kinds.FACTOR, ids.FACTOR_NAMESPACE, "habit-app--fa-001")


def run(args: argparse.Namespace, ctx: Context) -> None:
    editing.edit(ctx, args, kinds.FACTOR, ids.FACTOR_NAMESPACE)


def main() -> int:
    return acting.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
