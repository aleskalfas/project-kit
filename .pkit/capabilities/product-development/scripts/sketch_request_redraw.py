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
<text> <element>...]... [--changes-for <reason>...] [--still-holds <reason>...] [--new-style]
[--person-decided]`: write a request to draw a sketch again as its next version, on the person's yes
(DEC-007 point 5; DEC-008 point 4). It draws the elements of the request before it unless --elements
names others, brings that request's annotations and every behaviour note of the sketch not set
aside, each under its number, and gives each one added a number no request of the sketch used. What
the sketch serves, its question and its kind stay those of its first request. Every view of the
version redrawn stays unchanged, but for the elements --change and --afresh name. Where the sketch
needs a look, the person says of each reason, by its name, whether the drawing changes for it or
still holds. The style stays that version's, unless --new-style. It starts no sketcher.

Refused, with nothing written: for a sketch the location does not hold or one set aside, a version
that is not its latest, an element retired or not held, a note, brought or new, naming an element
the request does not bring, an element to change with no words or no view of that version that shows
it, a reason left unanswered, answered both ways or not there, one said to hold that no new version
may show, one said to change the drawing for words of an element nothing is asked of, and
--new-style where the style did not change. The person's word: asked at a terminal, needed off
one."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Iterator, Mapping
from datetime import date, datetime
from typing import Any

from _lib import (
    acting,
    ids,
    kinds,
    recording,
    sketch_redraw_writes,
    sketch_request_asking,
    sketch_request_writes,
    sketch_style,
    sketch_versions,
    sketches,
)
from _lib import sketch_requests as requests
from _lib.acting import Context
from _lib.reading import as_list
from _lib.recording import Acted
from _lib.shaping_writes import quoted
from _lib.sketch_redraw_writes import ANSWERS
from _lib.writes import Refused


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product sketch request redraw",
        description="Write a request to draw a sketch again as its next version, on your yes to "
        "its words. It brings the sketch's annotations and behaviour notes, and starts no "
        "sketcher. Asked at a terminal, needed off one.",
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
    made.add_argument(
        "--change",
        action="append",
        nargs="+",
        default=[],
        metavar=("ELEMENT", "TEXT"),
        help="An element whose drawing changes, by its id, then what changes, in your words, then "
        "the code of each view of that version to start from, one at least, such as "
        "`vw-001-el-004-a`; give it once for each element.",
    )
    made.add_argument(f"--{kinds.AFRESH.flag}", nargs="+", metavar="ID", help=kinds.AFRESH.asks)
    sketch_request_asking.mark_flags(made)
    made.add_argument(
        "--drop-annotation",
        nargs="+",
        type=int,
        default=[],
        metavar="NUMBER",
        help="Each annotation of the sketch to leave out, by its number.",
    )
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
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    slug = sketch_request_asking.slug(args.slug)
    with recording.acting_on(ctx.root, args.id, ids.SKETCH_NAMESPACE) as acted:
        version = sketch_redraw_writes.version_to_redraw(acted.id, acted.record.data, args.version)
        style = sketch_style.ensured(ctx, acted.files, acted.product).fingerprint()
        restyled = style != version.get(requests.STYLE)
        if args.new_style and not restyled:
            raise Refused(
                "the product's style is the one the sketch was drawn in: leave `--new-style` out"
            )
        content = _content(args, acted, version)
        wrote = sketch_style.started(acted.files, acted.product)
        written = sketch_request_writes.put_open(
            ctx, acted.files, acted.held, acted.product, slug, content
        )
        acting.act(
            ctx,
            acted.files,
            f"Wrote the sketch request `{written.data['id']}`, open: `{written.rel}`. No sketcher "
            f"is started on it yet." + (f" Wrote {wrote}." if wrote else ""),
            question=_question(acted, written.data, args.drop_annotation, restyled=restyled)
            + (f" It writes {wrote}, too." if wrote else ""),
            decided=args.person_decided,
        )


def _content(args: argparse.Namespace, acted: Acted, version: Mapping[str, Any]) -> dict[str, Any]:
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
    changed = sketch_redraw_writes.changed(held, product, version, args.change, brought)
    content |= {requests.CHANGED: changed} if changed else {}
    given = kinds.AFRESH.given(args) or []
    content |= sketch_redraw_writes.afresh(held, product, given, changed, brought)
    answers = {answer: getattr(args, answer) for answer in ANSWERS}
    looks = sketch_redraw_writes.looks(held, product, sketch, answers, content)
    content |= {requests.LOOKS: looks} if looks else {}
    content[requests.NEW_STYLE] = args.new_style
    annotated = sketch_redraw_writes.annotations(
        held, product, sketch, args.drop_annotation, args.annotation
    )
    content |= {requests.ANNOTATIONS: annotated} if annotated else {}
    noted = sketch_redraw_writes.notes(held, product, sketch, args.note, brought)
    return content | ({requests.NOTES: noted} if noted else {})


def _question(acted: Acted, data: Mapping[str, Any], dropped: list[int], *, restyled: bool) -> str:
    """The question that takes the person's yes to the request's words."""
    notes = [
        *sketch_versions.standing_notes(acted.held, acted.record.data),
        *requests.notes(data),
    ]
    parts = [
        sketch_request_asking.drawing(acted.held, acted.product, data),
        *_drawn_anew(data),
        *_answers(data),
        *sketch_request_asking.annotated(requests.annotations(data)),
        *(f"annotation {each} dropped" for each in dropped),
        *sketch_request_asking.noted(notes),
        *_style(data, restyled=restyled),
    ]
    cited = ids.version_cited(acted.id, data[requests.VERSION])
    return (
        f"Write the sketch request `{data['id']}`, to draw `{cited}` again as its next version and "
        f"change {quoted(data[requests.ASKS])}: {'; '.join(parts)}?"
    )


def _drawn_anew(data: Mapping[str, Any]) -> Iterator[str]:
    for one in requests.changed(data):
        views = ", ".join(f"`{each}`" for each in as_list(one[requests.FROM]))
        named = requests.CHANGES_ONE.said(one)
        yield f"{named} changed from {views}, {quoted(one[requests.WORDS])}"
    if kinds.AFRESH.ids(data):
        yield f"drawing {kinds.AFRESH.said(data)} afresh"
    yield "every other view of that version unchanged"


def _answers(data: Mapping[str, Any]) -> Iterator[str]:
    said = {
        requests.CHANGES: "the drawing changes for",
        requests.HOLDS: "the drawing still holds for",
    }
    for each in requests.looks(data):
        yield (
            f"{said[each[requests.ANSWER]]} "
            f"`{requests.reason_name(each[requests.OF], each.get(requests.NUMBER))}`"
        )


def _style(data: Mapping[str, Any], *, restyled: bool) -> Iterator[str]:
    """What is said of the style, where the product's changed since that version."""
    if data[requests.NEW_STYLE]:
        yield "in the product's style as it now stands"
    elif restyled:
        yield "in the style it had, though the product's changed since"


def main() -> int:
    return acting.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
