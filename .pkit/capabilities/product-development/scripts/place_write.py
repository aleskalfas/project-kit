#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — place write, `pkit product place write <place> [--despite
<finding> <why>]... [--left-out <finding> <words>]... [--unreviewed] [--goes-against <link>...]
[--answers-request <link>...] [--person-decided]`: write the draft of a field place `pkit
product place draft` showed, new or changed, on the person's yes to all of it (product-development
DEC-012 point 3), with who said yes and the moment kept with the place, each used thing and each
question it writes. Without the person's word it shows the draft again and writes nothing.

What it writes is exactly what was shown. The draft is worked out again over the files as they now
stand, and where that would show anything else, since the place, a passage, the numbers given or the
name of a model or a piece changed meanwhile, the write is refused and the draft is to be shown
again. What else is said of a piece elsewhere refuses nothing. Once written, the draft is removed.

Where the draft writes a statement or a mark, or takes one away, it is written only with what
`pkit product place judge` found of just that, which is kept beside the place, or with why no review
could be made, from the judging that tried (DEC-017 points 3 and 7). The person is then shown what
they decide: which things are one, and what the review left open, not each statement again. What it
goes against, and what is left out and would mislead, takes their why, `--despite`, and for what is
left out the guide's words for it too, `--left-out`. The place keeps both. With `--unreviewed` they
want no review, for this one write: they are shown the draft whole, and what was not judged says so.
Without a draft, `--despite` writes their whys for what the kept review of the place goes against.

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
as it was shown, one that was not judged or whose words changed since, a finding that takes a why
and has none, a link named in which it fills no gap, and whatever would leave the check with an
error.

Exit codes:
  0  written
  1  refused, nothing written
  2  usage error
  3  the person's word is needed, nothing written"""

from __future__ import annotations

import argparse
import sys
from dataclasses import replace
from datetime import date, datetime

from _lib.application import running
from _lib.common import ids, numbering, writes
from _lib.common.model import Holdings, Record
from _lib.common.writes import Files
from _lib.real_use import drafts
from _lib.real_use.places import (
    field_place_commits,
    field_place_draft_lines,
    field_place_drafted,
    field_place_drafts,
    field_place_reviews,
    field_place_waiting,
)
from _lib.real_use.places.field_place_writes import Planned
from _lib.real_use.places.review import (
    place_commands,
    place_kept_review,
    place_review_flags,
    place_scope,
    place_taken,
)
from _lib.real_use.places.review.place_taken import Given, Taken
from _lib.real_use.places.review.place_waiting import Which
from _lib.real_use.takes_after import takes_after_gaps, takes_after_lines, takes_after_writes
from _lib.records import acting, look, recording
from _lib.records.acting import Context


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product place write",
        description="Write the draft of a field place `pkit product place draft` showed, exactly "
        "as shown, with what `pkit product place judge` found of it, on your yes. What the review "
        "goes against takes your why. Asked at a terminal, needed off one.",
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
    place_review_flags.answering(made)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    place_id = str(args.id)
    if (args.despite or args.left_out) and not field_place_drafts.waits(ctx.root, place_id):
        given = place_review_flags.given(args)
        place_kept_review.answer(ctx, place_id, given, decided=args.person_decided)
        return
    with numbering.locked(ctx.root):
        kept = field_place_drafts.read(ctx.root, place_id)
        files = Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        planned = field_place_drafted.planned(ctx, files, held, place_id, kept)
        shown = field_place_draft_lines.lines(planned)
        if drafts.digest(shown) != kept.shown:
            raise drafts.shown_otherwise(place_id, field_place_drafts.COMMAND)
        taken = _reviewed(ctx, held, planned, kept.shown, place_review_flags.given(args))
        planned = replace(planned, record=Record(planned.record.rel, taken.data))
        files.put(planned.record.rel, taken.data)
        place_taken.put(files, planned.record.rel, taken.review, Which(place_id))
        if taken.is_reviewed:
            shown = field_place_draft_lines.outline(planned)
        after = _as_written(held, planned, taken)
        filled = takes_after_writes.fill(files, after, planned.product)
        given = {look.GOES_AGAINST: args.goes_against, look.ANSWERS_REQUEST: args.answers_request}
        takes_after_gaps.ask(ctx, files, filled, given)
        asks = "".join(f"{line}\n" for line in takes_after_lines.gaps_asked(given))
        whole = "\n".join([*shown, *([""] if taken.told else []), *taken.told])
        says = field_place_draft_lines.yes_says(planned, is_reviewed=taken.is_reviewed)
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
            question=f"{whole}\n\n{asks}Write this? {says}",
            decided=args.person_decided,
        )
        field_place_drafts.remove(ctx.root, place_id)
        place_taken.ended(ctx, planned.product, Which(place_id))
        if filled is not None:
            ctx.say(takes_after_lines.took_in(filled, planned.record))
        for line in waits:
            ctx.say(line)


def _reviewed(ctx: Context, held: Holdings, planned: Planned, draft: str, given: Given) -> Taken:
    """What the write of `planned` takes of its review, where it writes what is judged. `draft` is
    the digest of what was shown of it."""
    place_id = planned.after.id
    return place_taken.taken(
        ctx,
        held,
        place_scope.of_change(ctx.root, held, planned.product, planned.before, planned.after),
        Which(place_id),
        planned.before,
        planned.record.data,
        given,
        draft=draft,
        commands=place_commands.of_draft(place_id),
    )


def _as_written(held: Holdings, planned: Planned, taken: Taken) -> Holdings:
    """`held` as the write leaves it: with the place as `planned` has it and the review `taken`, so
    that a link that takes a statement in records how sure it is as the person just let it stand."""
    after = held.with_record(ids.FIELD_PLACE_NAMESPACE, planned.record)
    if taken.review is None:
        return after
    review = field_place_reviews.record(planned.record.rel, taken.review)
    return after.with_place_review(taken.review.place, review)


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
