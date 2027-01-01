"""The reader of a label's mark. Its writer is the kind's in :mod:`.writers`."""

from __future__ import annotations

from .notes import Cause, Note, Unreadable
from .parser import parse


def read_mark(description: str, kind: str) -> Note | None:
    """The mark of ``kind`` a label's ``description`` carries, or None where it carries
    none. Marks of one kind that differ say nothing together, so they come back as one
    unreadable mark."""
    found = [note for note in parse(description) if note.kind == kind]
    if not found:
        return None
    first = found[0]
    if all(type(note) is type(first) and note.fields == first.fields for note in found):
        return first
    return Unreadable(first.kind, first.form, first.place, Cause.REFUSED)
