#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — place write, `pkit product place write <place>
[--person-decided]`: write the draft of a field place `pkit product place draft` showed, new or
changed, on the person's yes to all of it (product-development DEC-012 point 3), with who said yes
and the moment kept with the place, each used thing and each question it writes. Without the
person's word it shows the draft again and writes nothing.

What it writes is exactly what was shown. The draft is worked out again over the files as they now
stand, and where that would show anything else, since the place, a passage, the numbers given or the
name of a model or a piece changed meanwhile, the write is refused and the draft is to be shown
again. What else is said of a piece elsewhere refuses nothing. Once written, the draft is removed.

It says so where the place names a picture or a source of a report whose pictures wait for the
person's second yes, or a model, or a used thing at another place, not committed yet, since the
place is then committed no earlier than they are.

Refused, writing nothing: a place no draft waits for in this checkout, a draft that no longer reads
as it was shown, and whatever would leave the check with an error.

Exit codes:
  0  written
  1  refused, nothing written
  2  usage error
  3  the person's word is needed, nothing written"""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib import (
    acting,
    field_place_commits,
    field_place_document,
    field_place_draft_lines,
    field_place_drafts,
    field_place_waiting,
    field_place_writes,
    ids,
    numbering,
    recording,
    writes,
)
from _lib.acting import Context
from _lib.field_place_drafts import Kept
from _lib.field_place_writes import Planned
from _lib.model import Holdings
from _lib.writes import Files, Refused


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product place write",
        description="Write the draft of a field place `pkit product place draft` showed, exactly "
        "as shown, on your yes to all of it. Asked at a terminal, needed off one.",
        epilog="Example: pkit product place write cafe--fp-001-baristas-side",
    )
    made.add_argument(
        "id",
        help="The id of the place, as its draft gives it, such as `cafe--fp-001-baristas-side`.",
    )
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    place_id = str(args.id)
    with numbering.locked(ctx.root):
        kept = field_place_drafts.read(ctx.root, place_id)
        files = Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        planned = _planned(ctx, files, held, place_id, kept)
        shown = field_place_draft_lines.lines(planned)
        if field_place_drafts.digest(shown) != kept.shown:
            raise _shown_otherwise(place_id)
        whole = "\n".join(shown)
        waits = [
            *field_place_waiting.lines(held, planned.product, planned.after),
            *field_place_commits.lines(ctx.root, held, planned.product, planned.after),
        ]
        acting.act(
            ctx,
            files,
            f"Wrote the field place `{place_id}`: `{planned.record.rel}`.",
            question=f"{whole}\n\nWrite this? {field_place_draft_lines.yes_says(planned)}",
            decided=args.person_decided,
        )
        field_place_drafts.remove(ctx.root, place_id)
        for line in waits:
            ctx.say(line)


def _planned(ctx: Context, files: Files, held: Holdings, place_id: str, kept: Kept) -> Planned:
    """What the draft `kept` would write over the files as they now stand. Raises Refused where it
    is another place's or nothing any more."""
    document = field_place_document.read(kept.document)
    record = held.of_kind(ids.FIELD_PLACE_NAMESPACE).get(place_id)
    if record is not None:
        planned = field_place_writes.changed(ctx, files, held, record, document)
    else:
        named, slug = ids.named(place_id), ids.slug_of(place_id)
        assert named is not None and named.product is not None and slug is not None
        planned = field_place_writes.new(ctx, files, held, named.product, slug, document)
    if planned is None or planned.after.id != place_id:
        raise _shown_otherwise(place_id)
    return planned


def _shown_otherwise(place_id: str) -> Refused:
    return Refused(
        f"the files changed since the draft of `{place_id}` was shown, so it would write something "
        f"else than was shown: hand it to `pkit product place draft` again, which shows it as it "
        f"now is"
    )


def main() -> int:
    return acting.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
