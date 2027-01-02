#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — sketch request new, `pkit product sketch request new <product>
--slug --kind sketch|storyboard --serves <id> --question --elements <id>... --shows
how-it-was|an-idea [--real <element> [<thing> [<model>...]]]... [--real-also <element> <line>...]...
[--real-without <element> <line>...]... [--change <element> <text> <view>...]... [--afresh <id>...]
[--annotation <text>]... [--note <text> <element>...]... [--frame <number> <text> [<element>
<state>]...]... [--field-picture <picture> <text>]... [--sketch-slug] [--brings <link> <line>...]...
[--brings-nothing-of <link>...] [--goes-against <link> <statement>...]... [--otherwise <link>
<statement> <text>]... [--judge | --findings | --despite <finding> <text>...] [--again]
[--person-decided]`: write a request for a new sketch or storyboard of a product on the person's yes
(DEC-007 point 5): the elements to draw, each bringing all it contains, what the sketch serves, the
one question it answers, and the annotations and behaviour notes asked for, each numbered within the
request, with who gave them and the moment. An element is drawn as its kept views show it, unless
--change says what changes of it and which kept views, retired or not, to start from, or --afresh
has it drawn without looking at them (DEC-008 point 4). For a storyboard, --frame says what happens
in a frame and the state of each element that matters there. A field picture named with what to take
from it is one the sketcher sees, and it sees no other (DEC-010 point 9). --shows says whether the
sketch shows how something real was or an idea, and --real gives each element that is real in the
first, with the real thing it shows, as the used thing of a field place, and the models meant, where
the field has any (DEC-015 point 1); given alone, the one thing the element takes after. What the
sketch says of it comes from the field place, in place of the element's own words: what it was for,
how it was worked, and what it acted on where both are drawn. --real-also names lines beside those,
which answer the question, and --real-without drops one, which is kept and told (DEC-020 point 5;
DEC-021 point 4). It warns where an idea names a model or a field picture. With --judge it writes
nothing, and has an agent hold the words of a sketch of how it was against what was read of the real
things, on the person's yes to what that may cost. The review waits in the agent workspace, and such
a request is written only with a review of its very words, or with why none could be made.
--findings tells all that review found, what is left out and misleads nobody among it, which --judge
only counts. --despite gives why the person has it drawn against a finding that asks for it (points
4 and 5). Where an element it brings takes after a real thing, --brings says which few lines on that
thing the sketcher is given, beside the person's own, or --brings-nothing-of that it is given none;
the question shows each, and a file beside the request holds them (DEC-016 point 2). Its id is the
product's, `rq`, the next number never given within the product and the slug,
`<product>--rq-<NNN>-<slug>`, written to the product's folder. The sketch takes a slug of its own
through `--sketch-slug`, the request's where it is left out. A product with no style file yet gets
one with it, how its sketches look, a copy of the one the capability ships, with its reference
drawing (point 6). It starts no sketcher. Refused for a product the location does not hold, a slug
of another form, a shaping point, a variation or an element of another product, an element retired
or not held, a note naming no element or one the request does not bring, an element to change with
no words or no kept view that shows it, a field picture of another product, one no record holds or
one removed, an element to draw each kept view of which is retired, of which the request says
nothing, how it was with no real element, an idea with one, a real thing no field place holds, or
with no model where the field has some, one of which the research model says too little, with what
is missing there, how it was with no review of its words as they stand, or with a finding that asks
for the person's why and has none, and an element that takes after a thing nobody said what is
brought of, with what the field says of it to pick from. The person's word: asked at a terminal,
needed off one.

With --judge it exits 0 once the words were judged, whatever was found, and 1 where they could not
be, with why. Words a review stands of are judged once more only with --again."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Mapping, Sequence
from datetime import date, datetime
from typing import Any

from _lib.application import running
from _lib.common import numbering, writes
from _lib.common.model import Holdings
from _lib.records import acting, kinds, recording
from _lib.records.acting import Context
from _lib.records.shaping.shaping_writes import quoted
from _lib.sketches import sketch_style
from _lib.sketches.brings import (
    sketch_brings_flags,
    sketch_brings_lines,
    sketch_brings_settling,
    sketch_brings_writes,
)
from _lib.sketches.kept_views import kept_views
from _lib.sketches.real_words import real_word_lines, real_word_settling
from _lib.sketches.requests import (
    sketch_anew_writes,
    sketch_element_words,
    sketch_field_pictures,
    sketch_frame_words,
    sketch_real_writes,
    sketch_request_asking,
    sketch_request_writes,
)
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.reviews import sketch_review_writes


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product sketch request new",
        description="Write a request for a new sketch or storyboard of a product, on your yes to "
        "its words. It starts no sketcher. One of how something real was is written only once its "
        "words were held against what research found, by the same command with `--judge`. Asked at "
        "a terminal, needed off one.",
        epilog="Example: pkit product sketch request new bike-repair --slug booking-screen --kind "
        "sketch --serves bike-repair --question 'How does the rider choose a slot?' --elements "
        "bike-repair--el-006-booking-screen --shows an-idea",
    )
    made.add_argument("product", help="The product's id, such as `bike-repair`.")
    sketch_request_asking.slug_flag(made)
    made.add_argument(
        "--sketch-slug",
        help="The slug that will name the sketch in its id, of the same form; the request's own "
        "where it is left out.",
    )
    made.add_argument(
        "--kind",
        required=True,
        choices=requests.KINDS,
        help="What to draw: a `sketch`, one page, or a `storyboard`, a sketch of numbered frames.",
    )
    kinds.SERVES.add_flag(made, required=True)
    kinds.SKETCH_REQUEST.add_flags(made, required=True)
    kinds.DRAWS.add_flag(made, required=True)
    sketch_real_writes.flags(made)
    real_word_settling.flags(made)
    sketch_request_asking.anew_flags(made, "kept, retired ones among them")
    sketch_request_asking.mark_flags(made)
    sketch_frame_words.flag(made)
    sketch_request_asking.field_picture_flag(made)
    sketch_brings_flags.flags(made)
    sketch_review_writes.flags(made)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> int | None:
    product = str(args.product)
    slug = sketch_request_asking.slug(args.slug)
    waits_as = sketch_review_writes.waits_as(slug)
    sketch_review_writes.refuse_again_alone(args)
    if args.judge or args.findings:
        with numbering.locked(ctx.root):
            held = recording.held(writes.Files(ctx.root, writes.for_writing(ctx.root)))
            content = _content(ctx, args, held)
            real = real_word_settling.settled(ctx.root, held, product, content, args)
            if args.judge:  # What refuses the request does so before a judging that costs.
                sketch_brings_settling.settled(ctx.root, held, product, content, args)
        words = sketch_element_words.of_research(real)
        if args.findings:
            return sketch_review_writes.tell(ctx, held, product, content, waits_as, words)
        for line in real_word_lines.asked(real):
            ctx.say(line)
        return sketch_review_writes.judge(
            ctx,
            held,
            product,
            content,
            waits_as,
            words,
            decided=args.person_decided,
            again=args.again,
        )
    with numbering.locked(ctx.root):
        files = writes.Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        content = _content(ctx, args, held)
        brings = sketch_brings_settling.settled(ctx.root, held, product, content, args)
        real = real_word_settling.settled(ctx.root, held, product, content, args)
        words = sketch_element_words.of_research(real)
        review = sketch_review_writes.taken(
            ctx, held, product, content, waits_as, words, args.despite
        )
        written = sketch_request_writes.put_open(ctx, files, held, product, slug, content)
        written = sketch_brings_writes.put(files, held, written, brings, real)
        sketch_review_writes.put(files, written, review)
        sketch_style.ensured(ctx, files, product)
        wrote = sketch_style.started(files, product)
        warned = sketch_real_writes.warning(ctx.root, held, product, written.data)
        beside = [
            *(review.asked if review is not None else []),
            *real_word_lines.asked(real),
            *sketch_brings_lines.asked(brings),
        ]
        waits = sketch_brings_writes.waits(ctx.root, held, product, written, brings)
        acting.act(
            ctx,
            files,
            f"Wrote the sketch request `{written.data['id']}`, open: `{written.rel}`. No sketcher "
            f"is started on it yet.{sketch_brings_writes.beside(written)}"
            + (f" Wrote {wrote}." if wrote else "")
            + warned,
            question=_question(ctx, held, product, written.data, beside)
            + (f" It writes {wrote}, too." if wrote else "")
            + warned,
            decided=args.person_decided,
        )
        for line in waits:
            ctx.say(line)
    return None


def _content(ctx: Context, args: argparse.Namespace, held: Holdings) -> dict[str, Any]:
    """What the request holds, from what `args` gives."""
    product = str(args.product)
    recording.product_held(held, product)
    sketch_slug = args.slug if args.sketch_slug is None else args.sketch_slug
    fields = kinds.SKETCH_REQUEST.given(args)
    asked = sketch_request_writes.annotations(args.annotation)
    content: dict[str, Any] = {
        requests.KIND: args.kind,
        requests.SKETCH_SLUG: sketch_request_asking.slug(sketch_slug),
        requests.SERVES: sketch_request_writes.serving(held, product, str(args.serves)),
        requests.QUESTION: fields[requests.QUESTION],
        **sketch_request_writes.drawing(held, product, kinds.DRAWS.given(args) or []),
    }
    brought = requests.brought(held, product, content)
    known = sketch_anew_writes.Known(kept_views.of_product(held, product))
    given = kinds.AFRESH.given(args) or []
    content |= sketch_anew_writes.how_drawn(held, product, known, args.change, given, brought)
    sketch_anew_writes.has_a_view(held, product, kinds.DRAWS.ids(content), content)
    noted = sketch_request_writes.notes(held, product, args.note, brought)
    content |= {requests.ANNOTATIONS: asked} if asked else {}
    content |= {requests.NOTES: noted} if noted else {}
    storyboard = args.kind == requests.STORYBOARD
    content |= sketch_frame_words.content(held, product, args.frame, brought, storyboard=storyboard)
    content |= sketch_field_pictures.content(held, product, args.field_picture)
    return content | sketch_real_writes.content(
        ctx.root, held, product, args.shows, args.real, brought
    )


def _question(
    ctx: Context,
    held: Holdings,
    product: str,
    data: Mapping[str, Any],
    beside: Sequence[str],
) -> str:
    """The question that takes the person's yes to the request's words, with what is said of its
    review and of what its elements take after, `beside`."""
    parts = [
        *sketch_real_writes.asked(ctx.root, held, product, data),
        *beside,
        sketch_request_asking.drawing(held, product, data),
        *sketch_request_asking.in_others_words(held, product, data),
        *sketch_request_asking.drawn_anew(data),
        *sketch_request_asking.annotated(requests.annotations(data)),
        *sketch_request_asking.noted(requests.notes(data)),
        *sketch_frame_words.asked(data),
        *sketch_field_pictures.asked(ctx.root, held, data),
    ]
    return (
        f"Write the sketch request `{data['id']}`, for a {data[requests.KIND]} to be named "
        f"`{data[requests.SKETCH_SLUG]}`, serving `{requests.served(data)}` and answering "
        f"{quoted(data[requests.QUESTION])}: {'; '.join(parts)}?"
    )


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
