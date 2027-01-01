#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — element retire, `pkit product element retire <id> --why
[--person-decided]`: retire an element on the person's yes, with why (DEC-007 point 3): a state
added after the one it started with, with who retired it and the moment. It stays in the tree, never
removed, every reference to it still resolves, and what it contains stays as it is. Refused for an
element the location does not hold, one retired already, and one that others, not retired, are a
kind of (DEC-021 point 3). The person's word: asked at a terminal,
needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common.writes import Refused
from _lib.records import acting, kinds
from _lib.records.acting import Context
from _lib.records.elements import element_writes, elements, kind_of, taken_over
from _lib.records.recording import Acted
from _lib.records.shaping import shaping, shaping_writes
from _lib.records.shaping.shaping_writes import quoted


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product element retire",
        description="Retire an element, with why. It stays in the tree, and what refers to it "
        "still does. The person's word: asked at a terminal, needed off one.",
    )
    made.add_argument("id", help="The element's id, such as `bike-repair--el-004-spares-drawer`.")
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    with element_writes.acting_on(ctx, args.id) as acted:
        data = acted.record.data
        if elements.is_retired(data):
            raise Refused(f"the element `{acted.id}` is retired already")
        _none_takes_over(acted)
        entry = shaping_writes.stamped(ctx, {shaping.STATE: elements.RETIRED, shaping.WHY: why})
        element_writes.write(
            ctx,
            acted,
            shaping_writes.with_state(acted.held, data, entry),
            f"Retired the element `{acted.id}`",
            question=f"Retire the element `{acted.id}`, {element_writes.described(data)}, because "
            f"{quoted(why)}?{_taken_over_again(acted)}",
            decided=args.person_decided,
        )


def _none_takes_over(acted: Acted) -> None:
    """Refuse an element that others, not retired, are a kind of."""
    found = [
        f"`{each}`"
        for each in taken_over.kinds_of(acted.held, acted.id)
        if (record := acted.held.element(each)) and not elements.is_retired(record.data)
    ]
    if found:
        raise Refused(
            f"{', '.join(found)} {'is' if len(found) == 1 else 'are'} a kind of `{acted.id}`, and "
            f"would take over from what is retired: first have each be a kind of another, `pkit "
            f"product element kind-of change`, or of none, `drop`, or retire it"
        )


def _taken_over_again(acted: Acted) -> str:
    """What the question adds for a part that stands in place of a general one, which a retired part
    no longer does."""
    replaced = kind_of.REPLACED.said(acted.record.data)
    if not kind_of.REPLACED.ids(acted.record.data):
        return ""
    return f" {replaced}, in whose place it stands, is then taken over again."


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
