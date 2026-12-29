#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — research take-in-descriptions, `pkit product research
take-in-descriptions <report> [--leave-out <code>...] [--person-decided]`: the person's yes to the
new descriptions that `look-again` left waiting for a report's pictures, given once they saw them on
the report's page (DEC-013 point 3). Each takes the old one's place, whole, in the report's record
of its pictures, in the report and in its Markdown copy, with who said yes and the day.

A picture the person turns down, by `--leave-out`, keeps its old description, and the new one is
dropped. So is one that may no longer be taken in, each named with why (`second_looks`): its
picture was removed or changed since, say, or a sketch request names it by now.

Refused, writing nothing: a report the location does not hold or that keeps no picture that was
looked for, a picture to leave out for which nothing waits, and where what waits cannot be read.

Exit codes:
  0  done, or nothing waits
  1  refused, nothing written
  2  usage error
  3  the person's word is needed, nothing written"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date

from _lib.application import running
from _lib.application.second_look import second_looks, waiting_descriptions
from _lib.common import ids
from _lib.common.writes import Refused
from _lib.pictures import field_pictures, picture_acts, report_pictures
from _lib.pictures.picture_acts import Acted, quoted
from _lib.real_use import kept_pictures
from _lib.records import acting
from _lib.records.acting import Context
from _lib.research import notes


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product research take-in-descriptions",
        description="Put the new descriptions of a report's pictures in the place of the old "
        "ones, once you saw them on the report's page. Asked at a terminal, needed off one.",
        epilog="Example: pkit product research take-in-descriptions "
        "cafe--ex-001-espresso-machines--01-lever-machines --leave-out pic-002",
    )
    made.add_argument(
        "report",
        help="The report's id, such as `cafe--ex-001-espresso-machines--01-lever-machines`.",
    )
    made.add_argument(
        "--leave-out",
        dest="left_out",
        action="append",
        default=[],
        metavar="CODE",
        help="A picture that keeps its old description, by its code, such as `pic-002`: its new "
        "one is dropped. Give it once for each.",
    )
    acting.person_decided(made)
    return made


@dataclass(frozen=True)
class Sorted:
    """The new descriptions that wait: those to take in, by their pictures' codes; the pictures the
    person turns down; and why each of the others may not be taken in."""

    going: Mapping[str, Mapping[str, object]]
    turned_down: Sequence[str]
    unfit: Mapping[str, str]


def run(args: argparse.Namespace, ctx: Context) -> None:
    with picture_acts.acting_on(ctx.root, str(args.report)) as acted:
        waiting = waiting_descriptions.read(acted.part)
        found = _sorted(acted, waiting, acted.named(args.left_out))
        if not waiting:
            ctx.say(f"No new description waits for `{acted.report}`; nothing changed.")
            return
        yes = {"by": ctx.who, "on": ctx.on.isoformat()}
        changed = {
            code: {
                **field_pictures.looked_at(acted.pictures[code], description),
                notes.SECOND_LOOK: yes,
            }
            for code, description in found.going.items()
        }
        if changed:
            note = acted.held.notes[acted.report].data
            acted.put(changed, note=report_pictures.with_second_looks(note, changed))
        waiting_descriptions.put(acted.files, acted.part, {})
        acting.act(
            ctx,
            acted.files,
            f"{_done(acted, found)}{acted.copied}",
            question=_question(acted, found),
            decided=args.person_decided,
        )


def _sorted(
    acted: Acted, waiting: Mapping[str, Mapping[str, object]], left_out: Sequence[str]
) -> Sorted:
    """What is to become of each description in `waiting`. Raises Refused for a picture to leave out
    for which none waits."""
    if none_waits := [code for code in left_out if code not in waiting]:
        raise Refused(f"no new description waits for {quoted(none_waits)}")
    picture_ids = {code: ids.picture_id(acted.report, code) for code in waiting}
    kept = kept_pictures.named(acted.files.root, acted.held, picture_ids.values())
    going: dict[str, Mapping[str, object]] = {}
    unfit: dict[str, str] = {}
    for code, picture_id in picture_ids.items():
        if code in left_out:
            continue
        if picture_id not in kept:
            unfit[code] = "the report's record holds no such picture"
        elif why := second_looks.why_not(acted.held, picture_id, kept[picture_id]):
            unfit[code] = why
        else:
            going[code] = waiting[code]
    return Sorted(going, left_out, unfit)


def _question(acted: Acted, found: Sorted) -> str:
    if not found.going:
        return (
            f"Drop every new description that waits for the pictures of `{acted.report}`?"
            f"{_staying(found)}"
        )
    return (
        f"Put the new description of {quoted(found.going)} in the old one's place, whole, in the "
        f"report `{acted.report}`, its record of pictures and its Markdown copy? The old words are "
        f"then gone, save where they were committed.{_staying(found)}"
    )


def _done(acted: Acted, found: Sorted) -> str:
    if not found.going:
        return f"Took in no new description of `{acted.report}`.{_staying(found)}"
    return (
        f"Put the new description of {quoted(found.going)} in the old one's place, in "
        f"`{acted.record.rel}` and the report beside it.{_staying(found)} A page of the pictures "
        f"built before shows them as they were: build it again."
    )


def _staying(found: Sorted) -> str:
    """Each picture that keeps its old description, after a space."""
    said = ""
    if found.turned_down:
        said += (
            f" The old one stays, and the new one is dropped, for {quoted(found.turned_down)}, "
            f"which you turn down."
        )
    if found.unfit:
        named = "; ".join(f"`{code}`, since {why}" for code, why in found.unfit.items())
        said += f" So it is where the new one may no longer be taken in: {named}."
    return said


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
