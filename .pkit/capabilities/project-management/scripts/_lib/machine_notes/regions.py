"""The regions of an issue's or a pull request's body: a kind's lines between its
opening marker and its closing one.

The provenance footer ends what a region may use: nothing is written after it, and
nothing there is read as a region, so the footer's seam may cut from its first line to
the body's end ([pkit:ADR-119] point 4). The footer itself is no region of this module.
"""

from __future__ import annotations

from .notes import Stamp
from .parser import parse
from .spellings import FORMS

_PROVENANCE = "provenance"
_CLOSING = "end"
#: The kinds that are regions: each has a form that closes it.
_KINDS = {form.kind for form in FORMS if form.name == _CLOSING} - {_PROVENANCE}


def footer_line(body: str) -> int | None:
    """The index of the line the provenance footer of ``body`` starts at, or None. Its
    seam cuts at the first of its markers alone on a line, in a code fence too."""
    notes = (note for note in parse(body) if note.kind == _PROVENANCE and note.place.alone)
    return next((note.place.line for note in notes if isinstance(note, Stamp)), None)


def find_region(body: str, kind: str) -> str | None:
    """The first region of ``kind`` in ``body``, its markers' lines included, or None."""
    spans = _spans(body, kind)
    if not spans:
        return None
    first, last = spans[0]
    return "".join(body.splitlines(keepends=True)[first : last + 1]).rstrip("\r\n")


def replace_region(body: str, kind: str, region: str) -> str:
    """``body`` with ``region`` as its one region of ``kind``: where the first stood, or
    below the rest and above the footer where it held none. Raises ``ValueError`` where
    ``region`` is no whole region of ``kind``, since no later read would find it."""
    region = region.strip()
    if find_region(region, kind) != region:
        raise ValueError(f"the text is no one region of the kind {kind!r}")
    spans = _spans(body, kind)
    if not spans:
        lines = body.splitlines(keepends=True)
        footer = footer_line(body)
        below = "" if footer is None else "".join(lines[footer:])
        return _closed_up(_closed_up("".join(lines[:footer]), region), below)
    first, last = spans[0]
    for span in reversed(spans[1:]):
        body = _without(body, span)
    lines = body.splitlines(keepends=True)
    ending = lines[last][len(lines[last].rstrip("\r\n")) :]
    return "".join([*lines[:first], region, ending, *lines[last + 1 :]])


def strip_region(body: str, kind: str) -> str:
    """``body`` without its regions of ``kind``, the blank lines around each closed up."""
    for span in reversed(_spans(body, kind)):
        body = _without(body, span)
    return body


def _spans(body: str, kind: str) -> list[tuple[int, int]]:
    """The first and the last line of each region of ``kind`` above the footer. A closing
    marker ends the nearest opening one before it, so an opening one that was never
    closed takes no words of a person's into a region."""
    if kind not in _KINDS:
        raise ValueError(f"no region is of the kind {kind!r}")
    footer = footer_line(body)
    spans: list[tuple[int, int]] = []
    opened: int | None = None
    for note in parse(body):
        if footer is not None and note.place.line >= footer:
            break
        if note.kind != kind or not isinstance(note, Stamp):
            continue
        if not note.place.alone or note.place.fenced:
            continue
        if note.form != _CLOSING:
            opened = note.place.line
        elif opened is not None:
            spans.append((opened, note.place.line))
            opened = None
    return spans


def _without(body: str, span: tuple[int, int]) -> str:
    lines = body.splitlines(keepends=True)
    return _closed_up("".join(lines[: span[0]]), "".join(lines[span[1] + 1 :]))


def _closed_up(above: str, below: str) -> str:
    """``above`` and ``below`` with one blank line between them, where both hold any."""
    above, below = above.rstrip("\r\n"), below.lstrip("\r\n")
    if above and below:
        return f"{above}\n\n{below}"
    return f"{above}\n" if above else below
