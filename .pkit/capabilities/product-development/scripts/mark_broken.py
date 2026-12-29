#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — mark-broken, `pkit product mark-broken <id> --why
[--person-decided]`: mark a sketch or a kept view that a change broke, on the person's word, with
why (DEC-008 point 7): one that `status` does not list and that now shows something untrue, no
longer fits what stands around it, or no longer answers its question. It needs a look from then on,
until the person confirms it, retires the view, or has the sketch drawn again by a request that
answers the mark. Refused for a sketch set aside and a retired view, which need none. The person's
word: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common import ids, numbering, writes
from _lib.records import acting, kinds, recording
from _lib.records.acting import Context
from _lib.records.shaping.shaping_writes import quoted
from _lib.sketches import drawing_decided


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product mark-broken",
        description="Mark a sketch or a kept view that a change broke, with why, so that it needs "
        "a look until that is answered. The person's word: asked at a terminal, needed off one.",
        epilog="Example: pkit product mark-broken bike-repair--sk-002-evening-street --why 'The "
        "queue stands at a side with no counter'",
    )
    made.add_argument(
        "id",
        help="The id of the sketch or the kept view, such as `bike-repair--sk-002-evening-street`.",
    )
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why = kinds.WHY.given(args)["why"]
    with numbering.locked(ctx.root):
        files = writes.Files(ctx.root, writes.for_writing(ctx.root))
        hit = recording.found(recording.held(files), args.id, drawing_decided.KINDS)
        data, said = hit.record.data, ids.spoken(hit.kind)
        files.put(hit.record.rel, drawing_decided.marked_broken(ctx, hit.kind, data, why))
        acting.act(
            ctx,
            files,
            f"Marked the {said} `{data['id']}` as broken by a change: `{hit.record.rel}`.",
            question=f"Mark the {said} `{data['id']}` as broken by a change, because "
            f"{quoted(why)}?",
            decided=args.person_decided,
        )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
