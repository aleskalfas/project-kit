"""Where each element of a product comes from, worked out each time as plain values
(product-development DEC-020 point 3; DEC-018 point 7): whether it takes after real things in full,
partly, or is invented, or that nobody has said yet, with what it takes after and what is new in it;
and what the product leaves out on purpose. An element that is a kind of another has an origin of
its own; where none is said, and it says nothing in words of its own, that of its general one
stands, by its name (DEC-021 point 3). A page or a command only tells it."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from enum import Enum
from pathlib import Path
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.real_use.models.field_models import Mention
from _lib.real_use.origins import invented, kept_names, left_out
from _lib.real_use.origins.invented import Invented
from _lib.real_use.origins.kept_names import KeptName
from _lib.real_use.origins.left_out import LeftOut
from _lib.real_use.takes_after import field_said, takes_after
from _lib.real_use.takes_after.field_said import Field
from _lib.real_use.takes_after.takes_after import Link
from _lib.records.elements import elements, taken_over


class Extent(Enum):
    """How much of an element comes from real things: in `FULL`, where it takes after one and the
    person named nothing new; `PARTLY`, where something in it is new or different; none, where it is
    `INVENTED`; or `NOT_SAID`, where they have not said."""

    FULL = "full"
    PARTLY = "partly"
    INVENTED = "invented"
    NOT_SAID = "not-said"


@dataclass(frozen=True)
class After:
    """A real thing an element takes after: its name; its id, the models of it meant and what to
    take from it, in the person's words, or none of these where a split kept the name alone; and
    whether it is set aside since."""

    name: str
    thing_id: str | None = None
    models: tuple[Mention, ...] = ()
    take: str | None = None
    set_aside: bool = False


@dataclass(frozen=True)
class Origin:
    """Where an element comes from: how much of it from real things, which ones, and what is `new`
    or different in it, None where the person named nothing; and the more general element whose
    origin this is, `taken_from`, None where it is its own."""

    extent: Extent
    after: tuple[After, ...] = ()
    new: str | None = None
    taken_from: str | None = None


@dataclass(frozen=True)
class Kept:
    """What a product's file of links keeps, those dropped among each."""

    links: tuple[Link, ...] = ()
    names: tuple[KeptName, ...] = ()
    invented: tuple[Invented, ...] = ()
    left_out: tuple[LeftOut, ...] = ()

    def origin(self, element: int) -> Origin:
        """Where the element numbered `element` itself is said to come from."""
        after = (
            *(
                _linked(each)
                for each in takes_after.standing(self.links)
                if each.element == element
            ),
            *(
                After(each.name)
                for each in kept_names.standing(self.names)
                if each.element == element
            ),
        )
        said = [each for each in invented.standing(self.invented) if each.element == element]
        new = said[0].new if said else None
        if after:
            return Origin(Extent.PARTLY if said else Extent.FULL, after, new)
        return Origin(Extent.INVENTED if said else Extent.NOT_SAID, (), new)


def kept(root: Path, held: Holdings, product: str) -> Kept:
    """What the file of links of `product` keeps, nothing where it has none."""
    record = held.of_kind(ids.TAKES_AFTER_NAMESPACE).get(ids.takes_after_id(product))
    if record is None:
        return Kept()
    return read(held, record.data, field_said.of_product(root, held, product))


def read(held: Holdings, data: Mapping[str, Any], field: Field) -> Kept:
    """What `data`, the content of a file of links, keeps, by what its product keeps of its
    `field`."""
    return Kept(
        takes_after.read(held, data, field),
        kept_names.read(held, field.product, data),
        invented.read(held, field.product, data),
        left_out.read(data, field),
    )


def of_element(held: Holdings, data: Mapping[str, Any], keeps: Kept) -> Origin:
    """Where the element `data` comes from, by what its product's file of links `keeps`: its own
    origin, or, where none is said and it has no words of its own, that of the nearest general
    element that has either."""
    own = _own(data, keeps)
    if own.extent is not Extent.NOT_SAID or taken_over.says_its_own(data):
        return own
    for general in taken_over.generals(held, data):
        found = _own(general.data, keeps)
        if found.extent is not Extent.NOT_SAID:
            return replace(found, taken_from=str(general.data["id"]))
        if taken_over.says_its_own(general.data):
            break
    return own


def _own(data: Mapping[str, Any], keeps: Kept) -> Origin:
    numbered = ids.read_numbered(data.get("id"))
    return keeps.origin(numbered.number if numbered is not None else 0)


def of_product(held: Holdings, product: str, keeps: Kept) -> dict[str, Origin]:
    """Where each element of the product model of `product` comes from, by its id, in id order:
    those marked product and not retired, since what only sets the scene has no origin. `keeps` is
    what the product's file of links keeps."""
    return {
        element_id: of_element(held, record.data, keeps)
        for element_id, record in elements.of_product(held, product).items()
        if elements.in_the_product_model(record.data)
    }


def _linked(link: Link) -> After:
    return After(
        name=link.thing.name or link.thing.id,
        thing_id=link.thing.id,
        models=link.models,
        take=link.take,
        set_aside=link.set_aside is not None,
    )
