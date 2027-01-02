#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — sketch request judge, `pkit product sketch request judge <id>
[--again] [--person-decided]`: have the words of a sketch request already written, of how something
real was, held against what research found (DEC-015 points 4 and 5), as `sketch request new` and
`redraw` do with `--judge` before one is written. It is for a request whose words changed since they
were judged, on which no sketcher is started, and for one that holds no review.

One run of the capability's fact reviewer gets the answers read for the request's real things, its
words as they now stand, claim by claim, what an agent saw in its pictures, and what the last review
found. It gives each claim a verdict, and says what the words leave out. The new review joins those
the request has, in the file beside it, and is the one that counts. Where no run could be made, or
one gave nothing, that is kept with why, unless a review of the very same words stands. Where one
stands already, no run is started, and what it found is said again, unless `--again` asks for
another. The project is written as soon as the run ends, with no other question: a review is an
agent's word, and going on against one is the person's, `sketch request record-start --despite`.

Prints what the review came to, then each finding, the worst first, with the quotes it rests on.
What is left out and misleads nobody is only counted: `pkit product show` lists it. Refused for a
request the location does not hold, one that does not show how it was, one with a real thing nothing
was read for, and an open one that no sketcher could be started on, since what it brings of the
research model changed, or it brings nothing of it (DEC-020 point 5). The person's word to what the
run may cost and how long it may take: asked at a terminal, needed off one.

Exit codes:
  0  judged, whatever was found
  1  refused, or not reviewed, with why
  2  usage error
  3  the person's word is needed, and no run was started"""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common import ids, numbering, writes
from _lib.common.writes import Files, Refused
from _lib.records import acting, recording
from _lib.records.acting import Context
from _lib.records.shaping import shaping_writes
from _lib.research.facts import fact_limits
from _lib.sketches.real_words import real_word_since
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.reviews import (
    sketch_judging,
    sketch_review_files,
    sketch_review_lines,
    sketch_review_writes,
    sketch_reviews,
)


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product sketch request judge",
        description="Have the words of a sketch request of how something real was held against "
        "what research found, once they changed since they were judged, or where it holds no "
        "review. Prints what the review came to, then each finding, the worst first, with the "
        "quotes it rests on, and keeps it beside the request. It costs a run of an agent: asked "
        "at a terminal, needed off one. Words judged already are not judged again: it prints what "
        f"was found. {fact_limits.time_told(fact_limits.read().judging)}",
        epilog="Example: pkit product sketch request judge cafe--rq-001-steam-knob",
    )
    made.add_argument("id", help="The request's id, such as `cafe--rq-001-steam-knob`.")
    sketch_review_writes.again_flag(made)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> int:
    held = recording.held(Files(ctx.root, writes.recorded_alone(ctx.root, "a review")))
    request = recording.found(held, args.id, [ids.SKETCH_REQUEST_NAMESPACE]).record
    request_id = str(request.data["id"])
    product = shaping_writes.product_of(request_id)
    proposal = sketch_review_writes.proposal_of(ctx.root, held, product, request.data)
    if proposal is None:
        raise Refused(
            f"the sketch request `{request_id}` does not show how something real was, so there is "
            f"nothing to hold it against"
        )
    if requests.state(request.data) == requests.OPEN:  # No run is paid for what no start takes.
        real_word_since.still_given(ctx.root, held, product, request)
    listed_by = f"`pkit product show {request_id}` lists them"
    before = sketch_reviews.latest(held, request_id)
    stood = before is not None and sketch_review_writes.stands(before, proposal)
    if before is not None and stood and not args.again:
        ctx.say(sketch_review_writes.NOT_AGAIN)
        sketch_review_writes.say(ctx, before, listed_by=listed_by)
        return acting.DONE
    review = sketch_judging.judged(
        ctx, held, product, proposal, before, decided=args.person_decided
    )
    if review.not_reviewed is not None and stood:
        ctx.say(f"{sketch_review_lines.summary(review)}. The earlier review of these words stands.")
        return acting.REFUSED
    with numbering.locked(ctx.root):
        files = Files(ctx.root, writes.recorded_alone(ctx.root, "a review"))
        every = sketch_reviews.of_request(recording.held(files), request_id)
        rel = sketch_review_files.put(files, request_id, request.rel, [*every, review])
        acting.content(ctx, files, f"Kept the review of `{request_id}`: `{rel}`.")
    sketch_review_writes.say(ctx, review, listed_by=listed_by)
    return sketch_review_writes.code_of(review)


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
