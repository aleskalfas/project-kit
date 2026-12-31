#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — element takes-after change, `pkit product element takes-after
change <element> <used-thing> [--take <words>] [--models <id>... | --in-general] --why
[--person-decided]`: change what to take from a used thing an element takes after, or which models
of it are meant, on the person's yes (product-development DEC-016 point 1). The link's history keeps
what stood before, why, who and the moment. The element and the thing tell the link, and stay: to
take after another thing, write another link, and drop this one.

A changed link is an answered one, so it keeps what the field says of the thing and its pieces as
it now stands. Where that differs from what it kept, the question shows both, and so does the
answer of a write whose question was not asked. A link whose thing was set aside may be changed
too, and then keeps nothing of the field.

Refused, writing nothing: an element that does not take after the thing, a change of nothing, and a
model as `new` refuses one. The element's id is read by its number. The person's word: asked at a
terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common.writes import Refused
from _lib.real_use.takes_after import takes_after_commits, takes_after_lines, takes_after_writes
from _lib.records import acting, kinds
from _lib.records.acting import Context
from _lib.records.elements import element_writes


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product element takes-after change",
        description="Change what to take from a real thing an element takes after, or which models "
        "of it you mean, with why. Asked at a terminal, needed off one.",
        epilog="Example: pkit product element takes-after change cafe--el-001-order-wheel "
        "cafe--fp-001-baristas-side--ut-001 --take 'One slow pull, and the hand feels it give' "
        "--why 'The way back is no longer what we want from it'",
    )
    made.add_argument("element", help="The element's id, such as `cafe--el-001-order-wheel`.")
    made.add_argument(
        "thing",
        help="The used thing it takes after, by its id, such as "
        "`cafe--fp-001-baristas-side--ut-001`.",
    )
    takes_after_writes.WORDS.add_flags(made, required=False)
    meant = made.add_mutually_exclusive_group()
    meant.add_argument(
        "--models",
        nargs="+",
        metavar="MODEL",
        help="The models of the thing you mean, each by its id or its name, in place of all those "
        "you meant.",
    )
    meant.add_argument(
        "--in-general",
        action="store_true",
        help="Mean the thing in general, and none of its models.",
    )
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    take = takes_after_writes.WORDS.given(args).get("take")
    models = [] if args.in_general else args.models
    if take is None and models is None:
        raise Refused("give what to change: `--take`, `--models` or `--in-general`")
    with element_writes.acting_on(ctx, args.element) as acted:
        planned = takes_after_writes.changed(ctx, acted, str(args.thing), take, models, why)
        if planned is None:
            ctx.say(f"The link of `{acted.id}` to `{args.thing}` says that already.")
            return
        assert planned.before is not None
        waits = takes_after_commits.lines(
            ctx.root, acted.held, acted.product, planned.record.rel, planned.links
        )
        acting.act(
            ctx,
            acted.files,
            f"Changed what `{acted.id}` takes from `{planned.after.thing.id}`: "
            f"`{planned.record.rel}`.",
            question=takes_after_lines.asks_change(planned.before, planned.after, planned.open),
            decided=args.person_decided,
        )
        if args.person_decided:
            for line in takes_after_lines.since(planned.before, planned.after):
                ctx.say(line)
        for line in waits:
            ctx.say(line)


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
