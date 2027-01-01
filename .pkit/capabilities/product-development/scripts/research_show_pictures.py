#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — research show-pictures: a page of field pictures, which the
person looks through with the guide.

`pkit product research show-pictures <report>` builds that of a report (DEC-010 points 6 and 8):
each picture the report keeps, those that show what was looked for first, with what
an agent saw in it, what a thing in it was for where a field place of the product says so (DEC-012
point 6), its page, its owner and its licence, each after whose word it is; and what was looked for
and not found. A picture whose new description waits for the person's yes is told by that one,
marked so (DEC-013 point 3).

With `--product <product>` in place of a report, it builds that of every picture the product's
reports keep, and with `--exploration <id>` of those of one exploration (DEC-010 point 10): smaller
copies, which the imaging library makes, so that the page can be sent, searched by a script of the
capability's own. It says how large that page is, and past a limit names a page for each
exploration.

It writes the page into the agent workspace, a report's beside its pictures and every other in a
folder of their own (`all_pictures.WORKSPACE`), and nothing into the product's folder, and opens it
in the browser the person uses for pages, or says where it lies.

It refuses while version control does not leave that folder out, since the page holds the pictures.

Exit codes:
  0  built, a picture removed, or whose file is not in this checkout, named in it as such
  1  refused, nothing written
  2  usage error"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from datetime import date

from _lib.application import all_pictures, page_copies, pictured_things, running
from _lib.application.all_pictures import AllPictures
from _lib.application.second_look import picture_unnumbered, waiting_descriptions
from _lib.application.status import record_lines
from _lib.common import ids, model
from _lib.common.phrasing import count
from _lib.common.reading import as_list
from _lib.common.writes import Refused
from _lib.pages import person_page
from _lib.pages.all_pictures import all_pictures_page
from _lib.pages.pictures import pictures_page
from _lib.pictures import part_pictures, picture_limits
from _lib.real_use import kept_pictures
from _lib.real_use.kept_pictures import Kept
from _lib.real_use.places import field_place_sureness, field_places, things_at_places
from _lib.records.acting import Context
from _lib.research import notes


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product research show-pictures",
        description="Build a page of field pictures and open it in your browser: those a report "
        "keeps, or every one of a product or of one exploration. Each stands with what an agent "
        "saw in it, its page, its owner and its licence. The page loads nothing, and nothing of "
        "the product is changed.",
        epilog="Examples: pkit product research show-pictures "
        "cafe--ex-001-espresso-machines--01-lever-machines; "
        "pkit product research show-pictures --product cafe",
    )
    which = made.add_mutually_exclusive_group(required=True)
    which.add_argument(
        "report",
        nargs="?",
        help="A report's id, such as `cafe--ex-001-espresso-machines--01-lever-machines`: the page "
        "of its pictures, whole, and of what it looked for and did not find.",
    )
    which.add_argument(
        "--product",
        metavar="PRODUCT",
        help="A product's id, such as `cafe`: one page of all the pictures its reports keep, in "
        "smaller copies, with a search over all of them.",
    )
    which.add_argument(
        "--exploration",
        metavar="ID",
        help="An exploration's id, such as `cafe--ex-001-espresso-machines`: the same page of its "
        "own pictures alone.",
    )
    made.add_argument(
        "--no-open", action="store_true", help="Build the page and say where it lies, no more."
    )
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    if args.report is None:
        rel = _of_all(ctx, args.product, args.exploration)
    else:
        rel = _of_a_report(ctx, str(args.report))
    person_page.hand_over(ctx, rel, opens=not args.no_open)


def _of_a_report(ctx: Context, report_id: str) -> str:
    """Build the page of the pictures of the report `report_id`, and give its path."""
    found = record_lines.seen(ctx.root)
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
    sureness = field_place_sureness.of_product(ctx.root, found.held, product)
    at_places = things_at_places.by_picture(places, sureness)
    unnumbered = picture_unnumbered.why(
        found.held, {ids.picture_id(report_id, each.code): each for each in kept}
    )
    addresses = kept_pictures.page_addresses(ctx.root, note)
    page = pictures_page.of(note.data, kept, addresses, at_places, unnumbered, folder)
    rel = person_page.write(ctx.root, folder, report_id, page)
    _say(ctx, report_id, rel, kept)
    return rel


