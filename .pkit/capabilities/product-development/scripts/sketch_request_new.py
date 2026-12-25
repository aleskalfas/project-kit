#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
# ]
# ///
"""product-development capability — sketch request new, `pkit product sketch request new <product>
--slug --kind sketch|storyboard --serves <id> --question --elements <id>... [--annotation <text>]...
[--note <text> <element>...]... [--sketch-slug] [--person-decided]`: write a request for a new
sketch or storyboard of a product on the person's yes (DEC-007 point 5): the elements to draw, each
bringing all it contains, what the sketch serves, the one question it answers, and the annotations
and behaviour notes asked for, each numbered within the request, with who gave them and the moment.
Its id is the product's, `rq`, the next number never given within the product and the slug,
`<product>--rq-<NNN>-<slug>`, written to the product's folder. The sketch takes a slug of its own
through `--sketch-slug`, the request's where it is left out. A product with no style file yet gets
one with it, how its sketches look, a copy of the one the capability ships, with its reference
drawing (point 6). Nothing draws from a request yet. Refused for a product the location does not
hold, a slug of another form, a shaping point, a variation or an element of another product, an
element retired or not held, and a note naming no element or one the request does not bring. The
person's word: asked at a terminal, needed off one."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Mapping
from datetime import date, datetime
from typing import Any

from _lib import (
    acting,
    elements,
    ids,
    kinds,
    layout,
    numbering,
    recording,
    shaping,
    shaping_writes,
    sketch_request_writes,
    sketch_style,
    writes,
)
from _lib import sketch_requests as requests
from _lib.acting import Context
from _lib.model import Holdings
from _lib.shaping_writes import quoted
from _lib.writes import Refused


def parser() -> argparse.ArgumentParser:
    made = argparse.ArgumentParser(
        prog="pkit product sketch request new",
        description="Write a request for a new sketch or storyboard of a product, on your yes to "
        "its words. Nothing draws from a request yet. Asked at a terminal, needed off one.",
        epilog="Example: pkit product sketch request new bike-repair --slug booking-screen --kind "
        "sketch --serves bike-repair --question 'How does the rider choose a slot?' --elements "
        "bike-repair--el-006-booking-screen",
    )
    made.add_argument("product", help="The product's id, such as `bike-repair`.")
    made.add_argument(
        "--slug",
        required=True,
        help="The slug that names the request in its id, lower-case words joined by single "
        "hyphens, such as `booking-screen`.",
    )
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
    made.add_argument(
        "--annotation",
        action="append",
        default=[],
        metavar="TEXT",
        help="A mark that explains the drawing and shows no element, in your words, such as an "
        "arrow along the van's route; give it once for each.",
    )
    made.add_argument(
        f"--{kinds.INVOLVES.flag}",
        action="append",
        nargs="+",
        default=[],
        metavar=("TEXT", "ELEMENT"),
        help=kinds.INVOLVES.asks,
    )
    acting.person_decided(made)
    return made


def run(args: argparse.Namespace, ctx: Context) -> None:
    product = str(args.product)
    slug = _slug(args.slug)
    sketch_slug = _slug(args.sketch_slug) if args.sketch_slug is not None else slug
    fields = kinds.SKETCH_REQUEST.given(args)
    asked = sketch_request_writes.annotations(args.annotation)
    with numbering.locked(ctx.root):
        files = writes.Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        recording.product_held(held, product)
        content: dict[str, Any] = {
            requests.KIND: args.kind,
            requests.SKETCH_SLUG: sketch_slug,
            requests.SERVES: sketch_request_writes.serving(held, product, str(args.serves)),
            requests.QUESTION: fields[requests.QUESTION],
            **sketch_request_writes.drawing(held, product, kinds.DRAWS.given(args) or []),
        }
        brought = requests.brought(held, product, content)
        noted = sketch_request_writes.notes(held, product, args.note, brought)
        number = numbering.give(files, held, ids.numbering_of(product, ids.SKETCH_REQUEST_KIND))
        request_id = ids.slugged_id(product, ids.SKETCH_REQUEST_KIND, number, slug)
        data = {
            "pkit_schema": layout.SKETCH_REQUEST,
            "schema_version": 1,
            "id": request_id,
            **content,
            **({requests.ANNOTATIONS: asked} if asked else {}),
            **({requests.NOTES: noted} if noted else {}),
            shaping.STATES: [shaping_writes.stamped(ctx, {shaping.STATE: requests.OPEN})],
        }
        rel = layout.product_record_path(files.location, product, request_id)
        files.put_new(rel, data)
        sketch_style.ensured(ctx, files, product)
        wrote = sketch_style.started(files, product)
        acting.act(
            ctx,
            files,
            f"Wrote the sketch request `{request_id}`, open: `{rel}`. Nothing draws from it yet."
            + (f" Wrote {wrote}." if wrote else ""),
            question=_question(held, product, data)
            + (f" It writes {wrote}, too." if wrote else ""),
            decided=args.person_decided,
        )


def _slug(given: str) -> str:
    """`given`, where it is a slug. Raises Refused for one of another form."""
    if not ids.is_segment(given):
        raise Refused(
            f"`{given}` is no slug: lower-case words of letters and digits, the first beginning "
            f"with a letter, joined by single hyphens, such as `booking-screen`"
        )
    return given


def _question(held: Holdings, product: str, data: dict[str, Any]) -> str:
    """The question that takes the person's yes to the request's words."""
    drawn = kinds.DRAWS.ids(data)
    contained = [
        f"`{element_id}`{' (retired)' if elements.is_retired(record.data) else ''}"
        for element_id, record in requests.brought(held, product, data).items()
        if element_id not in drawn
    ]
    asked = [f"annotation {_numbered(each)}" for each in requests.annotations(data)]
    noted = [
        f"behaviour note {_numbered(each)}{kinds.INVOLVES.clause(each)}"
        for each in requests.notes(data)
    ]
    bringing = f", and what they contain, {', '.join(contained)}" if contained else ""
    parts = [
        f"drawing {kinds.DRAWS.said(data)}{bringing}",
        *(asked or ["no annotation"]),
        *(noted or ["no behaviour note"]),
    ]
    return (
        f"Write the sketch request `{data['id']}`, for a {data[requests.KIND]} to be named "
        f"`{data[requests.SKETCH_SLUG]}`, serving `{requests.served(data)}` and answering "
        f"{quoted(data[requests.QUESTION])}: {'; '.join(parts)}?"
    )


def _numbered(entry: Mapping[str, Any]) -> str:
    return f"{entry[requests.NUMBER]}, {quoted(entry[requests.WORDS])}"


def main() -> int:
    return acting.main(parser(), run, date.today(), datetime.now().astimezone())


if __name__ == "__main__":
    sys.exit(main())
