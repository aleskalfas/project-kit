"""Whether a judgement the person wrote down needs a look (DEC-002 points 7 and 10). An intended
experience, a quality, a principle use's argument, a product choice or a shaping point (DEC-006
point 7) needs one where the fingerprint it keeps of a record it rests on no longer matches that
record as it now stands, or it keeps none of one written since, as a product's intended experience
stated after a shaping point was settled. Only the records it rests on are compared, so a change
flags what rests on the changed record and nothing else. The looks at a sketch and a kept view are
`sketch_looks`'."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib.common.model import Holdings
from _lib.records import fingerprint, resting
from _lib.records.look import CHANGED, GONE, NEW, Look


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
