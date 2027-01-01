#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — place write, `pkit product place write <place> [--goes-against
<link>...] [--answers-request <link>...] [--person-decided]`: write the draft of a field place `pkit
product place draft` showed, new or changed, on the person's yes to all of it (product-development
DEC-012 point 3), with who said yes and the moment kept with the place, each used thing and each
question it writes. Without the person's word it shows the draft again and writes nothing.

What it writes is exactly what was shown. The draft is worked out again over the files as they now
stand, and where that would show anything else, since the place, a passage, the numbers given or the
name of a model or a piece changed meanwhile, the write is refused and the draft is to be shown
again. What else is said of a piece elsewhere refuses nothing. Once written, the draft is removed.

It says so where the place names a picture or a source of a report whose pictures wait for the
person's second yes, or a model, or a used thing at another place, not committed yet, since the
place is then committed no earlier than they are.

Where an element takes after a used thing, and the place now says something in a part of which
that link kept nothing, of the thing or of a piece of it, the link takes the statement in, in the
same write (DEC-016 point 1), and the command names it. That asks for nothing more, save where
`--goes-against` or `--answers-request` names the link, by its element and its used thing,
`<element>:<used-thing>`: what fills the gap goes against what to take, or answers what a sketch
request showed as not found. The link then needs a look until the person answers (point 4). One
whose statement changed, or was joined by another, needs one by itself.

Refused, writing nothing: a place no draft waits for in this checkout, a draft that no longer reads
as it was shown, a link named in which it fills no gap, and whatever would leave the check with an
error.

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
from _lib.common import ids, numbering, writes
from _lib.common.model import Holdings
from _lib.common.writes import Files
from _lib.real_use import drafts
from _lib.real_use.drafts import Kept
from _lib.real_use.places import (
    field_place_commits,
    field_place_document,
    field_place_draft_lines,
    field_place_drafts,
    field_place_waiting,
    field_place_writes,
)
from _lib.real_use.places.field_place_writes import Planned
from _lib.real_use.takes_after import takes_after_gaps, takes_after_lines, takes_after_writes
from _lib.records import acting, look, recording
from _lib.records.acting import Context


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
    made.add_argument(
        "--goes-against",
        nargs="+",
        default=[],
        metavar="LINK",
        help="A link in which this fills a gap and goes against what to take, as "
        "`<element>:<used-thing>`, the way the draft names it. It then needs a look.",
    )
    made.add_argument(
        "--answers-request",
        nargs="+",
        default=[],
        metavar="LINK",
        help="A link in which this fills a gap and answers what a sketch request showed as not "
        "found, named the same way. It then needs a look.",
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
        if drafts.digest(shown) != kept.shown:
            raise drafts.shown_otherwise(place_id, field_place_drafts.COMMAND)
        after = held.with_record(ids.FIELD_PLACE_NAMESPACE, planned.record)
        filled = takes_after_writes.fill(files, after, planned.product)
        given = {look.GOES_AGAINST: args.goes_against, look.ANSWERS_REQUEST: args.answers_request}
        takes_after_gaps.ask(ctx, files, filled, given)
        asks = "".join(f"{line}\n" for line in takes_after_lines.gaps_asked(given))
        whole = "\n".join(shown)
        waits = [
            *field_place_waiting.lines(held, planned.product, planned.after),
            *field_place_commits.lines(
                ctx.root,
                held,
                planned.product,
                planned.after,
                [filled.record.rel] if filled is not None else [],
            ),
        ]
        acting.act(
            ctx,
            files,
            f"Wrote the field place `{place_id}`: `{planned.record.rel}`.",
            question=f"{whole}\n\n{asks}Write this? {field_place_draft_lines.yes_says(planned)}",
            decided=args.person_decided,
        )
        field_place_drafts.remove(ctx.root, place_id)
        if filled is not None:
            ctx.say(takes_after_lines.took_in(filled, planned.record))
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
        raise drafts.shown_otherwise(place_id, field_place_drafts.COMMAND)
    return planned


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
