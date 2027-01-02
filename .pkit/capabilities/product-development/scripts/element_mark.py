#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — element mark, `pkit product element mark <id> product|scene
--why [--stands-for <id> | --stands-for-people <words>] [--person-decided]`: move an element's mark,
from product to scene or from scene to product, on the person's yes, with why (DEC-007 point 3):
product, a piece of what the product is, or scene, shown around the product to set the moment it is
used. The element keeps its id, and the marks of those it contains stay as they are. A move to
product clears what the element stood for, which its history keeps, with the mark before, why, who
and the moment; a move to scene may say what it stands for, and its question names what it stood for
before. No fingerprint covers a mark, so nothing needs a look, and the command lists the sketches
that show the element. Refused for an element the location
does not hold, a mark it has already, a move to product given what it stands for, and one of an
element that takes after what the product leaves out, or that is said to be invented, with nothing
new named, and takes after something (DEC-020 point 3). The person's
word: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Mapping
from datetime import date, datetime
from typing import Any

from _lib.application import running
from _lib.common import ids
from _lib.common.reading import as_mapping
from _lib.common.writes import Refused
from _lib.real_use.origins import origin_clash, origins
from _lib.records import acting, kinds
from _lib.records.acting import Context
from _lib.records.elements import element_writes, elements
from _lib.records.shaping.shaping_writes import quoted
from _lib.sketches import sketch_lines


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product element mark",
        description="Move an element's mark to product or to scene, with why. The person's word: "
        "asked at a terminal, needed off one.",
    )
    made.add_argument("id", help="The element's id, such as `bike-repair--el-004-spares-drawer`.")
    made.add_argument(
        "mark",
        choices=elements.MARKS,
        help="`product`, a piece of what the product is, or `scene`, shown around the product to "
        "set the moment it is used.",
    )
    element_writes.stands_for_flags(made)
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    with element_writes.acting_on(ctx, args.id) as acted:
        before = acted.record.data
        if before.get(elements.MARK) == args.mark:
            raise Refused(
                f"the element `{acted.id}` is marked {args.mark} already: `pkit product element "
                f"change` changes its words, or what a scene element stands for"
            )
        stood = element_writes.stands_for(acted.held, acted.product, args)
        element_writes.scene_only(args.mark, stood)
        fields = {elements.MARK: args.mark, elements.STANDS_FOR: stood}
        changed = element_writes.changed(ctx, before, fields, why)
        number = ids.read_numbered(acted.id)
        assert number is not None
        keeps = origins.kept(ctx.root, acted.held, acted.product)
        origin_clash.marked_product(keeps, acted.id, number.number, changed)
        element_writes.write(
            ctx,
            acted,
            changed,
            f"Marked the element `{acted.id}` {args.mark}",
            question=f"Move the mark of the element `{acted.id}` from "
            f"{before.get(elements.MARK)} to {args.mark}{_standing(before, stood)}, because "
            f"{quoted(why)}?",
            decided=args.person_decided,
        )
        for line in sketch_lines.showing_lines(acted.held, acted.id, ""):
            ctx.say(line)


def _standing(before: Mapping[str, Any], stood: Mapping[str, Any] | None) -> str:
    """What the move does to what the element stands for: what it stands for from now on, what the
    move clears, or what it stood for once, which the person may set again."""
    if stood:
        return f", standing for {elements.stood_said(stood)}"
    cleared = as_mapping(before.get(elements.STANDS_FOR))
    if cleared:
        said = elements.stood_said(cleared)
        return f", no longer standing for {said}, which its history keeps"
    once = [as_mapping(each) for each in elements.before(before, elements.STANDS_FOR) if each]
    if once:
        said = elements.stood_said(once[-1])
        return f", standing for nothing, though it once stood for {said}"
    return ""


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
