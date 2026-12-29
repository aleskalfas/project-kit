"""Why a record needs a look, as every command says it (DEC-002 points 7 and 10): the record it
rests on that asks for the look, what became of that, and where the fingerprint kept of it lies.
What asks for one is worked out by `record_looks`, and for a drawing by `sketch_looks`."""

from __future__ import annotations

from dataclasses import dataclass

from _lib.records import fingerprint

#: Why a record it rests on asks for a look: it changed since the fingerprint was taken, the
#: location holds it no longer, it was written after the record was last written or confirmed, or
#: the fingerprint kept of it is of a form this version does not know, or none can be read.
CHANGED = "changed"
GONE = "gone"
NEW = "new"
UNKNOWN_FORM = fingerprint.UNKNOWN_FORM
UNREADABLE = fingerprint.UNREADABLE

#: Why one asks for a look at a sketch: an element's words changed, it was retired, or moved to
#: another container, or the question or the idea of what the sketch serves changed, or whether that
#: is set aside (DEC-007 point 6). Why one asks for a look at a sketch or a kept view alike: beside
#: the first three, a kept view it rests on was retired, said as an element is, and the person
#: marked it as broken by a change (DEC-008 point 7).
WORDS_CHANGED = "words-changed"
RETIRED = "retired"
MOVED = "moved"
SERVED_CHANGED = "served-changed"
BROKEN = "broken"

_SINCE_DRAWN = "since this was drawn or confirmed"

#: How each reason reads, given the id of the record it concerns.
_SAID = {
    CHANGED: "`{}` changed since this was last written or confirmed",
    GONE: "`{}` is held no longer",
    NEW: "`{}` was written after this was last written or confirmed",
    UNKNOWN_FORM: "the fingerprint kept of `{}` is of a form this version does not know",
    UNREADABLE: "no fingerprint of `{}` can be read",
    WORDS_CHANGED: f"what `{{}}` is for, or how it works, changed {_SINCE_DRAWN}",
    RETIRED: f"`{{}}` was retired {_SINCE_DRAWN}",
    MOVED: f"`{{}}` moved to another place in the element tree {_SINCE_DRAWN}",
    SERVED_CHANGED: f"what `{{}}` asks, or whether it is set aside, changed {_SINCE_DRAWN}",
    BROKEN: "you marked `{}` as broken by a change",
}


@dataclass(frozen=True)
class Look:
    """One record a judgement rests on that asks for a look at it, by its id, why, and where the
    record that needs the look keeps, or would keep, its fingerprint, as a JSON Pointer; and, where
    the person gave them, their words for it, `because`."""

    ground: str
    why: str
    place: str
    because: str = ""

    def said(self) -> str:
        """The reason in words."""
        because = f", because {self.because}" if self.because else ""
        return f"{_SAID[self.why].format(self.ground)}{because}"
