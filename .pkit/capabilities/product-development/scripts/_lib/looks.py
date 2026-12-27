"""What needs a look, worked out each time it is read, never stored (DEC-002 points 7 and 10): a
judgement that rests on other records, an intended experience, a quality, a principle use's
argument, a product choice or a shaping point (DEC-006 point 7), needs a look where the fingerprint
it keeps of one of them no longer matches that record as it now stands, or it keeps none of one
written since, as a product's intended experience stated after a shaping point was settled. Only the
records it rests on are compared, so a change flags what rests on the changed record and nothing
else. A sketch and a kept view need one where what they were drawn from changed, a view they rest on
was retired, or the person marked them as broken, which `sketch_looks` works out. The
check warns of each, and the status and `show` list them; the person edits the record or confirms
that it still holds."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib import drawn_on, fingerprint, ids, resting, sketch_looks
from _lib.look import CHANGED, GONE, NEW, Look
from _lib.model import Holdings, Record

#: The kinds whose looks `sketch_looks` works out, in the order to draw them again.
_DRAWINGS = (ids.VIEW_NAMESPACE, ids.SKETCH_NAMESPACE)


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
    if kind in _DRAWINGS:
        return [each.look for each in sketch_looks.reasons(held, data)]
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
    """Each record of the location that needs a look, by its id, in id order, but the kept views and
    then the sketches after all others, in the order to draw them again."""
    found: dict[str, Needs] = {}
    for kind in resting.RETAKE:
        for record_id, record in held.of_kind(kind).items():
            looks = of(held, kind, record.data)
            if looks:
                found[record_id] = Needs(kind, record, tuple(looks))
    named = (ids.named(each) for kind in _DRAWINGS for each in held.of_kind(kind))
    products = {each.product for each in named if each is not None and each.product is not None}
    ordered = dict(sorted(found.items()))
    for product in sorted(products):
        ordered |= _drawings(held, product)
    return ordered


def _drawings(held: Holdings, product: str) -> dict[str, Needs]:
    """Each kept view and each sketch of `product` that needs a look, by its id, in the order to
    draw them again: the views before the sketches, each after those it holds or followed (DEC-008
    point 7)."""
    known = drawn_on.known(held, product)
    found = {
        record_id: Needs(kind, record, tuple(each.look for each in reasons))
        for kind in _DRAWINGS
        for record_id, record in held.of_product(product, kind).items()
        if (reasons := sketch_looks.reasons(held, record.data, known))
    }
    views = {
        record_id: needs.record.data
        for record_id, needs in found.items()
        if needs.kind == ids.VIEW_NAMESPACE
    }
    ordered = drawn_on.in_order(views, known)
    return {each: found[each] for each in (*ordered, *found)}


def of_product(held: Holdings, product: str) -> dict[str, Needs]:
    """Each record of the product `product` that needs a look, by its id, in the order `everything`
    gives them."""
    return {
        record_id: needs
        for record_id, needs in everything(held).items()
        if (named := ids.named(record_id)) is not None and named.product == product
    }
