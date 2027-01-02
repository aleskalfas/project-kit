"""The parser: every note in a text, read or named as unreadable."""

from __future__ import annotations

import re
from collections.abc import Iterator

from .lines import Line, read_lines
from .notes import Cause, Note, Place, Stamp, Unreadable
from .spellings import COMMENT_MARKER, FORMS, Form, Reading, comment_marker, made_out

_SEGMENT = r"[a-z0-9]+(?:-[a-z0-9]+)*"
#: What opens a note: a hidden line's name, or that of a label's mark.
_OPENING = re.compile(
    rf"<!--\s*(?P<hidden>pkit[-:]{_SEGMENT}(?::{_SEGMENT})*)|\((?P<mark>pkit:{_SEGMENT})="
)
_BY_OPENING = {form.opens: form for form in FORMS}
_COMMENT_FORM = Form(COMMENT_MARKER, "marker", "", comment_marker)


def parse(text: str) -> tuple[Note, ...]:
    """Every note in ``text``, in order, wherever it stands: each says whether it
    is alone on its line and whether a code fence holds it, and the caller keeps
    the places its own reading counts.

    A hidden line that names no kind of the registry's is no note, and is left
    out, such as a marker another capability keeps in its own files.
    """
    if "pkit" not in text:
        return ()
    return tuple(note for line in read_lines(text) for note in _notes_on(line))


def _notes_on(line: Line) -> Iterator[Note]:
    whole = line.text.strip()
    at = 0
    while (opening := _OPENING.search(whole, at)) is not None:
        form = _form_of(opening["hidden"] or opening["mark"])
        # Some rules take a line whole, whatever closes it, so a note that opens
        # its line is read so first.
        reading = form.rules(whole) if opening.start() == 0 else None
        if reading is not None:
            yield _note(form, Place(line.index, True, line.fenced), whole, reading)
            return
        closing = "-->" if opening["hidden"] else ")"
        end = whole.find(closing, opening.end())
        stop = len(whole) if end < 0 else end + len(closing)
        text = whole[opening.start() : stop]
        reading = form.rules(text)
        if reading is not None or form is not _COMMENT_FORM:
            yield _note(form, Place(line.index, text == whole, line.fenced), text, reading)
        at = stop


def _form_of(opens: str) -> Form:
    """The form ``opens`` names, or the nearest one it extends with a colon."""
    while opens:
        if opens in _BY_OPENING:
            return _BY_OPENING[opens]
        opens = opens.rpartition(":")[0]
    return _COMMENT_FORM


def _note(form: Form, place: Place, text: str, reading: Reading | None) -> Note:
    if reading is not None and not reading.later:
        return Stamp(form.kind, form.name, place, reading.fields, reading.event, reading.version)
    cause = Cause.REFUSED if reading is None else Cause.LATER_VERSION
    known = made_out(text) if reading is None else reading
    return Unreadable(form.kind, form.name, place, cause, known.fields, known.event, known.version)
