"""Why a record needs a look, as every command says it (DEC-002 points 7 and 10): the record it
rests on that asks for the look, what became of that, and where the fingerprint kept of it lies.
What asks for one is worked out by `record_looks`, for a drawing by `sketch_looks`, and for a link
that says what an element takes after by `takes_after_looks`."""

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
#: another container, or a kind it is drawn as a part of takes it over no longer, or does again
#: (DEC-021 point 3), or the file that kept what it was drawn from is missing, or the question or
#: the idea of what the sketch serves changed, or whether that is set aside (DEC-007 point 6). Why
#: one asks for a look at a sketch or a kept view alike: beside the first four, a kept view it rests
#: on was retired, said as an element is, and the person marked it as broken by a change (DEC-008
#: point 7).
WORDS_CHANGED = "words-changed"
RETIRED = "retired"
MOVED = "moved"
TAKEN_OVER = "taken-over"
BROUGHT_MISSING = "brought-missing"
SERVED_CHANGED = "served-changed"
BROKEN = "broken"

#: Why a used thing or a model asks for a look at what an element takes after (DEC-016 point 4):
#: the field says otherwise of the thing; what it says is contested since (DEC-017 point 3); what
#: was written of it filled a gap, and goes against what to take, or answers what a sketch request
#: showed as not found; or it, its place or the model was set aside.
SAYS_OTHERWISE = "says-otherwise"
CONTESTED = "contested"
GOES_AGAINST = "goes-against"
ANSWERS_REQUEST = "answers-request"
SET_ASIDE = "set-aside"
MODEL_SET_ASIDE = "model-set-aside"

_SINCE_DRAWN = "since this was drawn or confirmed"

#: How each reason reads, given the id of the record it concerns.
_SAID = {
    CHANGED: "`{}` changed since this was last written or confirmed",
    GONE: "`{}` is held no longer",
    NEW: "`{}` was written after this was last written or confirmed",
    UNKNOWN_FORM: "the fingerprint kept of `{}` is of a form this version does not know",
    UNREADABLE: "no fingerprint of `{}` can be read",
    WORDS_CHANGED: f"what `{{}}` is for, how it works or what it acts on changed {_SINCE_DRAWN}",
    RETIRED: f"`{{}}` was retired {_SINCE_DRAWN}",
    MOVED: f"`{{}}` moved to another place in the element tree {_SINCE_DRAWN}",
    TAKEN_OVER: f"whether what `{{}}` is drawn as a part of takes it over changed {_SINCE_DRAWN}",
    BROUGHT_MISSING: "the file that holds what `{}` was drawn from is missing",
    SERVED_CHANGED: f"what `{{}}` asks, or whether it is set aside, changed {_SINCE_DRAWN}",
    BROKEN: "you marked `{}` as broken by a change",
    SAYS_OTHERWISE: "the field says otherwise of `{}` than when you last answered",
    CONTESTED: "what the field says of `{}` is contested, and was not when you last answered",
    GOES_AGAINST: "what was newly written of `{}` goes against what to take",
    ANSWERS_REQUEST: "what was newly written of `{}` answers what a request showed as not found",
    SET_ASIDE: "`{}` was set aside",
    MODEL_SET_ASIDE: "the model `{}` was set aside, and nothing takes its place",
}


@dataclass(frozen=True)
class Look:
    """One record a judgement rests on that asks for a look at it, by its id, why, and where the
    record that needs the look keeps, or would keep, its fingerprint, as a JSON Pointer; where the
    person gave them, their words for it, `because`; and, where there is more to tell, such as what
    stood before and what stands now, the `detail`."""

    ground: str
    why: str
    place: str
    because: str = ""
    detail: str = ""

    def said(self) -> str:
        """The reason in words."""
        because = f", because {self.because}" if self.because else ""
        detail = f", {self.detail}" if self.detail else ""
        return f"{_SAID[self.why].format(self.ground)}{because}{detail}"