def _of_all(ctx: Context, product: str | None, exploration: str | None) -> str:
    """Build the page of all the pictures of `product`, or of `exploration` where that is asked
    for, and give its path."""
    found = _asked(ctx, product, exploration)
    folder = all_pictures.WORKSPACE
    part_pictures.refuse_unless_left_out(ctx.root, folder)
    copies = page_copies.of(found.pictures)
    title = found.product if exploration is None else found.explorations[0].short_name
    things = pictured_things.of(found)
    page = all_pictures_page.of(title, found, things, copies.by_label, folder)
    of = exploration or found.product
    rel = person_page.write(ctx.root, folder, of, page)
    ctx.say(f"Built the page of all the pictures of `{of}`, as they now stand: `{rel}`.")
    _say_size(ctx, found, len(page.encode("utf-8")))
    for label, why in copies.whole.items():
        ctx.say(f"{label} stands on the page whole, since no smaller copy could be made: {why}.")
    for each in found.pictures:
        if each.kept.missing:
            ctx.say(f"{each.label} is not shown: {each.kept.missing}.")
    return rel


def _asked(ctx: Context, product: str | None, exploration: str | None) -> AllPictures:
    """The pictures asked for. Raises Refused where the location holds no such product or
    exploration, or its reports keep no picture."""
    seen = record_lines.seen(ctx.root)
    if seen is None:
        raise Refused("the location holds no product: `pkit product new-product <id>` starts one")
    held = seen.held
    if exploration is not None:
        named = ids.named(exploration)
        product = named.product if named is not None else None
        if exploration not in held.of_product(product or "", ids.EXPLORATION_NAMESPACE):
            raise Refused(f"`{held.location}/` holds no exploration `{exploration}`")
    found = all_pictures.of_product(ctx.root, held, record_lines.product_asked(held, product))
    if exploration is not None:
        found = found.of_exploration(exploration)
    if not found.explorations:
        raise Refused(f"no report on `{exploration or product}` keeps a picture")
    return found


def _say_size(ctx: Context, found: AllPictures, size: int) -> None:
    """How large the page is and, where that is much to send, the smaller pages there are."""
    many = count(sum(1 for _ in found.pictures), "picture", "pictures")
    ctx.say(f"It holds {many} in smaller copies, and has {size / 1_000_000:.2f} MB.")
    most = picture_limits.read_page()
    if size <= most:
        return
    much = f"That is much to send: over {most / 1_000_000:g} MB."
    if len(found.explorations) == 1:
        ctx.say(f"{much} It holds one exploration's pictures, so no page of them all is smaller.")
        return
    ctx.say(f"{much} Each exploration has a page of its own:")
    for each in found.explorations:
        ctx.say(f"  pkit product research show-pictures --exploration {each.id}")


def _with_pictures(note: model.Record, kept: Sequence[Kept]) -> None:
    """Refuse where the report has nothing to look through, or its record does not hold each
    picture it names."""
    kept_pictures.refuse_without_a_record(note, kept)
    if not (kept or kept_pictures.linked(note.data) or as_list(note.data.get(notes.NOT_FOUND))):
        raise Refused("the report names no picture, and nothing it looked for and did not find")


def _say(ctx: Context, report_id: str, rel: str, kept: Sequence[Kept]) -> None:
    ctx.say(f"Built the page of the pictures of `{report_id}`, as they now stand: `{rel}`.")
    for each in kept:
        if each.missing:
            ctx.say(f"{each.code} is not shown: {each.missing}.")


def main() -> int:
    return running.main(parser(), run, date.today())


if __name__ == "__main__":
    sys.exit(main())
