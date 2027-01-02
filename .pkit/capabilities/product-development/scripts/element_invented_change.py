#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — element invented change, `pkit product element invented change
<element> (--new <words> | --clear new) --why [--person-decided]`: change what is new or different
in an element said to be invented, on the person's yes (product-development DEC-020 point 3). The
file of links keeps what stood before, why, who and the moment.

Refused for an element not said to be invented, and for clearing what is new in one that takes after
a real thing. The id is read by its number. The person's word: asked at a terminal, needed off
one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.real_use.origins import invented, invented_writes
from _lib.real_use.takes_after import takes_after_commits
from _lib.records import acting, kinds
from _lib.records.acting import Context
from _lib.records.elements import element_writes
from _lib.records.shaping.shaping_writes import quoted


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product element invented change",
        description="Change what is new or different in an element, with why. Asked at a terminal, "
        "needed off one.",
        epilog="Example: pkit product element invented change coat--el-002-patch --new 'It comes "
        "off, and turns over' --why 'Both sides are to be worn'",
    )
    made.add_argument("element", help="The element's id, such as `coat--el-002-patch`.")
    invented_writes.WORDS.add_flags(made, required=False)
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    new = invented_writes.WORDS.changed({}, args).get(invented.NEW)
    with element_writes.acting_on(ctx, args.element) as acted:
        record = invented_writes.changed(ctx, acted, new, why)
        if record is None:
            ctx.say(f"What is new in `{acted.id}` says that already; nothing changed.")
            return
        now = f"to read {quoted(new)}" if new else "to name nothing"
        waits = takes_after_commits.of_file(ctx.root, acted.held, acted.product, record)
        acting.act(
            ctx,
            acted.files,
            f"Changed what is new in `{acted.id}`: `{record.rel}`.",
            question=f"Change what is new or different in `{acted.id}` {now}, because "
            f"{quoted(why)}?",
            decided=args.person_decided,
        )
        for line in waits:
            ctx.say(line)


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
