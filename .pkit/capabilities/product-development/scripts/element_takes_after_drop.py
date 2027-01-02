#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — element takes-after drop, `pkit product element takes-after drop
<element> <used-thing> --why [--person-decided]`: have an element take after a used thing no longer,
on the person's yes (product-development DEC-016 point 1). The link stays in the product's file of
links, dropped, with all it said, why, who and the moment. The element and the field place stay as
they are, and a new link of the two may be written later. In a product split off, a real thing kept
by name alone is dropped by that name (DEC-006 point 6). Where an element then comes from otherwise,
such as one with something new in it that took after nothing else, and so reads as invented, the
question and the answer say so (DEC-020 point 3).

Refused for an element that does not take after the thing, or no longer does. The element's id is
read by its number. The person's word: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.real_use.origins import kept_name_writes, origin_changes
from _lib.real_use.takes_after import takes_after_commits, takes_after_lines, takes_after_writes
from _lib.records import acting, kinds
from _lib.records.acting import Context
from _lib.records.elements import element_writes
from _lib.records.shaping.shaping_writes import quoted


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product element takes-after drop",
        description="Have an element take after a real thing no longer, with why. The link stays, "
        "dropped, with all it said. Asked at a terminal, needed off one.",
        epilog="Example: pkit product element takes-after drop cafe--el-001-order-wheel "
        "cafe--fp-001-baristas-side--ut-001 --why 'The wheel turns both ways now'",
    )
    made.add_argument("element", help="The element's id, such as `cafe--el-001-order-wheel`.")
    made.add_argument(
        "thing",
        help="The used thing it takes after, by its id, such as "
        "`cafe--fp-001-baristas-side--ut-001`, or, in a product split off, its name as `show` on "
        "the element gives it.",
    )
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    with element_writes.acting_on(ctx, args.element) as acted:
        named = kept_name_writes.dropped(ctx, acted, str(args.thing), why)
        if named is not None:
            waits = takes_after_commits.of_file(ctx.root, acted.held, acted.product, named)
            then = origin_changes.told(acted, named)
            acting.act(
                ctx,
                acted.files,
                f"Dropped that `{acted.id}` takes after {quoted(args.thing)}: `{named.rel}`.",
                question=f"Have `{acted.id}` take after {quoted(args.thing)} no longer, because "
                f"{quoted(why)}?{f' {then}' if then else ''}",
                decided=args.person_decided,
            )
            for line in (*([then] if then else []), *waits):
                ctx.say(line)
            return
        planned = takes_after_writes.dropped(ctx, acted, str(args.thing), why)
        waits = takes_after_commits.of_file(ctx.root, acted.held, acted.product, planned.record)
        then = origin_changes.told(acted, planned.record)
        acting.act(
            ctx,
            acted.files,
            f"Dropped the link of `{acted.id}` to `{planned.after.thing.id}`: "
            f"`{planned.record.rel}`.",
            question=f"{takes_after_lines.asks_drop(planned.after)}{f' {then}' if then else ''}",
            decided=args.person_decided,
        )
        for line in (*([then] if then else []), *waits):
            ctx.say(line)


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
