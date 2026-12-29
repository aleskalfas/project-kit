#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — view keep, `pkit product view keep <sketch> --view <code> <name>
[<words>]... [--person-decided]`: keep views of a sketch's latest version, on the person's yes, all
or none (DEC-008 point 3). Each is a drawing of one element, which a later sketch may place again or
follow. It is copied from the saved page exactly as it stands there into a page of its own, the
policy first in its head and nothing else on it, with a data file beside it: its words, those given
or else the sketcher's, what of it nobody described, the sketch it came from, the views it was drawn
from and those behind them, and the fingerprints the sketch keeps of what it shows. So one whose
element changed since needs a look as soon as it is kept, which the question says first. Its id is
its element's, its request's number and letter and the short name, `<element>--vw-<NNN>-<letter>-
<name>`. A view that holds another not yet kept is kept only with that one. The sketch stays as it
is. Refused for a view the latest version does not place, one kept already, retired or not, and a
short name of another form. The person's word: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from datetime import date, datetime

from _lib.application import running
from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.reading import as_list
from _lib.common.writes import Refused
from _lib.records import acting, recording
from _lib.records.acting import Context
from _lib.records.recording import Acted
from _lib.records.shaping.shaping_writes import quoted
from _lib.sketches import sketch_looks
from _lib.sketches.kept_views import kept_views, view_writes
from _lib.sketches.kept_views.kept_views import View
from _lib.sketches.kept_views.view_writes import Asked, Made
from _lib.sketches.saving import sketch_folder


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product view keep",
        description="Keep views of a sketch, each a drawing of one element, so that later sketches "
        "place them again or follow them. The person's word: asked at a terminal, needed off one.",
        epilog="Example: pkit product view keep bike-repair--sk-001-booking-screen --view "
        "vw-001-el-004-a by-day 'From the side, by day'",
    )
    made.add_argument("id", help="The sketch's id, such as `bike-repair--sk-001-booking-screen`.")
    made.add_argument(
        "--view",
        action="append",
        nargs="+",
        required=True,
        metavar=("CODE", "NAME"),
        help="A view of its latest version to keep, by its code, such as `vw-001-el-004-a`, then a "
        "short name for its file, lower-case words joined by single hyphens, such as `by-day`, "
        "then, where the sketcher's words for what it shows are not yours, your own; give it once "
        "for each view.",
    )
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    given = [_asked(each) for each in args.view]
    with recording.acting_on(ctx.root, args.id, ids.SKETCH_NAMESPACE) as acted:
        found = view_writes.kept(ctx, acted.files, acted.held, acted.record, given)
        for each in found:
            view_writes.put(acted.files, each)
        listed = "; ".join(f"`{each.record.data['id']}`: `{each.record.rel}`" for each in found)
        acting.act(
            ctx,
            acted.files,
            f"Kept {listed}.",
            question=_question(acted, found),
            decided=args.person_decided,
        )


def _asked(given: Sequence[str]) -> Asked:
    if len(given) not in (2, 3):
        raise Refused(
            f"`--view {' '.join(given)}` takes a view's code, a short name and, where you give "
            f"them, words for what it shows, in quotes"
        )
    return Asked(*given)


def _question(acted: Acted, found: Sequence[Made]) -> str:
    """The question that takes the person's yes to each view, with what they should know first."""
    held = acted.held
    for each in found:
        held = held.with_record(ids.VIEW_NAMESPACE, each.record)
    listed = "; ".join(_described(held, each) for each in found)
    noun = "view" if len(found) == 1 else "views"
    return f"Keep from `{acted.id}` the {noun} {listed}?"


def _described(held: Holdings, made: Made) -> str:
    data = made.record.data
    parts = [f"`{data['id']}`, {quoted(data[sketch_folder.SHOWS])}"]
    undescribed = as_list(data.get(sketch_folder.UNDESCRIBED))
    if undescribed:
        named = ", ".join(quoted(each) for each in undescribed)
        parts.append(f"which shows, too, what nobody described: {named}")
    if made.unopened:
        parts.append("which no browser opened to check it")
    looks = sketch_looks.reasons(held, data)
    if looks:
        said = "; ".join(each.look.said() for each in looks)
        parts.append(f"which needs a look as soon as it is kept, since {said}")
    view = View.of(made.record)
    beside = [
        f"`{each.code}`, {quoted(each.shows)}"
        for each in kept_views.collection(held, view.id.product, view.id.code.element)
        if each.code != view.code
    ]
    if beside:
        parts.append(f"beside the views kept of its element, {', '.join(beside)}")
    return ", ".join(parts)


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
