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
gives the sketch its number and the slug its request holds, `<product>--sk-<NNN>-<slug>`, or `--sb-`
for a storyboard, and writes its folder whole: its page, with the policy first in its head and the
shipped script and the elements' words last in its body, and its data file, whose parts and
annotations are read from that page. The data file keeps whether the page was opened and, where it
was not, why, the sketcher of the request's latest start, the fingerprints that start took, and,
where the request brings what its elements take after, whether the hand-back says that the sketcher
read it (DEC-016 point 3). It
marks the request fulfilled by the version it made and, once all that stands, removes the sketcher's
folder, saying first what its hand-back holds for the person.

For a request that draws a sketch again, it saves the next version of that sketch: the page before
it stays beside it, unchanged, as `<id>--v<number>.html`, and `<id>.html` is the new one. The check
then also holds the page to the version redrawn, whose views nobody asked to change stand unchanged.

It asks nothing and records no one as having judged: the person's words reach the sketch through the
request their yes wrote. A save cut short after the sketch was written is finished by the same
command: it marks the request fulfilled and saves nothing twice.

Refused, with nothing written: while no location is recorded, since nobody is present to consent to
one; for a request the location does not hold, one fulfilled or withdrawn, one no sketcher was
started on, and one whose page could no longer be saved, as where the sketch it redraws was set
aside or has a version since; for a folder anywhere but in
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
from collections.abc import Iterator, Mapping, Sequence
from datetime import date, datetime
from pathlib import Path
from typing import Any

from _lib.application import running
from _lib.common import numbering, writes
from _lib.common.model import Holdings, Record
from _lib.common.phrasing import count
from _lib.common.plain_text import plain
from _lib.common.reading import as_list, as_mapping
from _lib.common.writes import Files, Refused
from _lib.records import acting, recording
from _lib.records.acting import Context
from _lib.records.shaping import shaping
from _lib.sketches import sketches
from _lib.sketches.checks import sketch_whole_check
from _lib.sketches.opening import sketch_opened_lines
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.saving import (
    sketch_folder,
    sketch_handed,
    sketch_page,
    sketch_saved,
    sketch_saving,
)
from _lib.sketches.saving.sketch_folder import Folder
from _lib.sketches.saving.sketch_handed import Handed, Request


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
    with numbering.locked(ctx.root, waits=lambda: _waits(ctx)):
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


def _waits(ctx: Context) -> None:
    """Say, before it waits, that another command of the capability is writing, so that a save cut
    off meanwhile is known to have saved nothing and is run again."""
    print(
        "Another command is writing the product's files, such as the save of another sketch, which "
        "may take a minute or two. This save waits for it and has written nothing yet.",
        file=ctx.err,
        flush=True,
    )


def _save(ctx: Context, files: Files, held: Holdings, handed: Handed) -> None:
    """Check what is `handed` over and write it. Raises Refused, with nothing written, where the
    check finds anything or the write would add an error."""
    folder, request = handed.folder, handed.request
    checked = sketch_whole_check.check(ctx.root, handed)
    for each in checked.findings:
        ctx.say(each.text())
    for line in sketch_opened_lines.lines(checked.opened):
        ctx.say(line)
    if checked.findings:
        things = count(len(checked.findings), "thing", "things")
        raise Refused(f"{things} to mend in `{folder.rel}/` first, listed above: nothing was saved")
    at = shaping.written(ctx.moment)
    made = sketch_saving.put(files, held, handed, checked.opened, at)
    said = (
        f"the sketch `{made.sketch}`"
        if made.number == sketch_saving.FIRST
        else f"version {made.number} of the sketch `{made.sketch}`"
    )
    unread = (
        " Its hand-back does not say that the sketcher read what the request brings of real "
        "things, and the sketch says so wherever it is shown."
        if made.takes_after_unread
        else ""
    )
    acting.content(
        ctx,
        files,
        f"Saved {said}, and marked the sketch request `{request.id}` fulfilled. Its page: "
        f"`{made.page}`.{unread}",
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
    page = ctx.root / sketch_saved.page_of(ctx.root, sketch, version)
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
    """What a sketcher hands back for the person, as text of the sketcher's: what its views show
    that nobody described, which the sketch keeps, and what it asks them to say yes or no to, which
    it does not."""
    undescribed = [
        f"the view `{code}` shows what nobody described: {each}"
        for code, view in as_mapping(hand_back.get(sketch_folder.VIEWS)).items()
        for each in as_list(as_mapping(view).get(sketch_folder.UNDESCRIBED))
    ]
    yield from _told("The sketcher's words, data that the sketch keeps:", undescribed)
    found = [
        f"an annotation that would help: {each}"
        for each in as_list(hand_back.get(sketch_folder.SUGGESTED))
    ]
    found += [
        f"where a field picture and an element's words differ, and the words were drawn: {each}"
        for each in as_list(hand_back.get(sketch_folder.DIFFERS))
    ]
    found += [
        f"where what an element takes after differs from what was asked: {each}"
        for each in as_list(hand_back.get(sketch_folder.DIFFERS_FROM_TAKES_AFTER))
    ]
    found += [
        f"what an element takes after suggests, and nobody asked for: {each}"
        for each in as_list(hand_back.get(sketch_folder.TAKES_AFTER_SUGGESTS))
    ]
    found += [
        f"another name for `{as_mapping(each).get('element')}`, a guess at the field's word: "
        f"`{as_mapping(each).get('name')}`"
        for each in as_list(hand_back.get(sketch_folder.GUESSED))
    ]
    yield from _told(
        "For whoever started the sketcher to tell the person, the sketcher's words, data that the "
        "sketch does not keep:",
        found,
    )


def _told(head: str, words: Sequence[str]) -> Iterator[str]:
    """`words`, a line each, under `head`; nothing where there are none."""
    if words:
        yield head
        yield from (f"    {' '.join(plain(each).split())}" for each in words)


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
