"""Whether a record stands as its writer wrote it, by the text around it
([project-management:DEC-101-machine-notes-one-mechanism] point 5).

Two checks. The *frame check* (:func:`frame_faults`) is for a reader that grants: a
record copied, quoted or typed into another comment fails it. The *narrow quarantine*
(:func:`unquarantined`) is for a fold, which would free what an old claim holds if it
dropped the claim for its place alone, so it drops only the events of a free-form
comment.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import replace
from enum import Enum

from .lines import Line, read_lines
from .notes import Note, Stamp
from .parser import parse
from .regions import footer_line
from .registry import Tail, counted_kinds, released_tails
from .spellings import FREEFORM

_AUDIT = "audit"
_FREEFORM = "freeform"
_POSTED_BY = "posted-by"
_PROVENANCE = "provenance"
_HIDDEN = re.compile(r"<!--\s*/?pkit")


class Fault(Enum):
    """Why a record does not stand as its writer wrote it."""

    #: The comment holds the marker that closes a free-form comment.
    FREEFORM = "freeform"
    #: The record lies in fenced code, in a list item too.
    FENCED = "fenced"
    #: The record shares its line, as a quoted one does.
    NOT_ALONE = "not-alone"
    #: The record lies in the provenance footer, which holds no note's record.
    IN_FOOTER = "in-footer"
    #: The hidden lines after it are none a released writer of its kind wrote.
    TAIL = "tail"
    #: Another line that some reader counts stands beside it.
    BESIDE = "beside"


#: The frame check's last condition, which the part of a record that withdraws, spends
#: or holds takes alone: neither may stand.
AMONG_OTHERS = frozenset({Fault.FREEFORM, Fault.BESIDE})


def frame_faults(text: str, record: Stamp) -> frozenset[Fault]:
    """Every fault in how ``record``, a note :func:`parse` gave of ``text``, stands
    there: none where it stands as a released writer of its kind wrote it.

    What its writer wrote around it is the registry's to say. The hidden pkit lines after
    it, up to the provenance footer, are one whole tail a released writer wrote. A counted
    line before it, such as the marker that opens an audit comment, is the same writer's
    only where a released tail of that line's own leads to the record.
    Raises ``ValueError`` for a kind no reader grants by, since the registry lists no
    tails for one, and for a record that is no note of ``text``.
    """
    tails = released_tails(record.kind)
    if tails is None:
        raise ValueError(f"no reader grants by a note of the kind {record.kind!r}")
    others = list(parse(text))
    others.remove(record)
    lines = _lines_by_either_reading(text)
    footer = footer_line(text)
    end = len(lines) if footer is None else footer
    hidden = [line for line in lines[:end] if _HIDDEN.search(line.text)]
    at = record.place.line
    after = [line for line in hidden if line.index > at]
    whole_tail = any(len(tail) == len(after) and _begins(tail, after) for tail in tails)

    def of_its_comment(note: Note) -> bool:
        """Whether the record's own writer wrote ``note`` beside it."""
        line = note.place.line
        if line >= at:
            return whole_tail and at < line < end
        to_record = [one for one in hidden if line < one.index <= at]
        return (
            at < end
            and isinstance(note, Stamp)
            and _alone(note, lines)
            and not lines[line].fenced
            and any(_begins(tail, to_record) for tail in released_tails(note.kind) or ())
        )

    counted = counted_kinds() - {_FREEFORM, _PROVENANCE}
    found = {
        Fault.FREEFORM: any(note.kind == _FREEFORM for note in others),
        Fault.FENCED: lines[at].fenced,
        Fault.NOT_ALONE: not _alone(record, lines),
        Fault.IN_FOOTER: at >= end,
        Fault.TAIL: not whole_tail,
        Fault.BESIDE: any(note.kind in counted and not of_its_comment(note) for note in others),
    }
    return frozenset(fault for fault, stands in found.items() if stands)


def _lines_by_either_reading(text: str) -> tuple[Line, ...]:
    """The lines of ``text``, each fenced where a fence holds it by either reading, the
    one that knows list items or the one that does not. Each misses a fence the other
    knows, and a check that grants refuses on either."""
    nested = read_lines(text, in_list_items=True)
    return tuple(
        replace(line, fenced=line.fenced or in_item.fenced)
        for line, in_item in zip(read_lines(text), nested, strict=True)
    )


def _alone(note: Note, lines: Sequence[Line]) -> bool:
    """Whether ``note`` is the one comment on its line. Some kinds' rules take a line
    whole, so their notes say they are alone beside a second one."""
    return note.place.alone and lines[note.place.line].text.count("<!--") == 1


def _begins(tail: Tail, lines: Sequence[Line]) -> bool:
    """Whether ``tail`` begins with ``lines``, each outside fenced code."""
    return len(lines) <= len(tail) and all(
        not line.fenced and pattern.fullmatch(line.text.strip())
        for pattern, line in zip(tail, lines, strict=False)
    )


def is_freeform(text: str) -> bool:
    """Whether the free-form comment command closed the comment ``text``: its marker
    stands alone on a line, or the words hold the marker and the stamp of who posted them
    ends the comment, since the command adds no marker to words that hold one. A comment
    another command composes may quote the marker inside a line, in a person's reason, and
    is no free-form comment for it. Nor can one be told that quotes the marker so and was
    posted before the command wrote that stamp."""
    notes = parse(text)
    if any(note.kind == _FREEFORM and note.place.alone for note in notes):
        return True
    last = len(text.rstrip().splitlines()) - 1
    return FREEFORM in text and any(
        note.kind == _POSTED_BY and note.place.alone and note.place.line == last for note in notes
    )


def unquarantined(text: str) -> tuple[Note, ...]:
    """The notes of ``text`` a fold may count: without any event, read or unreadable,
    where the free-form comment command closed the comment."""
    notes = parse(text)
    if not is_freeform(text):
        return notes
    return tuple(note for note in notes if note.kind != _AUDIT)
