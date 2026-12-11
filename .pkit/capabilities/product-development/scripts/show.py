#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — show, `pkit product show <id>`: a principle as its file says it,
its support worked out from the verdicts in its research file, and each study cited for it with the
person's verdict, who gave it and when, a verdict given on an earlier version of the principle shown
apart since it counts for nothing (DEC-001 point 5; DEC-002 points 7 and 10); read-only."""

from __future__ import annotations

import argparse
import sys
from datetime import date

from _lib import acting, fingerprint, principles, support, views
from _lib.acting import Context
from _lib.writes import Refused

#: How a verdict that does not count reads, by how its fingerprint stands.
_NOT_COUNTING = {
    fingerprint.DIFFERS: (
        "given on an earlier version of the principle: counts for nothing until given again"
    ),
    fingerprint.UNKNOWN_FORM: (
        "its fingerprint is of a form this version does not know: counts for nothing"
    ),
    fingerprint.UNREADABLE: "its fingerprint cannot be checked: counts for nothing",
}


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product show",
        description="Show a principle, its support, and each study cited for it with your "
        "verdict. Read-only.",
    )
    made.add_argument("id", help="The principle's id, such as `habits-lab--pri-007`.")
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    found = views.seen(ctx.root)
    record = found.held.principle(args.id) if found is not None else None
    if found is None or record is None:
        where = f"`{found.where.path}/`" if found is not None else "the location"
        raise Refused(f"{where} holds no principle `{args.id}`")
    verdicts = support.verdicts(record.data, found.held.research_of(args.id))
    ctx.say(f"{args.id}  {record.data.get('title', '')}")
    beside = views.apart(verdicts)
    ctx.say(f"  support: {support.support(verdicts)}{'; ' if beside else ''}{'; '.join(beside)}")
    for name, label in principles.FIELDS.items():
        if name != "title" and record.data.get(name):
            ctx.say(f"  {label}: {_indented(str(record.data[name]))}")
    ctx.say("  studies:" if verdicts else "  studies: none yet")
    for each in verdicts:
        ctx.say(f"    {each.study}  {each.verdict}  ({each.by}, {each.on})")
        if not each.current:
            ctx.say(f"      {_NOT_COUNTING.get(each.standing, 'counts for nothing')}")
    ctx.say(f"  file: {record.rel}")


def _indented(text: str) -> str:
    """`text` with each line after its first indented under the field it belongs to."""
    return text.strip().replace("\n", "\n    ")


def main() -> int:
    return acting.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
