#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — models write, `pkit product models write <product>
[--person-decided]`: write the draft of a product's models `pkit product models draft` showed, on
the person's yes to all of it (product-development DEC-014 points 1 and 5), with who said yes and
the moment kept with each model and each tie it writes. Without the person's word it shows the draft
again and writes nothing.

What it writes is exactly what was shown. The draft is worked out again over the files as they now
stand, and where that would show anything else, since a model, a passage or what names one set aside
changed meanwhile, the write is refused and the draft is to be shown again. Once written, the draft
is removed.

It says so where a tie cites a source of a report whose pictures wait for the person's second yes,
since the list is then committed no earlier than they are.

Refused, writing nothing: a product no draft waits for in this checkout, a draft that no longer
reads as it was shown, and whatever would leave the check with an error.

Exit codes:
  0  written
  1  refused, nothing written
  2  usage error
  3  the person's word is needed, nothing written"""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common import numbering, writes
from _lib.real_use import drafts
from _lib.real_use.models import (
    field_model_document,
    field_model_draft_lines,
    field_model_drafts,
    field_model_waiting,
    field_model_writes,
)
from _lib.records import acting, recording
from _lib.records.acting import Context


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product models write",
        description="Write the draft of a product's models `pkit product models draft` showed, "
        "exactly as shown, on your yes to all of it. Asked at a terminal, needed off one.",
        epilog="Example: pkit product models write cafe",
    )
    made.add_argument("product", help="The product's id, such as `cafe`.")
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    product, command = str(args.product), field_model_drafts.COMMAND
    with numbering.locked(ctx.root):
        files = writes.Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        recording.product_held(held, product)
        rel = field_model_drafts.lies_at(product)
        kept = drafts.read(ctx.root, rel, product, command)
        document = field_model_document.read(kept.document)
        planned = field_model_writes.planned(ctx, files, held, product, document)
        shown = field_model_draft_lines.lines(planned) if planned is not None else []
        if planned is None or drafts.digest(shown) != kept.shown:
            raise drafts.shown_otherwise(product, command)
        whole = "\n".join(shown)
        acting.act(
            ctx,
            files,
            f"Wrote the models of `{product}`: `{planned.record.rel}`.",
            question=f"{whole}\n\nWrite this? {field_model_draft_lines.YES_SAYS}",
            decided=args.person_decided,
        )
        drafts.remove(ctx.root, rel)
        for line in field_model_waiting.lines(held, product, planned.after):
            ctx.say(line)


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
