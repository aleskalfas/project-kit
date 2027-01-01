"""A fingerprint, `{form, sha256}`: the SHA-256 of the canonical text of the content a judgement
rested on, kept with the judgement (DEC-002 point 7). Form 1 takes it in two steps kept apart: the
capability's normalisation, which drops each key whose value is null, an empty list or an empty
mapping, so a field left out and one written empty are one content; then the canonical text
(`canonical`). It covers what the person wrote and never the file's binding, nor what is kept beside
the content, such as the fingerprints a record keeps of what it rests on, who judged it and when,
and the person's confirmation that it still holds: a fingerprint of a principle, a factor or an
intended experience covers its file but those, under `of: <kind>`, so one kind's fingerprint never
stands for another's. A shaping point's covers less than its file: its question, its latest state
and that state's answer (DEC-006 point 7). For a sketch that serves it, a shaping point's covers its
question and whether it is set aside, and a variation's its idea and whether it is set aside, each
under an `of` of its own (DEC-007 point 6). An element has two fingerprints, each under an `of` of
its own: one of its words, its purpose, how it works and what it acts on, each other element by its
number, and one of its place, its container, by its number, and whether it is retired, so no rename,
that of an element it names included, and no move of its mark changes either (DEC-007 point 6;
DEC-008 point 7). A kept view's covers its drawing and its latest
retirement (DEC-008 point 7). How a product's sketches look is no record, and
its fingerprint covers its words and its reference drawing (DEC-008 point 4). The form's version
fixes what each covers, and every form the capability shipped stays here."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common import ids
from _lib.records.canonical import CanonicalError, utf8
from _lib.records.elements import elements
from _lib.records.shaping import shaping

#: The form this version takes fingerprints with, and every form it can check one under.
FORM = 1
FORMS = (1,)

#: A file's binding to its schema, which no fingerprint covers.
BINDING = ("pkit_schema", "schema_version")

#: What a record keeps beside its content, which no fingerprint covers: the fingerprints of what it
#: rests on, who made the judgement it holds and the day, and the person's confirmation that it
#: still holds, so a confirmation makes nothing that rests on the record need a look.
RESTS_ON = "rests-on"
BY = "by"
ON = "on"
CONFIRMED = "confirmed"
BESIDE = (RESTS_ON, BY, ON, CONFIRMED)

#: The key a kept view keeps the digest of its drawing under, and its state that retires it, which
#: its fingerprint covers.
VIEW_DRAWING = "drawing"
VIEW_RETIRED = "retired"

_SHA256 = re.compile(r"[0-9a-f]{64}\Z")


def _covered_view(data: Mapping[str, Any]) -> dict[str, Any]:
    """What the fingerprint of the kept view `data` covers: its drawing, by its digest, and its
    latest retirement, by how many there were and why, so that one retired again differs though the
    reason is the same (DEC-002 point 7; DEC-008 point 7)."""
    retirements = [each for each in shaping.states(data) if each.name == VIEW_RETIRED]
    latest = (
        {"times": len(retirements), shaping.WHY: retirements[-1].entry.get(shaping.WHY)}
        if retirements
        else {}
    )
    return {VIEW_DRAWING: data.get(VIEW_DRAWING), VIEW_RETIRED: latest}


#: What a fingerprint covers that is not a whole record's: a shaping point's, that of a shaping
#: point or a variation a sketch serves, each of an element's two, and a kept view's, by what it is
#: taken of.
_COVERED: Mapping[str, Callable[[Mapping[str, Any]], dict[str, Any]]] = {
    ids.SHAPING_POINT_NAMESPACE: shaping.covered,
    **dict.fromkeys(shaping.SERVED_OF.values(), shaping.covered_as_served),
    elements.WORDS_OF: elements.covered_words,
    elements.PLACE_OF: elements.covered_place,
    ids.VIEW_NAMESPACE: _covered_view,
}


@dataclass(frozen=True)
class Fingerprint:
    """The form a fingerprint was taken with, and its digest."""

    form: int
    sha256: str

    def as_data(self) -> dict[str, Any]:
        """The fingerprint as a file writes it."""
        return {"form": self.form, "sha256": self.sha256}


def normalised(value: Any) -> Any:
    """`value` with each key whose value is null, an empty list or an empty mapping dropped, at
    every depth."""
    if isinstance(value, Mapping):
        kept = {str(key): normalised(item) for key, item in value.items()}
        return {key: item for key, item in kept.items() if item not in (None, [], {})}
    if isinstance(value, (list, tuple)):
        return [normalised(item) for item in value]
    return value


def covers(of: str, record: Mapping[str, Any]) -> dict[str, Any]:
    """What a fingerprint of the record `record` taken of `of`, its kind or a name `_COVERED`
    holds, covers: what `_COVERED` names for it, or the record's file but its binding and what it
    keeps beside its content."""
    if of in _COVERED:
        return {"of": of, "content": _COVERED[of](record)}
    content = {key: value for key, value in record.items() if key not in (*BINDING, *BESIDE)}
    return {"of": of, "content": content}


def take(covered: Any, form: int = FORM) -> Fingerprint:
    """The fingerprint of `covered` under `form`. Raises CanonicalError where the content has no
    canonical text, or the form is unknown."""
    if form not in FORMS:
        raise CanonicalError(f"no canonical form {form!r} is known to this version")
    return Fingerprint(form, hashlib.sha256(utf8(normalised(covered))).hexdigest())


def of_record(of: str, record: Mapping[str, Any], form: int = FORM) -> Fingerprint:
    """The fingerprint of the record `record`, taken of `of`, its kind or a name `_COVERED` holds,
    which a judgement on it takes."""
    return take(covers(of, record), form)


def read(kept: object) -> Fingerprint | None:
    """The fingerprint a file keeps, or None where what it keeps reads as none."""
    if not isinstance(kept, Mapping):
        return None
    form, digest = kept.get("form"), kept.get("sha256")
    if isinstance(form, bool) or not isinstance(form, int) or form < 1:
        return None
    if not isinstance(digest, str) or _SHA256.match(digest) is None:
        return None
    return Fingerprint(form, digest)


#: What `compare` finds.
MATCHES = "matches"
DIFFERS = "differs"
UNKNOWN_FORM = "unknown-form"
UNREADABLE = "unreadable"


def compare(kept: object, taken: Callable[[int], Fingerprint]) -> str:
    """Whether the fingerprint a file keeps still matches what it covers, taken again by
    `taken(form)` under the form it names: `MATCHES`, `DIFFERS`, `UNKNOWN_FORM`, or `UNREADABLE`
    where none is kept, or the content has no canonical text."""
    found = read(kept)
    if found is None:
        return UNREADABLE
    if found.form not in FORMS:
        return UNKNOWN_FORM
    try:
        again = taken(found.form)
    except CanonicalError:
        return UNREADABLE
    return MATCHES if again == found else DIFFERS
