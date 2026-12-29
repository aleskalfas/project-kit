#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — shaping point add, `pkit product shaping point add <id>
[--option <text>]... [--informed-by <id>...] [--variation <id>...] [--elements <id>...]
[--person-decided]`: add to a shaping point, on the person's word, an option weighed, an exploration
or a report of its product that informs it, a variation of its product it belongs to, or an element
of its product it concerns (DEC-006 point 2; DEC-007 point 3). Options are added, never reworded or
removed, and its question and states are left as they are. Refused for a shaping point the location
does not hold, an option, a record or a variation it holds already, an exploration, a report or an
element of another product, a variation of another product or one folded in or split off, a
variation added to a skeleton point, which stays the skeleton's, and a variation in which another
replacing point, not set aside, replaces what it replaces. The person's word: asked at a terminal,
needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime
from typing import Any

from _lib.application import running
from _lib.common import ids, writes
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list
from _lib.common.writes import Refused
from _lib.records import acting, kinds, recording
from _lib.records.acting import Context
from _lib.records.elements import elements
from _lib.records.shaping import shaping, shaping_writes


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product shaping point add",
        description="Add to a shaping point an option, an exploration or a report that informs "
        "it, a variation it belongs to, or an element it concerns. The person's word: asked at a "
        "terminal, needed off one.",
    )
    made.add_argument("id", help="The shaping point's id, such as `bike-repair--sp-004-how-fast`.")
    made.add_argument(
        "--option",
        action="append",
        metavar="TEXT",
        help="An option weighed, in a sentence; give it once for each option.",
    )
    made.add_argument(
        "--informed-by",
        nargs="+",
        metavar="ID",
        help="The explorations and the reports of the product that inform it, by their ids.",
    )
    kinds.BELONGS.add_flag(made, required=False)
    kinds.CONCERNS.add_flag(made, required=False)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    options = shaping_writes.options(args.option)
    files = writes.Files(ctx.root, writes.for_writing(ctx.root))
    held = recording.held(files)
    record = shaping_writes.point(held, args.id)
    product = shaping_writes.product_of(args.id)
    data: dict[str, Any] = dict(record.data)
    said: list[str] = []
    if options:
        data[shaping.OPTIONS] = [*shaping.options_of(data), *_new_options(data, options)]
        said.append(
            f"the option{'s' if len(options) > 1 else ''} "
            f"{', '.join(shaping_writes.quoted(each) for each in options)}"
        )
    if args.informed_by:
        data.update(_informed(held, product, data, args.informed_by))
        said.append(f"informed by {', '.join(f'`{each}`' for each in args.informed_by)}")
    given = kinds.BELONGS.given(args)
    if given:
        data.update(_belongs(held, product, args.id, data, given))
        said.append(f"belonging to {', '.join(f'`{each}`' for each in given)}")
    concerned = kinds.CONCERNS.given(args)
    if concerned:
        added = _concerned(held, product, data, concerned)
        said.append(f"{kinds.CONCERNS.reads} {kinds.CONCERNS.said(added)}")
        data.update(
            kinds.CONCERNS.content(
                {ids.ELEMENT_NAMESPACE: [*kinds.CONCERNS.ids(data), *kinds.CONCERNS.ids(added)]}
            )
        )
    if not said:
        raise Refused(
            "give something to add: `--option`, `--informed-by`, `--variation` or `--elements`"
        )
    shaping_writes.write(
        ctx,
        files,
        held,
        [Record(record.rel, data)],
        f"Added to the shaping point `{args.id}`: `{record.rel}`.",
        question=f"Add to the shaping point `{args.id}`, "
        f"{shaping_writes.quoted(record.data.get(shaping.QUESTION, ''))}, {'; '.join(said)}?",
        decided=args.person_decided,
    )


def _new_options(data: dict[str, Any], options: list[str]) -> list[str]:
    """`options`, refused where the shaping point weighs one of them already."""
    held = shaping.options_of(data)
    for each in options:
        if each in held:
            raise Refused(
                f"the shaping point weighs the option {shaping_writes.quoted(each)} already"
            )
    return options


def _informed(
    held: Holdings, product: str, data: dict[str, Any], given: list[str]
) -> dict[str, Any]:
    """The explorations and reports that inform the shaping point once `given` is added, refused
    where it names one already."""
    named = {*shaping.explorations_of(data), *shaping.reports_of(data)}
    for each in given:
        if each in named:
            raise Refused(f"the shaping point is informed by `{each}` already")
    return shaping_writes.informing(held, product, [*named, *given])


def _concerned(
    held: Holdings, product: str, data: dict[str, Any], given: list[str]
) -> dict[str, Any]:
    """The elements `given` names, as the shaping point keeps them, refused where it names one
    already."""
    for each in given:
        if elements.concerns(data, each):
            raise Refused(f"the shaping point names the element `{each}` already")
    return recording.referenced(held, product, kinds.CONCERNS, given)


def _belongs(
    held: Holdings, product: str, point_id: str, data: dict[str, Any], given: list[str]
) -> dict[str, Any]:
    """The variations the shaping point belongs to once `given` is added. Refused for a skeleton
    point, a variation it belongs to already, one folded in or split off, and one in which another
    replacing point, not set aside, replaces what it replaces."""
    if shaping.is_skeleton(held, data):
        raise Refused(
            f"the shaping point `{point_id}` is the skeleton's, and a skeleton point stays the "
            f"skeleton's: write the question anew in the variation, and set this one aside with why"
        )
    belongs = shaping.variations_of(data)
    for each in given:
        if each in belongs:
            raise Refused(f"the shaping point belongs to `{each}` already")
    added = recording.referenced(held, product, kinds.BELONGS, given)
    shaping_writes.not_ended(held, kinds.BELONGS.ids(added))
    target = shaping.replaced(data)
    if target is not None and shaping_writes.latest_name(data) != shaping.SET_ASIDE:
        shaping_writes.replaceable(held, product, target, kinds.BELONGS.ids(added))
    tokens = sorted(
        {*as_list(data.get(shaping.VARIATIONS)), *as_list(added.get(shaping.VARIATIONS))}
    )
    return {shaping.VARIATIONS: tokens}


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
