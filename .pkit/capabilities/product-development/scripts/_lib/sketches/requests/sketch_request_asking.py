"""What the commands that write a sketch request ask of the person alike (product-development
DEC-007 point 5; DEC-008 point 4): the flags for its slug, its annotations, its behaviour notes and
its field pictures (DEC-010 point 9), and for the elements to be changed or drawn afresh, and the
parts of the question that takes their yes, the elements it draws with those they bring, those drawn
anew, each annotation and each note in their words."""

from __future__ import annotations

import argparse
from collections.abc import Iterable, Iterator, Mapping
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.reading import as_list
from _lib.common.writes import Refused
from _lib.records import kinds
from _lib.records.elements import elements, taken_over
from _lib.records.shaping.shaping_writes import quoted
from _lib.sketches.requests import sketch_element_words, sketch_field_pictures
from _lib.sketches.requests import sketch_requests as requests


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


def field_picture_flag(parser: argparse.ArgumentParser) -> None:
    """Add the flag that gives field pictures."""
    parser.add_argument(
        sketch_field_pictures.FLAG,
        action="append",
        nargs=2,
        default=[],
        metavar=("PICTURE", "TEXT"),
        help="A field picture for the sketcher to see, by its id, the report's and its code there, "
        "then what to take from it, in your words, such as the lever and where the hand sits; give "
        "it once for each. The sketcher sees no other.",
    )


def anew_flags(parser: argparse.ArgumentParser, views: str) -> None:
    """Add the flags that give the elements to be changed, each from some of `views`, and those to
    be drawn afresh."""
    parser.add_argument(
        "--change",
        action="append",
        nargs="+",
        default=[],
        metavar=("ELEMENT", "TEXT"),
        help="An element whose drawing changes, by its id, then what changes, in your words, then "
        f"the code of each view to start from, one at least, {views}, such as `vw-001-el-004-a`; "
        "give it once for each element.",
    )
    parser.add_argument(f"--{kinds.AFRESH.flag}", nargs="+", metavar="ID", help=kinds.AFRESH.asks)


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
    taken = taken_over.parts_taken(held, product, drawn)
    contained = [
        f"`{element_id}`{' (retired)' if elements.is_retired(record.data) else ''}"
        for element_id, record in requests.brought(held, product, data).items()
        if element_id not in drawn and element_id not in taken
    ]
    bringing = f", and what they contain, {', '.join(contained)}" if contained else ""
    return f"drawing {kinds.DRAWS.said(data)}{bringing}"


def in_others_words(held: Holdings, product: str, data: Mapping[str, Any]) -> Iterator[str]:
    """What the elements the request `data` brings have from others, as a question lists it: each
    part a kind takes over from the element it is a kind of, each of its words that are that one's,
    and what acts on what, where both are brought (DEC-020 point 5; DEC-021 point 4)."""
    for part, whose in taken_over.parts_taken(held, product, kinds.DRAWS.ids(data)).items():
        yield f"`{part}` too, taken over from `{whose}`"
    present = elements.ids_by_number(held, product)
    for element_id, record in requests.brought(held, product, data).items():
        for each in sketch_element_words.of(held, data, record.data).said:
            whose = f", in the words of `{present.get(each.whose)}`" if each.whose else ""
            if whose or each.part == sketch_element_words.ACTS:
                yield f"`{element_id}`{whose}: {quoted(each.words)}"


def drawn_anew(data: Mapping[str, Any]) -> Iterator[str]:
    """Each element the request `data` asks to be changed or drawn afresh, as a question lists
    it."""
    for one in requests.changed(data):
        views = ", ".join(f"`{each}`" for each in as_list(one[requests.FROM]))
        named = requests.CHANGES_ONE.said(one)
        yield f"{named} changed from {views}, {quoted(one[requests.WORDS])}"
    if kinds.AFRESH.ids(data):
        yield f"drawing {kinds.AFRESH.said(data)} afresh"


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
