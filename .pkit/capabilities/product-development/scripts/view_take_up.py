#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — view take-up, `pkit product view take-up <id> --why
[--person-decided]`: take a retired view up again, on the person's word, with why (DEC-008 point 7).
It is in its element's collection again. That asks for nothing by itself, and ends what its
retirement asked for; what changed meanwhile in what it rests on asks for a look at it. Refused for
one that is not retired. The person's word: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common import ids
from _lib.records import acting, kinds, recording
from _lib.records.acting import Context
from _lib.records.shaping.shaping_writes import quoted
from _lib.sketches.kept_views import view_writes
from _lib.sketches.kept_views.kept_views import View


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product view take-up",
        description="Take a retired view up again, with why, so that later sketches may place it. "
        "The person's word: asked at a terminal, needed off one.",
        epilog="Example: pkit product view take-up "
        "bike-repair--el-004-repair-van--vw-001-a-by-day --why 'The counter is at the side again'",
    )
    made.add_argument(
        "id", help="The view's id, such as `bike-repair--el-004-repair-van--vw-001-a-by-day`."
    )
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    with recording.acting_on(ctx.root, args.id, ids.VIEW_NAMESPACE) as acted:
        view = View.of(acted.record)
        acted.files.put(acted.record.rel, view_writes.taken_up(ctx, view, why))
        acting.act(
            ctx,
            acted.files,
            f"Took the view `{acted.id}` up again: `{acted.record.rel}`.",
            question=f"Take the view `{acted.id}`, {quoted(view.shows)}, up again, because "
            f"{quoted(why)}?",
            decided=args.person_decided,
        )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
