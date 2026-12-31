#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — sketch check, `pkit product sketch check <request> --from
<folder>`: hold the page a sketcher drew to its request (DEC-007 point 8; DEC-008 point 8), and list
everything wrong with it, each with the part it concerns and, where a size breaks a limit, the size
and the limit. It reads the page's text, then puts the page together as the save would write it and
opens it in a browser the person already has, one that works here, and says which, or why none does
(DEC-009). The folder is the sketcher's own, in `.agent-workspace/product-development/sketches/`,
and holds `page.html` and `hand-back.yaml`. The command writes pictures of the page's states and its
new views into `pictures/` there, in place of those of an earlier run, and nothing else there.
Refused for a folder anywhere else or with no page, and for a request the location does not hold,
one no longer open, one no sketcher was started on, and one whose page could no longer be saved.

Exit codes:
  0  nothing found
  1  something found, or refused, with nothing checked
  2  usage
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Iterator
from datetime import date
from pathlib import Path

from _lib.application import running
from _lib.application.status import record_lines
from _lib.common.phrasing import count
from _lib.common.writes import Refused
from _lib.records import acting
from _lib.records.acting import Context
from _lib.sketches.checks import sketch_whole_check
from _lib.sketches.opening import sketch_opened_lines, sketch_pictures
from _lib.sketches.opening.sketch_opening import Opened
from _lib.sketches.saving import sketch_folder, sketch_handed


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product sketch check",
        description="Check the page a sketcher drew against its request, from its text and in a "
        "browser you already have, where one works here, and list everything wrong with it. "
        f"Writes pictures of the page into `{sketch_pictures.FOLDER}/` of the folder, and nothing "
        "else there. Exits 0 with nothing found, and 1 with something found, or refused.",
        epilog="Example: pkit product sketch check bike-repair--rq-001-booking-screen --from "
        f"{sketch_folder.WORKSPACE}/booking-screen",
    )
    made.add_argument(
        "id", help="The id of the request it was drawn for, such as `bike-repair--rq-001-booking`."
    )
    made.add_argument(
        "--from",
        dest="source",
        required=True,
        metavar="FOLDER",
        help=f"The sketcher's folder, in {sketch_folder.WORKSPACE}/, with its page, "
        f"`{sketch_folder.PAGE}`, and its hand-back document, `{sketch_folder.HAND_BACK}`.",
    )
    return made


def run(args: argparse.Namespace, ctx: Context) -> int:
    seen = record_lines.seen(ctx.root)
    if seen is None:
        raise Refused("the location holds no sketch request")
    request = sketch_handed.request(seen.held, str(args.id))
    handed = sketch_handed.read(ctx.root, seen.held, request, Path(args.source))
    folder = handed.folder
    sketch_pictures.place(ctx.root / folder.rel)  # Refused before the page is opened, not after.
    checked = sketch_whole_check.check(ctx.root, handed)
    wrong = checked.findings
    for each in wrong:
        ctx.say(each.text())
    things = count(len(wrong), "thing", "things")
    ctx.say(
        f"{things} to mend in `{folder.rel}/` before it could be saved for `{request.id}`."
        if wrong
        else f"Nothing wrong was found in `{folder.page_rel}`, held to `{request.id}`."
    )
    # Once the findings are said, so that no failure to write a picture hides them.
    sketch_pictures.write(ctx.root / folder.rel, checked.opened.pictures)
    for line in sketch_opened_lines.lines(checked.opened):
        ctx.say(line)
    for line in _of_the_pictures(checked.opened, f"{folder.rel}/{sketch_pictures.FOLDER}"):
        ctx.say(line)
    return acting.REFUSED if wrong else acting.DONE


def _of_the_pictures(opened: Opened, pictures: str) -> Iterator[str]:
    """What to say of the pictures written into `pictures`."""
    if opened.pictures:
        many = count(len(opened.pictures), "picture", "pictures")
        yield f"{many} to look at, each state, and each new view beside those it followed:"
        yield from (f"    `{pictures}/{each.name}`: {each.of}" for each in opened.pictures)
    if opened.could_not_be_pictured:
        codes = ", ".join(f"`{each}`" for each in opened.could_not_be_pictured)
        yield (
            f"Not pictured beside a view that followed it, since it is not kept and the page does "
            f"not hold it, nor the version it redraws, if any: {codes}."
        )


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
