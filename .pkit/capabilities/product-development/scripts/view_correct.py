#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — view correct, `pkit product view correct <id> [--shows <words>]
[--name <name>] [--person-decided]`: correct a kept view's words for what it shows, its short name,
or both, on the person's word (DEC-008 point 3). A new short name renames its two files, whose
numbers and letter still say which view they are. Its file keeps what stood before, who and the
moment. Its drawing stays as it is, and nothing needs a look. Refused for a short name of another
form, no words, and where neither differs. The person's word: asked at a terminal, needed off
one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common import ids
from _lib.common.writes import Refused
from _lib.records import acting, recording
from _lib.records.acting import Context
from _lib.records.shaping.shaping_writes import quoted
from _lib.sketches.kept_views import view_writes
from _lib.sketches.kept_views.kept_views import View
from _lib.sketches.saving import sketch_folder


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product view correct",
        description="Correct what a kept view is said to show, or the short name of its files. Its "
        "drawing stays as it is. The person's word: asked at a terminal, needed off one.",
        epilog="Example: pkit product view correct "
        "bike-repair--el-004-repair-van--vw-001-a-by-day --name at-dusk --shows 'From the side, at "
        "dusk'",
    )
    made.add_argument(
        "id", help="The view's id, such as `bike-repair--el-004-repair-van--vw-001-a-by-day`."
    )
    made.add_argument("--shows", metavar="WORDS", help="What it shows, replacing its words whole.")
    made.add_argument(
        "--name", help="A short name for its files, lower-case words joined by single hyphens."
    )
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    if args.shows is None and args.name is None:
        raise Refused("nothing to correct: give `--shows`, `--name` or both")
    with recording.acting_on(ctx.root, args.id, ids.VIEW_NAMESPACE) as acted:
        view = View.of(acted.record)
        view_id, data = view_writes.corrected(ctx, view, args.shows, args.name)
        rel = view_writes.moved(acted.files, view, view_id, data)
        acting.act(
            ctx,
            acted.files,
            f"Corrected the view `{acted.id}`, now `{view_id}`: `{rel}`.",
            question=f"Correct the view `{acted.id}`, {quoted(view.shows)}, to `{view_id}`, "
            f"{quoted(data[sketch_folder.SHOWS])}?",
            decided=args.person_decided,
        )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
