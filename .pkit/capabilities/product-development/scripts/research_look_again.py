#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — research look-again, `pkit product research look-again
<picture>... [--person-decided]`: have kept pictures looked at once more, on the person's yes, for a
title and for where each thing in them is (DEC-013 point 3). It takes the pictures' ids and nothing
else, neither words nor an address, and asks no site for anything. It asks with what the looks may
cost at most, and says that each picture goes to the model's provider again.

Each picture is looked at as the first look was, with the same caption and the same words for what
was looked for, in a run of its own by the capability's picture viewer, as many at once as one call
may ask for (`looking_again`). What the call's time leaves no room for is named, with the
command to run again: the one yes covers all it names. A look that failed leaves its picture as it
was.

The new descriptions wait on this computer (`waiting_descriptions`), and nothing of the
project changes: `take-in-descriptions` takes them in, on the person's second yes.

A picture is refused, with why, and the others are looked at (`second_looks`): one that was
removed or changed, or has no file in this checkout, whose words address whoever looks, whose
description says already where its things are or is a second look's, or that a sketch request names.
Neither the counts of a part's looks nor that its report is saved holds here.

Exit codes:
  0  answered: each picture looked at once more, or why not
  1  refused, and none was looked at
  2  usage error
  3  the person's word is needed, and none was looked at"""

from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from _lib.application import running
from _lib.application.second_look import second_looks, waiting_descriptions
from _lib.common import numbering, writes
from _lib.common.phrasing import count
from _lib.common.plain_text import one_line
from _lib.common.writes import Files, Refused
from _lib.pictures import field_pictures, part_pictures, picture_limits, project_pictures
from _lib.pictures.looking import looking_again, picture_viewer
from _lib.pictures.looking.picture_viewer import NotLooked, ToLookAt
from _lib.pictures.picture_limits import LookLimits
from _lib.real_use import kept_pictures
from _lib.records import acting, recording
from _lib.records.acting import Context


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product research look-again",
        description="Have pictures a report keeps looked at once more, so that each gets a title "
        "and says where its things are. Each goes to the model's provider again. The new "
        "descriptions wait on this computer until you have seen them and say yes to them. Asked "
        "at a terminal, needed off one.",
        epilog="Example: pkit product research look-again "
        "cafe--ex-001-espresso-machines--01-lever-machines--pic-003",
    )
    made.add_argument(
        "pictures",
        nargs="+",
        metavar="picture",
        help="A picture's id: its report's id and its code, joined by `--`, such as "
        "`cafe--ex-001-espresso-machines--01-lever-machines--pic-003`.",
    )
    acting.person_decided(made)
    return made


@dataclass
class Sorted:
    """The pictures asked for: those to look at, by their ids; those looked at before, whose new
    description waits; and why each of the others is refused."""

    looking: dict[str, ToLookAt] = field(default_factory=dict)
    waiting: list[str] = field(default_factory=list)
    refused: dict[str, str] = field(default_factory=dict)


def run(args: argparse.Namespace, ctx: Context) -> None:
    part_pictures.refuse_unless_left_out(ctx.root)
    found = _sorted(ctx.root, list(dict.fromkeys(str(each) for each in args.pictures)))
    if not found.looking:
        if not found.waiting:
            raise Refused(f"no picture is left to look at: {_told(found.refused)}")
        _say(ctx, found, {})
        return
    limits = picture_limits.read_looks()
    acting.consent(ctx, _question(found, limits), args.person_decided)
    by = time.monotonic() + picture_limits.read().call

    def keep(picture_id: str, description: Mapping[str, Any]) -> None:
        read = project_pictures.read_id(picture_id)
        with numbering.locked(ctx.root):
            part = waiting_descriptions.of_report(ctx.root, read.report)
            waiting_descriptions.keep(part, read.code, description)

    _say(ctx, found, looking_again.at_all(ctx.root, found.looking, by, limits, keep))


def _sorted(root: Path, asked: Sequence[str]) -> Sorted:
    """What is to become of each picture `asked` for. Raises Refused for an id of another form, or
    of no picture a report's record holds."""
    held = recording.held(Files(root, writes.recorded_alone(root, "a second look")))
    recorded = {each: project_pictures.found(held, each) for each in asked}
    found = Sorted()
    for picture_id, picture in kept_pictures.named(root, held, asked).items():
        read = project_pictures.read_id(picture_id)
        if why := second_looks.why_not(held, picture_id, picture):
            found.refused[picture_id] = why
        elif read.code in waiting_descriptions.read(
            waiting_descriptions.of_report(root, read.report)
        ):
            found.waiting.append(picture_id)
        else:
            assert picture.file is not None
            found.looking[picture_id] = field_pictures.to_look_at(
                recorded[picture_id], root / picture.file.rel
            )
    return found


def _question(found: Sorted, limits: LookLimits) -> str:
    """The question that takes the person's yes, with what it may cost at most."""
    many = len(found.looking)
    pictures = count(many, "picture", "pictures")
    looks = count(many, "look", "looks")
    dollars = many * limits.cents / 100
    refused = f" Not looked at: {_told(found.refused)}." if found.refused else ""
    return (
        f"Look once more at {pictures}, for a title and for where each thing is: "
        f"{_quoted(found.looking)}? That is at most {looks}, about {dollars:.2f} US dollars at "
        f"the most, and each picture goes to the model's provider again, with its caption and "
        f"what was looked for. A look that fails is not run again on this yes. The new "
        f"descriptions wait on this computer until you have seen them and say yes to them, and "
        f"until then the report keeps the old ones.{refused}"
    )


def _say(ctx: Context, found: Sorted, missing: Mapping[str, NotLooked]) -> None:
    """Say what became of each picture, `missing` holding why some were not looked at, and what
    comes next."""
    left = [each for each, why in missing.items() if why.why == picture_viewer.NO_TIME]
    failed = {each: str(why) for each, why in missing.items() if each not in left}
    looked_at = [each for each in found.looking if each not in missing]
    if looked_at:
        ctx.say(
            f"Looked once more at {_quoted(looked_at)}. What came of it waits on this computer, "
            f"and nothing of the project changed."
        )
    if found.waiting:
        ctx.say(f"Looked at before, and waiting for a yes already: {_quoted(found.waiting)}.")
    if failed:
        ctx.say(
            f"Not looked at, and left as they were: {_told(failed)}. Trying again takes a new yes."
        )
        for each in failed:
            if missing[each].told:
                print(f"{each}: {one_line(missing[each].told)}", file=ctx.err)
    if found.refused:
        ctx.say(f"Refused: {_told(found.refused)}.")
    if left:
        ctx.say(
            f"Left, since the time of one call ran out: {_quoted(left)}. The yes covers them, so "
            f"run again: `pkit product research look-again {' '.join(left)} "
            f"{acting.PERSON_DECIDED}`"
        )
    for report in dict.fromkeys(
        project_pictures.read_id(each).report for each in (*looked_at, *found.waiting)
    ):
        ctx.say(
            f"The person sees the new descriptions on the page `pkit product research "
            f"show-pictures {report}` builds. Their yes to them is `pkit product research "
            f"take-in-descriptions {report}`."
        )


def _quoted(picture_ids: Iterable[str]) -> str:
    return ", ".join(f"`{each}`" for each in picture_ids)


def _told(why: Mapping[str, str]) -> str:
    """Each picture with why."""
    return "; ".join(f"`{each}`, since {said}" for each, said in why.items())


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
