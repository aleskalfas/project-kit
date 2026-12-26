"""What the commands that write a sketch request ask of the person alike (product-development
DEC-007 point 5): the flags for its slug, its annotations and its behaviour notes, and the parts of
the question that takes their yes, the elements it draws with those they bring, each annotation and
each note in their words."""

from __future__ import annotations

import argparse
from collections.abc import Iterable, Mapping
from typing import Any

from _lib import elements, ids, kinds
from _lib import sketch_requests as requests
from _lib.model import Holdings
from _lib.shaping_writes import quoted
from _lib.writes import Refused


def slug_flag(parser: argparse.ArgumentParser) -> None:
    """Add the flag that gives the request's slug."""
    parser.add_argument(
        "--slug",
        required=True,
        help="The slug that names the request in its id, lower-case words joined by single "
        "hyphens, such as `booking-screen`.",
    )


def mark_flags(parser: argparse.ArgumentParser) -> None:
    """Add the flags that give annotations and behaviour notes."""
    parser.add_argument(
        "--annotation",
        action="append",
        default=[],
        metavar="TEXT",
        help="A mark that explains the drawing and shows no element, in your words, such as an "
        "arrow along the van's route; give it once for each.",
    )
    parser.add_argument(
        f"--{kinds.INVOLVES.flag}",
        action="append",
        nargs="+",
        default=[],
        metavar=("TEXT", "ELEMENT"),
        help=kinds.INVOLVES.asks,
    )


def slug(given: str) -> str:
    """`given`, where it is a slug. Raises Refused for one of another form."""
    if not ids.is_segment(given):
        raise Refused(
            f"`{given}` is no slug: lower-case words of letters and digits, the first beginning "
            f"with a letter, joined by single hyphens, such as `booking-screen`"
        )
    return given


def about(data: Mapping[str, Any]) -> str:
    """What the request `data` is about, as a question names it: the question its sketch answers,
    or what it asks to change of the sketch it draws again."""
    return quoted(data.get(requests.ASKS) or data.get(requests.QUESTION, ""))


def drawing(held: Holdings, product: str, data: Mapping[str, Any]) -> str:
    """The elements the request `data` draws, and those they bring, as a question lists them."""
    drawn = kinds.DRAWS.ids(data)
    contained = [
        f"`{element_id}`{' (retired)' if elements.is_retired(record.data) else ''}"
        for element_id, record in requests.brought(held, product, data).items()
        if element_id not in drawn
    ]
    bringing = f", and what they contain, {', '.join(contained)}" if contained else ""
    return f"drawing {kinds.DRAWS.said(data)}{bringing}"


def annotated(entries: Iterable[Mapping[str, Any]]) -> list[str]:
    """Each annotation of `entries`, as a question lists it; that there is none, where so."""
    return [f"annotation {_numbered(each)}" for each in entries] or ["no annotation"]


def noted(entries: Iterable[Mapping[str, Any]]) -> list[str]:
    """Each behaviour note of `entries`, as a question lists it; that there is none, where so."""
    return [
        f"behaviour note {_numbered(each)}{kinds.INVOLVES.clause(each)}" for each in entries
    ] or ["no behaviour note"]


def _numbered(entry: Mapping[str, Any]) -> str:
    return f"{entry[requests.NUMBER]}, {quoted(entry[requests.WORDS])}"
