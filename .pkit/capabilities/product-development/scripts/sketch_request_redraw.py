#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — sketch request redraw, `pkit product sketch request redraw
<sketch> --version <number> --slug --asks <text> [--elements <id>...] [--change <element> <text>
<view>...]... [--afresh <id>...] [--annotation <text>]... [--drop-annotation <number>...] [--note
<text> <element>...]... [--frame <number> <text> [<element> <state>]...]... [--drop-frame
<number>...] [--field-picture <picture> <text>]... [--drop-field-picture <picture>...] [--shows
how-it-was|an-idea] [--real <element> [<thing> [<model>...]]]... [--drop-real <element>...]
[--real-also <element> <line>...]... [--real-without <element> <line>...]... [--brings <link>
<line>...]... [--brings-nothing-of <link>...] [--goes-against <link> <statement>...]...
[--otherwise <link> <statement> <text>]... [--changes-for <reason>...] [--still-holds <reason>...]
[--new-style] [--judge | --findings | --despite <finding> <text>...] [--again] [--person-decided]`:
write a request to draw a sketch again as its next version, on the person's yes (DEC-007 point 5;
DEC-008 point 4). It draws the elements of the request before it unless --elements names others,
brings that request's annotations and every behaviour note of the sketch not set aside, each under
its number, and gives each one added a number no request of the sketch used. It brings the field
pictures that request named too, unless one is dropped or named again with other words (DEC-010
point 9), and, for a storyboard, what it said of each frame, likewise. It keeps whether the sketch
shows how something real was or an idea, and each real element that request named and this one still
brings, unless one is dropped or given again; --shows says which only where no request of the sketch
did (DEC-015 point 1). One of how it was is written only with a fact review of its words, all it
brings along among them, which --judge has made, --findings tells in full and --despite answers, as
for `sketch request new` (point 5). Of each real thing it shows it brings
what the research model says now, with the lines that request named beside what comes by itself and
without those the person dropped; --real-also and --real-without change that (DEC-020 point 5). Of a
real thing an element takes after it proposes the lines the
request before it brought, as the field then stands, unless --brings names others or
--brings-nothing-of leaves the link out (DEC-016 point 2). What the sketch serves, its question and
its kind stay those of its first request. Every view of the version redrawn stays unchanged, but for
the elements --change and --afresh name, and those that may stand in no new version. A change starts
from views of that version, or kept ones, retired or not. Where the sketch needs a look, the person
says of each reason, by its name, whether the drawing changes for it or still holds. The style stays
that version's, unless --new-style. It starts no sketcher.

Refused, with nothing written: for a sketch the location does not hold or one set aside, a version
that is not its latest, an element retired or not held, a note or a frame, brought or new, naming an
element the request does not bring, a frame of a sketch that is no storyboard, an element to change
with no words or no view that shows it, one each kept view of which is retired and of which the
request says nothing, a reason left unanswered, answered both ways or not there, one said to hold
that no new version may show, one said to change the drawing for what nothing is asked of, a field
picture of another product, one no record holds or one removed, --new-style where the style did not
change, --shows where the sketch says it already, and what `sketch request new` refuses of a real
thing, one brought along among them, of a review, and of what an element takes after. The person's
word: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Iterator, Mapping, Sequence
from datetime import date, datetime
from typing import Any

from _lib.application import running
from _lib.common import ids
from _lib.common.writes import Refused
from _lib.records import acting, kinds, recording
from _lib.records.acting import Context
from _lib.records.recording import Acted
from _lib.records.shaping.shaping_writes import quoted
from _lib.sketches import sketch_style, sketch_versions, sketches
from _lib.sketches.brings import (
    sketch_brings_flags,
    sketch_brings_lines,
    sketch_brings_settling,
    sketch_brings_writes,
)
from _lib.sketches.brings.sketch_brings import Brings
from _lib.sketches.kept_views import kept_views
from _lib.sketches.real_words import real_word_lines, real_word_settling
from _lib.sketches.real_words.real_word import OfElement
from _lib.sketches.requests import (
    sketch_anew_writes,
    sketch_element_words,
    sketch_field_pictures,
    sketch_frame_words,
    sketch_real_writes,
    sketch_redraw_writes,
    sketch_request_asking,
    sketch_request_writes,
)
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.requests.sketch_redraw_writes import ANSWERS
from _lib.sketches.reviews import sketch_review_writes


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product sketch request redraw",
        description="Write a request to draw a sketch again as its next version, on your yes to "
        "its words. It brings the sketch's annotations and behaviour notes, and what was said of a "
        "storyboard's frames, and starts no sketcher. Asked at a terminal, needed off one.",
        epilog="Example: pkit product sketch request redraw bike-repair--sk-001-booking-screen "
        "--version 1 --slug soonest-slot-first --asks 'Show the soonest slot first' --change "
        "bike-repair--el-007-slot-picker 'The soonest slot on top' vw-001-el-007-a --changes-for "
        "el-007:words",
    )
    made.add_argument("id", help="The sketch's id, such as `bike-repair--sk-001-booking-screen`.")
    made.add_argument(
        "--version",
        required=True,
        type=int,
        metavar="NUMBER",
        help="The version you looked at, which must be its latest, such as `1`.",
    )
    sketch_request_asking.slug_flag(made)
    kinds.REDRAW.add_flags(made, required=True)
    made.add_argument(
        f"--{kinds.DRAWS.flag}",
        nargs="+",
        metavar="ID",
        help="Every element to draw, by its id, where that differs from the request before it.",
    )
    sketch_request_asking.anew_flags(made, "of that version or kept")
    sketch_request_asking.mark_flags(made)
    made.add_argument(
        "--drop-annotation",
        nargs="+",
        type=int,
        default=[],
        metavar="NUMBER",
        help="Each annotation of the sketch to leave out, by its number.",
    )
    sketch_frame_words.flag(made)
    sketch_frame_words.drop_flag(made)
    sketch_request_asking.field_picture_flag(made)
    made.add_argument(
        sketch_field_pictures.DROP_FLAG,
        nargs="+",
        default=[],
        metavar="PICTURE",
        help="Each field picture the request before this one named to leave out, by its id.",
    )
    sketch_real_writes.flags(made, again=True)
    real_word_settling.flags(made, again=True)
    sketch_brings_flags.flags(made, again=True)
    for answer, says in (
        (requests.CHANGES, "the drawing changes for"),
        (requests.HOLDS, "the drawing still holds for"),
    ):
        made.add_argument(
            f"--{ANSWERS[answer]}",
            dest=answer,
            nargs="+",
            default=[],
            metavar="REASON",
            help=f"Each reason the sketch needs a look that {says}, by its name, such as "
            "`el-004:words`. `pkit product show` names them.",
        )
    made.add_argument(
        "--new-style",
        action="store_true",
        help="Draw it in the product's style as that now stands, not in the style it had.",
    )
    sketch_review_writes.flags(made)
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> int | None:
    slug = sketch_request_asking.slug(args.slug)
    sketch_review_writes.refuse_again_alone(args)
    if args.judge or args.findings:
        with recording.acting_on(ctx.root, args.id, ids.SKETCH_NAMESPACE) as acted:
            version = sketch_redraw_writes.version_to_redraw(
                acted.id, acted.record.data, args.version
            )
            _is_restyled(ctx, args, acted, version)
            content = _content(ctx, args, acted, version)
            real = _real(ctx, args, acted, version, content)
            if args.judge:  # What refuses the request does so before a judging that costs.
                _brings(ctx, args, acted, version, content)
        waits_as = sketch_review_writes.waits_as(slug, acted.id)
        words = sketch_element_words.of_research(real)
        if args.findings:
            return sketch_review_writes.tell(
                ctx, acted.held, acted.product, content, waits_as, words
            )
        for line in real_word_lines.asked(real):
            ctx.say(line)
        return sketch_review_writes.judge(
            ctx,
            acted.held,
            acted.product,
            content,
            waits_as,
            words,
            decided=args.person_decided,
            again=args.again,
        )
    with recording.acting_on(ctx.root, args.id, ids.SKETCH_NAMESPACE) as acted:
        version = sketch_redraw_writes.version_to_redraw(acted.id, acted.record.data, args.version)
        restyled = _is_restyled(ctx, args, acted, version)
        content = _content(ctx, args, acted, version)
        brings = _brings(ctx, args, acted, version, content)
        real = _real(ctx, args, acted, version, content)
        words = sketch_element_words.of_research(real)
        waits_as = sketch_review_writes.waits_as(slug, acted.id)
        review = sketch_review_writes.taken(
            ctx, acted.held, acted.product, content, waits_as, words, args.despite
        )
        wrote = sketch_style.started(acted.files, acted.product)
        written = sketch_request_writes.put_open(
            ctx, acted.files, acted.held, acted.product, slug, content
        )
        written = sketch_brings_writes.put(acted.files, acted.held, written, brings, real)
        sketch_review_writes.put(acted.files, written, review)
        warned = sketch_real_writes.warning(ctx.root, acted.held, acted.product, written.data)
        waits = sketch_brings_writes.waits(ctx.root, acted.held, acted.product, written, brings)
        acting.act(
            ctx,
            acted.files,
            f"Wrote the sketch request `{written.data['id']}`, open: `{written.rel}`. No sketcher "
            f"is started on it yet.{sketch_brings_writes.beside(written)}"
            + (f" Wrote {wrote}." if wrote else "")
            + warned,
            question=_question(
                ctx,
                acted,
                written.data,
                args,
                beside=[
                    *(review.asked if review is not None else []),
                    *real_word_lines.asked(real),
                    *sketch_brings_lines.asked(brings),
                ],
                restyled=restyled,
            )
            + (f" It writes {wrote}, too." if wrote else "")
            + warned,
            decided=args.person_decided,
        )
        for line in waits:
            ctx.say(line)
    return None


def _brings(
    ctx: Context,
    args: argparse.Namespace,
    acted: Acted,
    version: Mapping[str, Any],
    content: Mapping[str, Any],
) -> Brings:
    """What the request `content` brings of what its elements take after, over what the request the
    `version` was drawn for brought."""
    before = sketches.request_of(acted.held, version)
    return sketch_brings_settling.settled(
        ctx.root, acted.held, acted.product, content, args, before
    )


def _real(
    ctx: Context,
    args: argparse.Namespace,
    acted: Acted,
    version: Mapping[str, Any],
    content: Mapping[str, Any],
) -> tuple[OfElement, ...]:
    """What the request `content` brings of each real thing it shows, over what the request the
    `version` was drawn for brought."""
    before = sketches.request_of(acted.held, version)
    return real_word_settling.settled(ctx.root, acted.held, acted.product, content, args, before)


def _is_restyled(
    ctx: Context, args: argparse.Namespace, acted: Acted, version: Mapping[str, Any]
) -> bool:
    """Whether the product's style changed since the `version` was drawn, the product given one
    where it has none. Raises Refused where `args` asks for the new style and it did not."""
    style = sketch_style.ensured(ctx, acted.files, acted.product).fingerprint()
    restyled = style != version.get(requests.STYLE)
    if args.new_style and not restyled:
        raise Refused(
            "the product's style is the one the sketch was drawn in: leave `--new-style` out"
        )
    return restyled


def _content(
    ctx: Context, args: argparse.Namespace, acted: Acted, version: Mapping[str, Any]
) -> dict[str, Any]:
    """What the request holds, from what `args` gives and the `version` it redraws."""
    held, product, sketch = acted.held, acted.product, acted.record.data
    before = sketches.request_of(held, version)
    drawn = kinds.DRAWS.given(args) or kinds.DRAWS.ids(before.data if before is not None else {})
    content: dict[str, Any] = {
        **requests.REDRAWS.content({ids.SKETCH_NAMESPACE: [acted.id]}),
        requests.VERSION: args.version,
        **kinds.REDRAW.given(args),
        **sketch_request_writes.drawing(held, product, drawn),
    }
    brought = requests.brought(held, product, content)
    known = sketch_anew_writes.Known(kept_views.of_product(held, product), version)
    given = kinds.AFRESH.given(args) or []
    content |= sketch_anew_writes.how_drawn(held, product, known, args.change, given, brought)
    added = [each for each in kinds.DRAWS.ids(content) if not known.placed(each)]
    sketch_anew_writes.has_a_view(held, product, added, content)
    answers = {answer: getattr(args, answer) for answer in ANSWERS}
    looks = sketch_redraw_writes.looks(held, product, sketch, answers, content)
    content |= {requests.LOOKS: looks} if looks else {}
    content[requests.NEW_STYLE] = args.new_style
    annotated = sketch_redraw_writes.annotations(
        held, product, sketch, args.drop_annotation, args.annotation
    )
    content |= {requests.ANNOTATIONS: annotated} if annotated else {}
    noted = sketch_redraw_writes.notes(held, product, sketch, args.note, brought)
    content |= {requests.NOTES: noted} if noted else {}
    purpose = sketch_versions.purpose_of(held, sketch)
    content |= sketch_frame_words.content(
        held,
        product,
        args.frame,
        brought,
        storyboard=purpose.get(requests.KIND) == requests.STORYBOARD,
        before=requests.frames(before.data) if before is not None else (),
        dropped=args.drop_frame,
    )
    content |= sketch_real_writes.content(
        ctx.root,
        held,
        product,
        args.shows,
        args.real,
        brought,
        before.data if before is not None else None,
        args.drop_real,
    )
    return content | sketch_field_pictures.content(
        held,
        product,
        args.field_picture,
        requests.field_pictures(before.data) if before is not None else (),
        args.drop_field_picture,
    )


def _question(
    ctx: Context,
    acted: Acted,
    data: Mapping[str, Any],
    args: argparse.Namespace,
    *,
    beside: Sequence[str],
    restyled: bool,
) -> str:
    """The question that takes the person's yes to the request's words, with what is said of its
    review and of what its elements take after, `beside`."""
    before = sketches.request_of(acted.held, sketches.latest(acted.record.data))
    notes = [
        *sketch_versions.standing_notes(acted.held, acted.record.data),
        *requests.notes(data),
    ]
    parts = [
        *sketch_real_writes.asked(ctx.root, acted.held, acted.product, data),
        *sketch_real_writes.no_longer_real(
            acted.held, acted.product, before.data if before is not None else {}, data
        ),
        *beside,
        sketch_request_asking.drawing(acted.held, acted.product, data),
        *sketch_request_asking.in_others_words(acted.held, acted.product, data),
        *sketch_request_asking.drawn_anew(data),
        "every other view of that version unchanged",
        *_answers(data),
        *sketch_request_asking.annotated(requests.annotations(data)),
        *(f"annotation {each} dropped" for each in args.drop_annotation),
        *sketch_request_asking.noted(notes),
        *sketch_frame_words.asked(data),
        *(f"nothing said of frame {each} any longer" for each in args.drop_frame),
        *sketch_field_pictures.asked(ctx.root, acted.held, data),
        *(f"field picture `{each}` dropped" for each in args.drop_field_picture),
        *_style(data, restyled=restyled),
    ]
    cited = ids.version_cited(acted.id, data[requests.VERSION])
    return (
        f"Write the sketch request `{data['id']}`, to draw `{cited}` again as its next version and "
        f"change {quoted(data[requests.ASKS])}: {'; '.join(parts)}?"
    )


def _answers(data: Mapping[str, Any]) -> Iterator[str]:
    said = {
        requests.CHANGES: "the drawing changes for",
        requests.HOLDS: "the drawing still holds for",
    }
    for each in requests.looks(data):
        yield (
            f"{said[each[requests.ANSWER]]} "
            f"`{requests.reason_name(each[requests.OF], requests.about(each))}`"
        )


def _style(data: Mapping[str, Any], *, restyled: bool) -> Iterator[str]:
    """What is said of the style, where the product's changed since that version."""
    if data[requests.NEW_STYLE]:
        yield "in the product's style as it now stands"
    elif restyled:
        yield "in the style it had, though the product's changed since"


def main() -> int:
    return running.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
