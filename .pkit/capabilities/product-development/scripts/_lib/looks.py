"""What needs a look, worked out each time it is read, never stored (DEC-002 points 7 and 10): a
judgement that rests on other records, an intended experience, a quality, a principle use's
argument, a product choice or a shaping point (DEC-006 point 7), needs a look where the fingerprint
it keeps of one of them no longer matches that record as it now stands, or it keeps none of one
written since, as a product's intended experience stated after a shaping point was settled. Only the
records it rests on are compared, so a change flags what rests on the changed record and nothing
else. The check warns of each, and the status and `show` list them; the person edits the record or
confirms that it still holds."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib import fingerprint, ids, resting
from _lib.model import Holdings, Record

#: Why a record it rests on asks for a look: it changed since the fingerprint was taken, the
#: location holds it no longer, it was written after the record was last written or confirmed, or
#: the fingerprint kept of it is of a form this version does not know, or none can be read.
CHANGED = "changed"
GONE = "gone"
NEW = "new"
UNKNOWN_FORM = fingerprint.UNKNOWN_FORM
UNREADABLE = fingerprint.UNREADABLE

#: How each reason reads, given the id of the record it concerns.
_SAID = {
    CHANGED: "`{}` changed since this was last written or confirmed",
    GONE: "`{}` is held no longer",
    NEW: "`{}` was written after this was last written or confirmed",
    UNKNOWN_FORM: "the fingerprint kept of `{}` is of a form this version does not know",
    UNREADABLE: "no fingerprint of `{}` can be read",
}


@dataclass(frozen=True)
class Look:
    """One record a judgement rests on that asks for a look at it, by its id, why, and where the
    record that needs the look keeps, or would keep, its fingerprint, as a JSON Pointer."""

    ground: str
    why: str
    place: str

    def said(self) -> str:
        """The reason in words."""
        return _SAID[self.why].format(self.ground)


@dataclass(frozen=True)
class Needs:
    """A record that needs a look: its kind, as a namespace, its file, and each record it rests on
    that asks for the look."""

    kind: str
    record: Record
    looks: tuple[Look, ...]


def of(held: Holdings, kind: str, data: Mapping[str, Any]) -> list[Look]:
    """Each record that the record `data`, of the kind `kind`, rests on and that asks for a look at
    it, in the order it names them; none where it needs no look. A record it names that the
    location does not hold, and keeps no fingerprint of, is the data validation's to report."""
    found: list[Look] = []
    for ground, kept in resting.kept(kind, data).items():
        hit = held.find(ground)
        if hit is None:
            if kept.present:
                found.append(Look(ground, GONE, kept.pointer))
            continue
        if not kept.present:
            found.append(Look(ground, NEW, kept.pointer))
            continue
        standing = _standing(kept.value, hit.kind, hit.record.data)
        if standing != fingerprint.MATCHES:
            why = CHANGED if standing == fingerprint.DIFFERS else standing
            found.append(Look(ground, why, kept.pointer))
    return found


def _standing(kept: object, kind: str, now: Mapping[str, Any]) -> str:
    """How the fingerprint `kept` stands against the record `now`, of the kind `kind`."""
    return fingerprint.compare(kept, lambda form: fingerprint.of_record(kind, now, form))


def everything(held: Holdings) -> dict[str, Needs]:
    """Each record of the location that needs a look, by its id, in id order."""
    found: dict[str, Needs] = {}
    for kind in resting.RETAKE:
        for record_id, record in held.of_kind(kind).items():
            looks = of(held, kind, record.data)
            if looks:
                found[record_id] = Needs(kind, record, tuple(looks))
    return dict(sorted(found.items()))


def of_product(held: Holdings, product: str) -> dict[str, Needs]:
    """Each record of the product `product` that needs a look, by its id, in id order."""
    return {
        record_id: needs
        for record_id, needs in everything(held).items()
        if (named := ids.named(record_id)) is not None and named.product == product
    }
