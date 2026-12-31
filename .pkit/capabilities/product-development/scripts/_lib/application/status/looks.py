"""What needs a look, of all a product holds, worked out each time it is read, never stored (DEC-002
points 7 and 10): a judgement that rests on other records, where one of them changed since, which
`record_looks` works out; a link that says what an element takes after, where the field says
otherwise of the thing than when the person last answered, which `takes_after_looks` works out
(DEC-016 point 4); and a sketch or a kept view, where what it was drawn from changed, a view it
rests on was retired, or the person marked it as broken, which `sketch_looks` works out. The check
warns of each, and the status and `show` list them; the person edits the record or confirms that
it still holds."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings, Record
from _lib.real_use.takes_after import takes_after, takes_after_look_lines
from _lib.records import record_looks, resting
from _lib.records.look import Look
from _lib.sketches import drawn_on, sketch_looks

#: The kinds whose looks `sketch_looks` works out, in the order to draw them again.
_DRAWINGS = (ids.VIEW_NAMESPACE, ids.SKETCH_NAMESPACE)


@dataclass(frozen=True)
class Needs:
    """A record, or a link of a file of links, that needs a look: its kind, as a namespace, its
    file, and each record it rests on that asks for the look."""

    kind: str
    record: Record
    looks: tuple[Look, ...]

    @property
    def spoken(self) -> str:
        """How prose names what needs the look."""
        is_link = self.kind == ids.TAKES_AFTER_NAMESPACE
        return takes_after.SPOKEN if is_link else ids.spoken(self.kind)


def of(held: Holdings, kind: str, data: Mapping[str, Any]) -> list[Look]:
    """Each record that the record `data`, of the kind `kind`, rests on and that asks for a look at
    it, in the order it names them; none where it needs no look."""
    if kind in _DRAWINGS:
        return [each.look for each in sketch_looks.reasons(held, data)]
    return record_looks.of(held, kind, data)


def everything(root: Path, held: Holdings) -> dict[str, Needs]:
    """Each record of the location, `held` in the project at `root`, that needs a look, by its id,
    in id order; then each link that says what an element takes after, by its name; then the kept
    views and the sketches, in the order to draw them again."""
    found: dict[str, Needs] = {}
    for kind in resting.RETAKE:
        for record_id, record in held.of_kind(kind).items():
            looks = record_looks.of(held, kind, record.data)
            if looks:
                found[record_id] = Needs(kind, record, tuple(looks))
    named = (ids.named(each) for kind in _DRAWINGS for each in held.of_kind(kind))
    products = {each.product for each in named if each is not None and each.product is not None}
    ordered = dict(sorted(found.items()))
    for file_id, record in sorted(held.of_kind(ids.TAKES_AFTER_NAMESPACE).items()):
        ordered |= _links(root, held, file_id, record)
    for product in sorted(products):
        ordered |= _drawings(held, product)
    return ordered


def _links(root: Path, held: Holdings, file_id: str, record: Record) -> dict[str, Needs]:
    """Each link of the file of links `record` that needs a look, by its name."""
    named = ids.named(file_id)
    if named is None or named.product is None:
        return {}
    found = takes_after_look_lines.of_product(root, held, named.product)
    kind = ids.TAKES_AFTER_NAMESPACE
    return {name: Needs(kind, record, looks) for name, looks in found.items()}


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


def of_product(root: Path, held: Holdings, product: str) -> dict[str, Needs]:
    """Each record of the product `product` that needs a look, by its id, and each link of it, by
    its name, in the order `everything` gives them."""
    return {
        name: needs
        for name, needs in everything(root, held).items()
        if (named := ids.named(needs.record.data["id"])) is not None and named.product == product
    }
