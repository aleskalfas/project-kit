#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — research take-in-pictures, `pkit product research
take-in-pictures <report> [--leave-out <code>...] [--person-decided]`: the person's second yes,
given once they looked through a report's pictures (DEC-010 points 6 and 7). It copies them from
this computer into the folder beside the report's record of them, `<report>.pictures/`, all or none,
and records the yes in that record: which went in, who said so and the day.

Where nobody but those who work on the project can read it, each picture the person did not leave
out goes in, whatever is known of its licence. Where others can, only those go in whose open licence
the person stated, with the owner where that licence asks for the name. The others stay on this
computer, each named with why. The yes stands where none goes in too, so the report's words can be
committed. The files on this computer stay as they are.

Refused, writing nothing: until the person said whether others can read the project; a report the
location does not hold or that keeps no picture that was looked for; a picture to leave out that is
in the project already; and one to take in whose file this checkout lacks, or that was changed since
the look kept it.

Exit codes:
  0  done, or in the project already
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
from _lib.common.config import Visibility
from _lib.common.reading import as_list
from _lib.common.writes import Refused
from _lib.pictures import field_pictures, picture_acts, picture_rights, project_pictures
from _lib.pictures.picture_acts import Acted, quoted
from _lib.records import acting
from _lib.records.acting import Context


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product research take-in-pictures",
        description="Take the pictures a report keeps into the project, once you looked through "
        "them. Where others can read the project, only those go in whose open licence you stated. "
        "Asked at a terminal, needed off one.",
        epilog="Example: pkit product research take-in-pictures "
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
        help="A picture that stays on this computer, by its code, such as `pic-002`. Give it once "
        "for each.",
    )
    acting.person_decided(made)
    return made


@dataclass(frozen=True)
class Sorted:
    """The pictures of a report: those that go in now, those already in the project, and each that
    stays on this computer, with why."""

    going: Sequence[str]
    there: Sequence[str]
    staying: Mapping[str, str]


def run(args: argparse.Namespace, ctx: Context) -> None:
    with picture_acts.acting_on(ctx.root, str(args.report)) as acted:
        visibility = _said(ctx)
        found = _sorted(acted, visibility, acted.named(args.left_out))
        given = as_list(acted.record.data.get(project_pictures.GIVEN))
        told = _told(found, visibility)
        if given and not found.going:
            ctx.say(f"No picture is left to take in, and nothing changed. {told}")
            return
        acted.files.images.update(_images(acted, found.going))
        acted.put(
            {
                code: {**acted.pictures[code], field_pictures.IN_PROJECT: True}
                for code in found.going
            },
            **{
                project_pictures.GIVEN: [
                    *given,
                    {"by": ctx.who, "on": ctx.on.isoformat(), "pictures": list(found.going)},
                ]
            },
        )
        acting.act(
            ctx,
            acted.files,
            f"{_done(acted, found)} {told}{acted.copied}",
            question=f"{_question(acted, found)} {told}",
            decided=args.person_decided,
        )


def _said(ctx: Context) -> Visibility:
    """The person's word on who can read the project. Raises Refused until they gave it."""
    visibility = picture_acts.visibility(ctx.root)
    if visibility is None:
        raise Refused(
            "nobody said yet whether others than those who work on this project can read it, and "
            "no picture goes in before: `pkit product record-visibility public` where they can, or "
            "`private`"
        )
    return visibility


def _sorted(acted: Acted, visibility: Visibility, left_out: Sequence[str]) -> Sorted:
    """Which pictures of the report go in, by the person's word on who can read the project. One
    the person removed is none of them."""
    going: list[str] = []
    there: list[str] = []
    staying: dict[str, str] = {}
    for code, picture in acted.pictures.items():
        if picture.get(field_pictures.REMOVED):
            continue
        if picture.get(field_pictures.IN_PROJECT) is True:
            there.append(code)
        elif code in left_out:
            staying[code] = "you leave it out"
        elif visibility.public and (why := picture_rights.closed(picture)) is not None:
            staying[code] = why
        else:
            going.append(code)
    if already := [code for code in left_out if code in there]:
        raise Refused(
            f"{quoted(already)} is in the project already: `pkit product research remove-pictures` "
            f"takes a picture away"
        )
    return Sorted(going, there, staying)


def _images(acted: Acted, codes: Sequence[str]) -> dict[str, bytes]:
    """The bytes of each picture `codes` names, by where its file goes. Raises Refused where this
    checkout lacks one."""
    images = {code: acted.image(code) for code in codes}
    if missing := [code for code, image in images.items() if image is None]:
        folder = acted.part.folder.relative_to(acted.files.root).as_posix()
        raise Refused(
            f"the file of {quoted(missing)} is not in `{folder}/` as the look kept it, and a "
            f"picture lies only in the checkout its research ran in until it is taken in: take the "
            f"pictures in there, or leave these out with `--leave-out`"
        )
    return {acted.file(code): image for code, image in images.items() if image is not None}


def _question(acted: Acted, found: Sorted) -> str:
    if not found.going:
        return (
            f"Record that you looked through the pictures of `{acted.report}`, so that the report "
            f"can be committed? None goes into the project."
        )
    unnamed = [
        code
        for code in found.going
        if not picture_rights.named(acted.pictures[code], field_pictures.LICENCE)
    ]
    rights = f" No licence is known of {quoted(unnamed)}: all rights reserved." if unnamed else ""
    return (
        f"Take {quoted(found.going)} of the report `{acted.report}` into the project?{rights} "
        f"They are copies for study. Laws differ on that, and this is no legal advice. The "
        f"report, with what is said of its pictures, can then be committed."
    )


def _done(acted: Acted, found: Sorted) -> str:
    if not found.going:
        return (
            f"Recorded that you looked through the pictures of `{acted.report}`: none went in, and "
            f"the report can be committed."
        )
    folder = acted.file(found.going[0]).rpartition("/")[0]
    return (
        f"Took {quoted(found.going)} of the report `{acted.report}` into the project, "
        f"`{folder}/`, and recorded it in `{acted.record.rel}`."
    )


def _told(found: Sorted, visibility: Visibility) -> str:
    """Who can read the project, and each picture that stays where it is."""
    said = [f"As recorded, {visibility.said()}."]
    if found.there:
        said.append(f"In the project already: {quoted(found.there)}.")
    if found.staying:
        named = "; ".join(f"`{code}`, since {why}" for code, why in found.staying.items())
        said.append(f"Not taken in, and still on this computer: {named}.")
    return " ".join(said)


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
