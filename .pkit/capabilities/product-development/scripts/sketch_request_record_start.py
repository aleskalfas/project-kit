#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — sketch request record-start, `pkit product sketch request
record-start <id> --sketcher <name> [--may-use <picture>...] [--despite <finding> <text>]...
[--person-decided]`: record on an open sketch request that a sketcher is started on it (DEC-007
point 5): which sketcher, who said so and the moment; the fingerprints of the shaping point or the
variation the request serves and of the style the sketcher draws in, the product's as it stands or,
for a sketch drawn again in the style it had, that of the version redrawn (DEC-008 point 4); and,
for each element the request brings, held by the element's number, its purpose and how it works as
they stand, which the page's outline will show, and the fingerprints of its words and of its place
(DEC-008 point 7); and each kept view the sketcher may look at, to place or only to draw from (point
8). For the field pictures the request names, it writes one file on this computer that names the
file of each, what to take from it and what an agent saw in it, for the sketcher to open (DEC-010
point 9); and the request keeps the person's word that one which waits for it may be used. It starts
no agent. A product with no style file yet gets one, as `new` gives it. A request may be started on
again, and each start is kept. Refused for a request the location does not hold, one withdrawn or
fulfilled, one whose page could no longer be saved, since an element it names was retired, a note
names one it no longer brings, or the sketch it redraws was set aside or has a version since, one
whose sketch needs a look for a reason that came after it was written (DEC-008 point 4), one of how
something real was with no fact review of its words as they stand, or with a finding that asks for
the person's why, which --despite gives (DEC-015 point 5), one that brings of a real thing an
element takes after what changed, needs a look or rests on a passage that addresses an AI, by a
reading made since (DEC-016 point 2), one of how something was where a line it brings of a real
thing was changed, taken away or contested since, or which brings none (DEC-020 point 5), one
naming a field picture whose file is not in this checkout,
that was removed, or that waits for the person's word, and a name of another form than an agent's.
The person's word: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from datetime import date, datetime

from _lib.application import running
from _lib.common import ids
from _lib.common.writes import Refused
from _lib.real_use import kept_pictures
from _lib.records import acting, recording
from _lib.records.acting import Context
from _lib.records.shaping.shaping_writes import quoted
from _lib.sketches import sketch_style
from _lib.sketches.brings import sketch_brings_start
from _lib.sketches.real_words import real_word_since
from _lib.sketches.requests import (
    sketch_anew_writes,
    sketch_drawable,
    sketch_request_asking,
    sketch_request_writes,
    sketch_start_pictures,
)
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.reviews import sketch_review_writes


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product sketch request record-start",
        description="Record on an open sketch request that a sketcher is started on it, with the "
        "words of the elements it brings as they stand. It starts no agent. The person's word: "
        "asked at a terminal, needed off one.",
        epilog="Example: pkit product sketch request record-start "
        "bike-repair--rq-001-booking-screen --sketcher product-sketcher",
    )
    made.add_argument("id", help="The request's id, such as `bike-repair--rq-001-booking-screen`.")
    made.add_argument(
        "--sketcher",
        required=True,
        metavar="NAME",
        help="The name of the agent that draws, such as `product-sketcher`.",
    )
    made.add_argument(
        sketch_start_pictures.FLAG,
        nargs="+",
        default=[],
        metavar="PICTURE",
        help="Each field picture the request names that waits for your word, by its id, once you "
        "have seen it and say that it may be used.",
    )
    sketch_review_writes.despite_flag(made)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    sketcher = str(args.sketcher)
    if not ids.is_segment(sketcher):
        raise Refused(
            f"`{sketcher}` is no agent's name: lower-case words of letters and digits joined by "
            f"single hyphens, such as `product-sketcher`"
        )
    with recording.acting_on(ctx.root, args.id, ids.SKETCH_REQUEST_NAMESPACE) as acted:
        asked = acted.record.data
        kept = kept_pictures.named(
            ctx.root,
            acted.held,
            (each[requests.PICTURE] for each in requests.field_pictures(asked)),
        )
        data = sketch_start_pictures.with_the_word(ctx, asked, kept, args.may_use)
        sketch_drawable.still_open(acted.id, data)
        sketch_drawable.still_drawable(acted.held, acted.product, acted.id, data)
        sketch_drawable.all_answered(acted.held, acted.product, acted.id, data)
        sketch_brings_start.still_given(ctx.root, acted.held, acted.product, acted.record)
        real_word_since.still_given(ctx.root, acted.held, acted.product, acted.record)
        sketch_review_writes.for_start(
            ctx, acted.files, acted.held, acted.product, acted.record, args.despite
        )
        style = sketch_style.ensured(ctx, acted.files, acted.product)
        wrote = sketch_style.started(acted.files, acted.product)
        offered = sketch_anew_writes.offered(acted.held, acted.product, data)
        start = sketch_request_writes.started(
            ctx, acted.held, acted.product, data, sketcher, style, offered
        )
        pictures = sketch_start_pictures.put(acted.files, acted.id, data, kept)
        starts = [*requests.starts(data), start]
        acted.files.put(acted.record.rel, {**data, requests.STARTS: starts})
        acting.act(
            ctx,
            acted.files,
            f"Recorded the start of `{sketcher}` on the sketch request `{acted.id}`: "
            f"`{acted.record.rel}`."
            + (f" Wrote {wrote}." if wrote else "")
            + (f" It opens the field pictures `{pictures}` names." if pictures else ""),
            question=f"Record that the sketcher `{sketcher}` is started on the sketch request "
            f"`{acted.id}`, {sketch_request_asking.about(data)}"
            + "".join(
                f", say that you have seen the field picture `{each}`, which waited for your word "
                f"({kept[each].waits}), and that it may be used"
                for each in args.may_use
            )
            + "".join(
                f", say why it is drawn against {name} of its review, {quoted(why)}"
                for name, why in args.despite
            )
            + (f", and write {wrote}?" if wrote else "?"),
            decided=args.person_decided,
        )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
