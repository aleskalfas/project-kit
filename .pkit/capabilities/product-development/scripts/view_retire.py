#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — view retire, `pkit product view retire <id> --why
[--person-decided]`: retire a kept view that no longer holds, on the person's word, with why
(DEC-008 point 7). It stays with its files, is in its element's collection no more, and no new
version of a sketch may place it, nor a view that holds it. Each sketch and kept view that rests on
it then needs a look, and the command names each; it names, too, each view that was changed from it,
which rests on it no more than any other and may carry the same fault. Refused for one retired
already. The person's word: asked at a terminal, needed off one."""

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
        prog="pkit product view retire",
        description="Retire a kept view that no longer holds, with why. It stays, and no new "
        "sketch places it, until you take it up again. The person's word: asked at a terminal, "
        "needed off one.",
        epilog="Example: pkit product view retire "
        "bike-repair--el-004-repair-van--vw-001-a-by-day --why 'Its counter moved to the back'",
    )
    made.add_argument(
        "id",
        help="The view's id, such as `bike-repair--el-004-repair-van--vw-001-a-by-day`, read by "
        "its numbers and its letter.",
    )
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    with recording.acting_on(ctx.root, args.id, ids.VIEW_NAMESPACE) as acted:
        view = View.of(acted.record)
        acted.files.put(acted.record.rel, view_writes.retired(ctx, view, why))
        changed = view_writes.changed_from(acted.held, acted.product, view.code)
        acting.act(
            ctx,
            acted.files,
            f"Retired the view `{acted.id}`: `{acted.record.rel}`.",
            question=f"Retire the view `{acted.id}`, {quoted(view.shows)}, because {quoted(why)}?",
            decided=args.person_decided,
        )
        if changed:
            ctx.say(
                f"Changed from it, so look whether the same fault was carried into "
                f"{'it' if len(changed) == 1 else 'them'}: {'; '.join(changed)}."
            )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
