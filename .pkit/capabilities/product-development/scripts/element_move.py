#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — element move, `pkit product element move <id> (--container <id>
| --no-container) --why [--person-decided]`: move an element to another container, or out to a root
of the tree, on the person's yes, with why (DEC-007 point 3). What it contains moves with it, and no
mark changes. Its history keeps the container before, why, who and the moment. Refused for an
element or a container the location does not hold, a container of another product, and one the
element contains, at any depth, or is itself, so the elements stay a tree, and a move after which
one would go back to itself through what it is a kind of (DEC-021 point 3). Where a kind then takes
over a general part, or no longer does, since what stands in place of it moved, the question and the
answer say so. The person's word: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Mapping
from datetime import date, datetime
from typing import Any

from _lib.application import running
from _lib.common import ids
from _lib.common.model import Record
from _lib.common.writes import Refused
from _lib.records import acting, kinds
from _lib.records.acting import Context
from _lib.records.elements import element_writes, elements, taken_over_changes
from _lib.records.elements.taken_over import Tree
from _lib.records.recording import Acted
from _lib.records.shaping.shaping_writes import quoted


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product element move",
        description="Move an element to another container, or to the top of the tree, with why. "
        "The person's word: asked at a terminal, needed off one.",
    )
    made.add_argument("id", help="The element's id, such as `bike-repair--el-004-spares-drawer`.")
    where = made.add_mutually_exclusive_group(required=True)
    where.add_argument("--container", metavar="ID", help=kinds.CONTAINER.asks)
    where.add_argument(
        "--no-container",
        action="store_true",
        help="Have no element contain it: it is then a root of the tree.",
    )
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    with element_writes.acting_on(ctx, args.id) as acted:
        token = _container(acted, args.container) if args.container is not None else None
        changed = element_writes.changed(ctx, acted.record.data, {elements.CONTAINER: token}, why)
        _leads_to_no_circle(acted, changed)
        then = taken_over_changes.told(acted, changed)
        named = kinds.CONTAINER.said(changed)
        place = f"into {named}" if token is not None else "to the top of the tree"
        element_writes.write(
            ctx,
            acted,
            changed,
            f"Moved the element `{acted.id}` {place}",
            question=f"Move the element `{acted.id}`, contained by "
            f"{kinds.CONTAINER.said(acted.record.data)}, {place}, because {quoted(why)}?"
            f"{f' {then}' if then else ''}",
            decided=args.person_decided,
        )
        if then:
            ctx.say(then)


def _container(acted: Acted, given: str) -> str:
    """The container `given` names, as the element keeps it. Raises Refused for the element itself
    and for one it contains."""
    kept = element_writes.contained_by(acted.held, acted.product, given)
    [container] = kinds.CONTAINER.ids(kept)
    if acted.id in (container, *elements.containers(acted.held, container)):
        raise Refused(
            f"`{container}` is `{acted.id}` itself, or lies within it, and no element contains "
            f"itself: move `{container}` out first, or choose another container"
        )
    return str(kept[elements.CONTAINER])


def _leads_to_no_circle(acted: Acted, changed: Mapping[str, Any]) -> None:
    """Refuse a move after which an element goes back to itself through what elements contain and
    what they are a kind of (DEC-021 point 3)."""
    record = Record(acted.record.rel, changed)
    after = Tree.of(acted.held.with_record(ids.ELEMENT_NAMESPACE, record), acted.product)
    before = Tree.of(acted.held, acted.product)
    for each in after.general:
        if after.goes_back_to_itself(each) and not before.goes_back_to_itself(each):
            raise Refused(
                f"there, `{each}` would go back to itself through `{after.general[each]}`, which "
                f"it is a kind of: no element does, through what elements contain and what they "
                f"are a kind of"
            )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
