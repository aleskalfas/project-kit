#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — shaping point settle, `pkit product shaping point settle <id>
--answer --why [--qualities <id>...] [--person-decided]`: settle a shaping point on the person's
word (DEC-006 points 2 and 7): the answer, one of its options or another, why, and the qualities of
its product it answers, a state added after its states before, with who settled it and the moment.
It rests on its product's intended experience, where one is stated, and on those qualities, each
kept as a fingerprint in the state, so it needs a look where either changes. Settling it again
settles it anew, the earlier states kept. Refused for a shaping point the location does not hold,
one set aside, which is opened again first, and a quality of another product or none the location
holds. The person's judgement: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common import writes
from _lib.common.model import Record
from _lib.common.writes import Refused
from _lib.records import acting, kinds, recording
from _lib.records.acting import Context
from _lib.records.shaping import shaping, shaping_writes


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product shaping point settle",
        description="Settle a shaping point: its answer, why, and the qualities it answers. "
        "The person's judgement: asked at a terminal, needed off one.",
    )
    made.add_argument("id", help="The shaping point's id, such as `bike-repair--sp-004-how-fast`.")
    kinds.SETTLING.add_flags(made, required=True)
    kinds.ANSWERED.add_flag(made, required=False)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    fields = kinds.SETTLING.given(args)
    files = writes.Files(ctx.root, writes.for_writing(ctx.root))
    held = recording.held(files)
    record = shaping_writes.point(held, args.id)
    if shaping_writes.latest_name(record.data) == shaping.SET_ASIDE:
        raise Refused(
            f"the shaping point `{args.id}` is set aside: open it again first, "
            f"`pkit product shaping point reopen {args.id} --why <why>`"
        )
    product = shaping_writes.product_of(args.id)
    answered = recording.referenced(held, product, kinds.ANSWERED, kinds.ANSWERED.given(args) or [])
    entry = {
        shaping.STATE: shaping.SETTLED,
        shaping.ANSWER: fields["answer"],
        shaping.WHY: fields["why"],
        **answered,
    }
    data = shaping_writes.with_state(held, record.data, shaping_writes.stamped(ctx, entry))
    qualities = kinds.ANSWERED.ids(answered)
    answers = f", answering {', '.join(f'`{each}`' for each in qualities)}" if qualities else ""
    shaping_writes.write(
        ctx,
        files,
        held,
        [Record(record.rel, data)],
        f"Settled the shaping point `{args.id}`: `{record.rel}`.",
        question=f"Settle the shaping point `{args.id}`, "
        f"{shaping_writes.quoted(record.data.get(shaping.QUESTION, ''))}, with the answer "
        f"{shaping_writes.quoted(fields['answer'])}, because {shaping_writes.quoted(fields['why'])}"
        f"{answers}?",
        decided=args.person_decided,
    )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
