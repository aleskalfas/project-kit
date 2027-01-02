#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — left-out change, `pkit product left-out change <used-thing>
(--because <words> | --clear because) --why [--person-decided]`: change why the product leaves a
real thing out on purpose, on the person's yes (product-development DEC-020 point 3). The file of
links keeps what stood before, with why it changed, who and the moment.

Refused for a used thing its product does not leave out. The person's word: asked at a terminal,
needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common import numbering, writes
from _lib.common.writes import Files
from _lib.real_use.origins import left_out, left_out_writes
from _lib.real_use.takes_after import takes_after_commits
from _lib.records import acting, kinds, recording
from _lib.records.acting import Context
from _lib.records.shaping.shaping_writes import quoted


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product left-out change",
        description="Change why the product leaves a real thing out on purpose, and say why it "
        "changed. Asked at a terminal, needed off one.",
        epilog="Example: pkit product left-out change lamp--fp-001-oil-lamp--ut-002 --because "
        "'Nobody is to trim anything' --why 'It was never about the flame'",
    )
    made.add_argument(
        "thing", help="The used thing left out, by its id, such as `lamp--fp-001-oil-lamp--ut-002`."
    )
    left_out_writes.WORDS.add_flags(made, required=False)
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why, thing = kinds.WHY.given(args)["why"], str(args.thing)
    because = left_out_writes.WORDS.changed({}, args).get(left_out.BECAUSE)
    with numbering.locked(ctx.root):
        files = Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        record = left_out_writes.changed(ctx, files, held, thing, because, why)
        if record is None:
            ctx.say(f"Why `{thing}` is left out says that already; nothing changed.")
            return
        now = f"to read {quoted(because)}" if because else "to give no reason"
        product = left_out_writes.product_of(thing)
        waits = takes_after_commits.of_file(ctx.root, held, product, record)
        acting.act(
            ctx,
            files,
            f"Changed why `{thing}` is left out: `{record.rel}`.",
            question=f"Change why the product leaves out `{thing}` {now}, because {quoted(why)}?",
            decided=args.person_decided,
        )
        for line in waits:
            ctx.say(line)


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
