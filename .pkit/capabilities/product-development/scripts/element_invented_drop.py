#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — element invented drop, `pkit product element invented drop
<element> --why [--person-decided]`: take back that an element is invented, or that something in it
is new, on the person's yes (product-development DEC-020 point 3). What was said stays in the file
of links, dropped, with why, who and the moment. The element then comes in full from what it takes
after, or, where it takes after nothing, reads *not said yet*; a kind with no words of its own then
shows its general one's origin (DEC-021 point 3). The question and the answer say so of each element
whose origin then reads otherwise.

Refused for an element not said to be invented. The id is read by its number. The person's word:
asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.real_use.origins import invented_writes, origin_changes
from _lib.real_use.takes_after import takes_after_commits
from _lib.records import acting, kinds
from _lib.records.acting import Context
from _lib.records.elements import element_writes
from _lib.records.shaping.shaping_writes import quoted


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product element invented drop",
        description="Take back that an element is invented, or that something in it is new, with "
        "why. Asked at a terminal, needed off one.",
        epilog="Example: pkit product element invented drop coat--el-002-patch --why 'It is sewn "
        "on, as the old one was'",
    )
    made.add_argument("element", help="The element's id, such as `coat--el-002-patch`.")
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    with element_writes.acting_on(ctx, args.element) as acted:
        record = invented_writes.dropped(ctx, acted, why)
        waits = takes_after_commits.of_file(ctx.root, acted.held, acted.product, record)
        then = origin_changes.told(acted, record)
        acting.act(
            ctx,
            acted.files,
            f"Dropped what was said to be invented of `{acted.id}`: `{record.rel}`.",
            question=f"Take back what is said to be invented of `{acted.id}`, because "
            f"{quoted(why)}?{f' {then}' if then else ''}",
            decided=args.person_decided,
        )
        if then:
            ctx.say(then)
        for line in waits:
            ctx.say(line)


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
