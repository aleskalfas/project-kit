#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — research show-pictures, `pkit product research show-pictures
<report>`: the page of a report's pictures, which the person looks through with the guide (DEC-010
points 6 and 8): each picture the report keeps, those that show what was looked for first, with what
an agent saw in it, what a thing in it was for where a field place of the product says so (DEC-012
point 6), its page, its owner and its licence, each after whose word it is; and what was looked for
and not found. A picture whose new description waits for the person's yes is told by that one,
marked so (DEC-013 point 3). It writes the page beside the pictures, in the agent workspace, and
nothing into the product's folder, and opens it in the browser the person uses for pages, or says
where it lies.

It refuses while version control does not leave that folder out, since the page holds the pictures.

Exit codes:
  0  built, a picture removed, or whose file is not in this checkout, named in it as such
  1  refused, nothing written
  2  usage error"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Mapping, Sequence
from datetime import date
from pathlib import Path
from typing import Any

from _lib.application import running
from _lib.application.second_look import picture_unnumbered, waiting_descriptions
from _lib.application.status import record_lines
from _lib.common import ids, layout, model
from _lib.common.reading import as_list
from _lib.common.writes import Refused
from _lib.pages import person_page
from _lib.pages.pictures import pictures_page
from _lib.pictures import part_pictures
from _lib.real_use import kept_pictures
from _lib.real_use.kept_pictures import Kept
from _lib.real_use.places import field_places, things_at_places
from _lib.records.acting import Context
from _lib.research import notes


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product research show-pictures",
        description="Build the page of the pictures a report keeps, each with what an agent saw in "
        "it, its page, its owner and its licence, and what was looked for and not found, and open "
        "it in your browser. The page loads nothing and runs no script, and nothing of the product "
        "is changed.",
        epilog="Example: pkit product research show-pictures "
        "cafe--ex-001-espresso-machines--01-lever-machines",
    )
    made.add_argument(
        "report",
        help="The report's id, such as `cafe--ex-001-espresso-machines--01-lever-machines`.",
    )
    made.add_argument(
        "--no-open", action="store_true", help="Build the page and say where it lies, no more."
    )
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    found = record_lines.seen(ctx.root)
    report_id = str(args.report)
    report = ids.read_report(report_id)
    note = found.held.notes.get(report_id) if found is not None else None
    if found is None or report is None or note is None:
        where = f"`{found.where.path}/`" if found is not None else "the location"
        raise Refused(f"{where} holds no report `{report_id}`")
    kept = waiting_descriptions.shown(ctx.root, found.held, report_id)
    _with_pictures(note, kept)
    part_pictures.refuse_unless_left_out(ctx.root)
    folder = part_pictures.PartPictures(ctx.root, report.exploration, report.slug).rel
    named = ids.named(report.exploration)
    product = named.product if named is not None and named.product else ""
    places = field_places.of_product(ctx.root, found.held, product)
    at_places = things_at_places.by_picture(places)
    unnumbered = picture_unnumbered.why(
        found.held, {ids.picture_id(report_id, each.code): each for each in kept}
    )
    page = pictures_page.of(note.data, kept, _pages(ctx.root, note), at_places, unnumbered, folder)
    rel = person_page.write(ctx.root, folder, report_id, page)
    _say(ctx, report_id, rel, kept)
    person_page.hand_over(ctx, rel, opens=not args.no_open)


def _with_pictures(note: model.Record, kept: Sequence[Kept]) -> None:
    """Refuse where the report has nothing to look through, or its record does not hold each
    picture it names."""
    if without := kept_pictures.without_a_record(note.data, kept):
        codes = ", ".join(str(each["code"]) for each in without)
        raise Refused(
            f"the report keeps {codes}, which its record of them, "
            f"`{layout.pictures_path(note.rel)}`, does not hold"
        )
    if not (kept or kept_pictures.linked(note.data) or as_list(note.data.get(notes.NOT_FOUND))):
        raise Refused("the report names no picture, and nothing it looked for and did not find")


def _pages(root: Path, note: model.Record) -> Mapping[str, str]:
    """The address of each page the product's evidence file holds, by its slug: the file lies in the
    folder that holds the report's folder of notes."""
    folder = Path(note.rel).parent.as_posix()
    records: Mapping[str, Mapping[str, Any]] = (
        model.evidence_records(root, layout.evidence_beside(folder)) or {}
    )
    return {slug: str(record.get("source_url", "")) for slug, record in records.items()}


def _say(ctx: Context, report_id: str, rel: str, kept: Sequence[Kept]) -> None:
    ctx.say(f"Built the page of the pictures of `{report_id}`, as they now stand: `{rel}`.")
    for each in kept:
        if each.missing:
            ctx.say(f"{each.code} is not shown: {each.missing}.")


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
