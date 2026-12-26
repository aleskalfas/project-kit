#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — sketch add, `pkit product sketch add <request> --from <folder>`:
save the page a sketcher drew for a request as a sketch of its product, all or none (DEC-007 points
6 and 8). It holds the capability's lock from its check to its last write. It runs the check that
`sketch check` runs, of the page's text and of the open page, and refuses on anything found. Then it
gives the sketch its number and the slug its request holds, `<product>--sk-<NNN>-<slug>`, or
`--sb-` for a storyboard, and writes its folder whole: its page, with the policy first in its head
and the shipped script and the elements' words last in its body, and its data file, whose parts and
annotations are read from that page. The data file keeps whether the page was opened and, where it
was not, why, the sketcher of the request's latest start, and the fingerprints that start took. It
marks the request fulfilled by the version it made and, once all that stands, removes the sketcher's
folder, saying first what its hand-back holds for the person.

It asks nothing and records no one as having judged: the person's words reach the sketch through
the request their yes wrote. A save cut short after the sketch was written is finished by the same
command: it marks the request fulfilled and saves nothing twice.

Refused, with nothing written: while no location is recorded, since nobody is present to consent to
one; for a request the location does not hold, one fulfilled or withdrawn, one no sketcher was
started on, and one whose page could no longer be saved; for a folder anywhere but in
`.agent-workspace/product-development/sketches/`, one reached through a link, and one with no page;
and on anything the check finds, which it lists.

Exit codes:
  0  saved
  1  refused: nothing was written
  2  usage
"""

from __future__ import annotations

import argparse
import shutil
import sys
from collections.abc import Iterator, Mapping
from datetime import date, datetime
from pathlib import Path
from typing import Any

from _lib import (
    acting,
    layout,
    numbering,
    record_lines,
    recording,
    shaping,
    sketch_folder,
    sketch_handed,
    sketch_opened_lines,
    sketch_page,
    sketch_saving,
    sketch_whole_check,
    sketches,
    writes,
)
from _lib import sketch_requests as requests
from _lib.acting import Context
from _lib.model import Holdings, Record
from _lib.plain_text import plain
from _lib.reading import as_list, as_mapping
from _lib.sketch_folder import Folder
from _lib.sketch_handed import Handed, Request
from _lib.writes import Files, Refused


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product sketch add",
        description="Save the page a sketcher drew for a request as a sketch of its product, all "
        "or none, once the check finds nothing wrong with it. Removes the sketcher's folder. Asks "
        "nothing, and records no one as having judged.",
        epilog="Example: pkit product sketch add bike-repair--rq-001-booking-screen --from "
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
        f"`{sketch_folder.PAGE}`, and its hand-back document, `{sketch_folder.HAND_BACK}`. It is "
        "removed once the save is done, and left after a refusal.",
    )
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    source = Path(args.source)
    target = writes.recorded_alone(ctx.root, "a sketcher's save")
    with numbering.locked(ctx.root):
        files = Files(ctx.root, target)
        held = recording.held(files)
        request = sketch_handed.request(held, str(args.id))
        cut_short = sketches.made_from(held, request.product, request.id)
        if cut_short is not None:
            _finish(ctx, files, request, *cut_short, source)
            return
        handed = sketch_handed.read(ctx.root, held, request, source)
        _save(ctx, files, held, handed)
        _remove(ctx, handed.folder)


def _save(ctx: Context, files: Files, held: Holdings, handed: Handed) -> None:
    """Check what is `handed` over and write it. Raises Refused, with nothing written, where the
    check finds anything or the write would add an error."""
    folder, request = handed.folder, handed.request
    checked = sketch_whole_check.check(ctx.root, folder, request.id, handed.asked, handed.start)
    for each in checked.findings:
        ctx.say(each.text())
    for line in sketch_opened_lines.lines(checked.opened):
        ctx.say(line)
    if checked.findings:
        count = record_lines.count(len(checked.findings), "thing", "things")
        raise Refused(f"{count} to mend in `{folder.rel}/` first, listed above: nothing was saved")
    at = shaping.written(ctx.moment)
    new = sketch_saving.put_new(files, held, handed, checked.opened, at)
    acting.content(
        ctx,
        files,
        f"Saved the sketch `{new.id}`, and marked the sketch request `{request.id}` fulfilled. "
        f"Its page: `{new.page}`.",
    )


def _finish(
    ctx: Context,
    files: Files,
    request: Request,
    sketch: Record,
    version: Mapping[str, Any],
    source: Path,
) -> None:
    """Finish a save that was cut short once `sketch` stood: mark `request` fulfilled by `version`,
    then remove the sketcher's folder `source` where it is still there and holds the page that was
    saved."""
    number, at = int(version[requests.NUMBER]), str(version[shaping.AT])
    sketch_id = str(sketch.data["id"])
    sketch_saving.fulfil(files, request, sketch_id, number, at)
    acting.content(
        ctx,
        files,
        f"The sketch `{sketch_id}` was saved already for the sketch request `{request.id}`, by a "
        f"save cut short: marked the request fulfilled, and saved nothing twice.",
    )
    if not source.exists():
        return
    try:
        folder = sketch_folder.read(ctx.root, source)
    except Refused as exc:
        ctx.say(f"Left `{source}` as it is: {exc}")
        return
    page = ctx.root / layout.sketch_page_path(sketch.rel)
    if page.is_file() and sketch_page.drawn_alike(folder.page, page.read_text(encoding="utf-8")):
        _remove(ctx, folder)
    else:
        ctx.say(f"Left `{folder.rel}/`, which holds another page than the one saved.")


def _remove(ctx: Context, folder: Folder) -> None:
    """Say what the hand-back of `folder` holds for the person, which goes with it, then remove
    it."""
    for line in _for_the_person(folder.hand_back or {}):
        ctx.say(line)
    try:
        # Looked at again: the check may have taken a minute, and all that lies there is removed.
        shutil.rmtree(sketch_folder.place(ctx.root, ctx.root / folder.rel))
    except (OSError, Refused) as exc:
        ctx.say(f"The sketch is saved, and `{folder.rel}/` could not be removed: {exc}")
        return
    ctx.say(f"Removed `{folder.rel}/`, the folder it was saved from.")


def _for_the_person(hand_back: Mapping[str, Any]) -> Iterator[str]:
    """What a sketcher hands back for the person to say yes or no to, which the sketch does not
    keep, as text of the sketcher's."""
    found = [
        f"the view `{code}` shows what nobody described: {each}"
        for code, view in as_mapping(hand_back.get(sketch_folder.VIEWS)).items()
        for each in as_list(as_mapping(view).get(sketch_folder.UNDESCRIBED))
    ]
    found += [
        f"an annotation that would help: {each}"
        for each in as_list(hand_back.get(sketch_folder.SUGGESTED))
    ]
    found += [
        f"another name for `{as_mapping(each).get('element')}`, a guess at the field's word: "
        f"`{as_mapping(each).get('name')}`"
        for each in as_list(hand_back.get(sketch_folder.GUESSED))
    ]
    if found:
        yield "The sketcher's words for the person, data that the sketch does not keep:"
        yield from (f"    {' '.join(plain(each).split())}" for each in found)


def main() -> int:
    return acting.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
