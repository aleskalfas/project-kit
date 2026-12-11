"""A fingerprint, `{form, sha256}`: the SHA-256 of the canonical text of the content a judgement
rested on, kept with the judgement (DEC-002 point 7). Form 1 takes it in two steps kept apart: the
capability's normalisation, which drops each key whose value is null, an empty list or an empty
mapping, so a field left out and one written empty are one content; then the canonical text
(`canonical`). It covers what the person wrote and never the file's binding, nor what is kept beside
the content; a verdict's covers the principle's file but its binding, under `of: principle`, so one
kind's fingerprint never stands for another's. The form's version fixes what each kind covers, and
every form the capability shipped stays here."""

from __future__ import annotations

import hashlib
import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from _lib.canonical import CanonicalError, utf8

#: The form this version takes fingerprints with, and every form it can check one under.
FORM = 1
FORMS = (1,)

#: A file's binding to its schema, which no fingerprint covers.
BINDING = ("pkit_schema", "schema_version")

_SHA256 = re.compile(r"[0-9a-f]{64}\Z")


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


def principle_covers(principle: Mapping[str, Any]) -> dict[str, Any]:
    """What a verdict on a principle covers: the principle's file but its binding."""
    content = {key: value for key, value in principle.items() if key not in BINDING}
    return {"of": "principle", "content": content}


def take(covered: Any, form: int = FORM) -> Fingerprint:
    """The fingerprint of `covered` under `form`. Raises CanonicalError where the content has no
    canonical text, or the form is unknown."""
    if form not in FORMS:
        raise CanonicalError(f"no canonical form {form!r} is known to this version")
    return Fingerprint(form, hashlib.sha256(utf8(normalised(covered))).hexdigest())


def of_principle(principle: Mapping[str, Any], form: int = FORM) -> Fingerprint:
    """The fingerprint a verdict on `principle` takes."""
    return take(principle_covers(principle), form)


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
