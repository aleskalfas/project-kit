#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — sketch judge, `pkit product sketch judge <id>
[--person-decided]`: have the finished pictures of a saved sketch of how something real was held
against the words it was drawn from and what research found (DEC-015 point 6). `sketch request
judge` holds the words before anything is drawn, and this the drawing.

It makes the pictures anew from the saved page of the sketch's latest version, in a browser the
person already has: each frame of a storyboard by itself, or a sketch without frames in each state
its page declares. One run of the capability's fact reviewer gets them with the words that were
drawn, the answers read for the real things, what the review of the words found and what the
sketcher says nobody described. It says what each picture shows before it reads what they were to
show. Then it names a control that seems to have fewer values than it had, a picture that shows
something else than its words, and a guess drawn as if it were known. How a drawing looks it does
not judge. What it finds changes nothing of the sketch: a redraw is the person's word.

The review is kept beside the request the sketch was drawn for, under the reviews of its words, and
is of this very drawing: one drawn again, or changed by hand, has none until it is judged. Where no
picture can be made, nothing answers for the real things or the run gave nothing, *pictures not
reviewed* is kept, with why, unless a review of the very same drawing stands.

Prints what each fault is, with what the pictures go against, and what nobody looked at.
Refused for an id that names no sketch, for a sketch that does not show how something real was, one
whose words were never judged, and one with a real thing nothing was read for. The person's word to
what the run may cost and how long it may take: asked at a terminal, needed off one.

Exit codes:
  0  judged, whatever was found
  1  refused, or pictures not reviewed, with why
  2  usage error
  3  the person's word is needed, and no run was started"""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common import ids, numbering, writes
from _lib.common.model import Holdings
from _lib.common.writes import Files
from _lib.records import acting, recording
from _lib.records.acting import Context
from _lib.records.shaping import shaping_writes
from _lib.research.facts import fact_limits
from _lib.sketches.reviews import (
    sketch_picture_judging,
    sketch_picture_lines,
    sketch_picture_reviews,
    sketch_review_files,
)
from _lib.sketches.reviews.sketch_picture_judging import Drawn

_SAVES = "a review of a sketch's pictures"


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product sketch judge",
        description="Have the finished pictures of a saved sketch of how something real was held "
        "against the words it was drawn from and what research found. Prints what was found, with "
        "the quotes it rests on, and keeps it beside the sketch's request. It changes nothing of "
        "the sketch, and does not judge how it looks. It opens the page in a browser you have, and "
        "costs a run of an agent: asked at a terminal, needed off one. "
        f"{fact_limits.time_told(fact_limits.read().pictures)}",
        epilog="Example: pkit product sketch judge cafe--sb-001-steam-tap",
    )
    made.add_argument(
        "id",
        help="The sketch's id, such as `cafe--sb-001-steam-tap`. Its latest version is judged.",
    )
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> int:
    held = recording.held(Files(ctx.root, writes.recorded_alone(ctx.root, _SAVES)))
    sketch = recording.found(held, args.id, [ids.SKETCH_NAMESPACE]).record
    sketch_id = str(sketch.data["id"])
    finished = sketch_picture_judging.drawn(ctx, held, sketch)
    review = sketch_picture_judging.judged(
        ctx, held, shaping_writes.product_of(sketch_id), finished, decided=args.person_decided
    )
    request_id = finished.request_id
    if review.not_reviewed is not None and _stands(held, finished):
        ctx.say(
            f"{sketch_picture_lines.summary(review)}. The earlier review of these pictures stands."
        )
        return acting.REFUSED
    with numbering.locked(ctx.root):
        files = Files(ctx.root, writes.recorded_alone(ctx.root, _SAVES))
        every = sketch_picture_reviews.of_request(recording.held(files), request_id)
        rel = sketch_review_files.put_pictures(files, finished.request.rel, [*every, review])
        acting.content(ctx, files, f"Kept the review of the pictures of `{sketch_id}`: `{rel}`.")
    for line in sketch_picture_lines.review_lines(review):
        ctx.say(line)
    return acting.DONE if review.not_reviewed is None else acting.REFUSED


def _stands(held: Holdings, finished: Drawn) -> bool:
    """Whether the pictures of this very drawing were reviewed before."""
    every = sketch_picture_reviews.of_request(held, finished.request_id)
    return bool(every) and every[-1].not_reviewed is None and every[-1].judged(finished.digest)


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
