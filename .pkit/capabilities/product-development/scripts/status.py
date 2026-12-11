#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — status, `pkit product status`: where the principles stand, one
line for each with its support worked out from the person's verdicts, beside it the studies found to
go against it and the verdicts given on an earlier version (DEC-001 point 5; DEC-002 point 11);
read-only, and thin until the products it will also brief on exist."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib import acting, support, views
from _lib.acting import Context


def parser() -> argparse.ArgumentParser:
    return argparse.ArgumentParser(
        prog="pkit product status",
        description="List the principles and their support. Read-only.",
    )


def run(args: argparse.Namespace, ctx: Context) -> None:
    found = views.seen(ctx.root)
    if found is None or not found.held.principles:
        where = f"`{found.where.path}/`" if found is not None else "the location"
        ctx.say(f"No principles yet in {where}: `pkit product new-principle` starts one.")
        return
    origin = "recorded" if found.where.recorded else "the default, not recorded yet"
    ctx.say(f"Principles in `{found.where.path}/` ({origin}):")
    for principle_id, record in sorted(found.held.principles.items()):
        verdicts = support.verdicts(record.data, found.held.research_of(principle_id))
        beside = views.apart(verdicts)
        line = f"  {principle_id}  {support.support(verdicts):<10}  {record.data.get('title', '')}"
        ctx.say(f"{line}{'  (' + '; '.join(beside) + ')' if beside else ''}")


def main() -> int:
    return acting.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
