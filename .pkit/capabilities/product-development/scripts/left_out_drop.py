#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — left-out drop, `pkit product left-out drop <used-thing> --why
[--person-decided]`: have the product leave a real thing out on purpose no longer, on the person's
yes (product-development DEC-020 point 3), such as one an element is now to take after. What was
said stays in the file of links, dropped, with why, who and the moment.

Refused for a used thing its product does not leave out. The person's word: asked at a terminal,
needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common import numbering, writes
from _lib.common.writes import Files
from _lib.real_use.origins import left_out_writes
from _lib.real_use.takes_after import takes_after_commits
from _lib.records import acting, kinds, recording
from _lib.records.acting import Context
from _lib.records.shaping.shaping_writes import quoted


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product left-out drop",
        description="Have the product leave a real thing out on purpose no longer, with why. Asked "
        "at a terminal, needed off one.",
        epilog="Example: pkit product left-out drop lamp--fp-001-oil-lamp--ut-002 --why 'The light "
        "is to flicker after all'",
    )
    made.add_argument(
        "thing", help="The used thing left out, by its id, such as `lamp--fp-001-oil-lamp--ut-002`."
    )
    kinds.WHY.add_flags(made, required=True)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    why, thing = kinds.WHY.given(args)["why"], str(args.thing)
    with numbering.locked(ctx.root):
        files = Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        record = left_out_writes.dropped(ctx, files, held, thing, why)
        product = left_out_writes.product_of(thing)
        waits = takes_after_commits.of_file(ctx.root, held, product, record)
        acting.act(
            ctx,
            files,
            f"Dropped that the product leaves out `{thing}`: `{record.rel}`.",
            question=f"Have the product leave out `{thing}` no longer, because {quoted(why)}?",
            decided=args.person_decided,
        )
        for line in waits:
            ctx.say(line)


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
