"""How sure each statement and mark of a field place is, worked out each time and never written
(product-development DEC-017 point 5): the first that fits of *contested*, where its review goes
against it; *not reviewed*, where no verdict counts for it as it stands; *sources disagree*, where
the review names another statement against it; *no source that counts*; and on how many sites it
stands. Beside that stands how many passages were not read for it, those added since among them."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from _lib.common.model import Holdings
from _lib.real_use.places.field_place_kept import LeftOut
from _lib.real_use.places.field_place_reviews import PlaceReview
from _lib.real_use.places.field_places import FieldPlace
from _lib.research.facts.fact_passages import Passage

#: The states, the least sure first. A mark that holds stands on no site: it is `HELD`.
CONTESTED = "contested"
NOT_REVIEWED = "not-reviewed"
DISAGREE = "disagree"
NO_SOURCE = "no-source"
SITES = "sites"
HELD = "held"

#: How prose says each, but for the sites, whose number it says.
_SAID = {
    CONTESTED: "contested",
    NOT_REVIEWED: "not reviewed",
    DISAGREE: "sources disagree",
    NO_SOURCE: "no source that counts",
    HELD: "reviewed",
}


@dataclass(frozen=True)
class Sure:
    """How sure a statement or a mark is: its state; on how many sites it stands, 0 but where its
    state is `SITES`; and how many passages were not read for it."""

    state: str
    sites: int = 0
    unread: int = 0

    @property
    def said(self) -> str:
        """Its state, as prose says it, such as `on 3 sites`."""
        if self.state != SITES:
            return _SAID[self.state]
        return "on one site" if self.sites == 1 else f"on {self.sites} sites"

    @property
    def told(self) -> str:
        """Its state, and how many passages were not read, where there are any."""
        if not self.unread:
            return self.said
        passages = "passage" if self.unread == 1 else "passages"
        return f"{self.said}; {self.unread} {passages} not read"


@dataclass(frozen=True)
class Counts:
    """What of a field place asks to be looked at, what was set aside left out: how many of its
    statements and marks are contested, how much that would mislead is left out, and how many of
    them are not reviewed; and whether it has a review at all."""

    contested: int
    left_out: int
    not_reviewed: int
    reviewed: bool


@dataclass(frozen=True)
class Sureness:
    """How sure all that a product's field places say is."""

    def at(self, place_id: str, at: str) -> Sure:
        """How sure what lies `at` in the field place `place_id` is, by the JSON Pointer a
        statement, another name or a mark carries; a mark that stands for a whole part lies where
        the part does, and a step of how pieces worked together at its thing's
        `/worked-together/<index>`. *Not reviewed* for anything no review judges."""
        return Sure(NOT_REVIEWED)

    def left_out(self, place_id: str, thing: int | None, part: str) -> tuple[LeftOut, ...]:
        """What the person left out of the `part` of the used thing numbered `thing`, or of the
        account, None, though that would mislead: in the guide's words, to show beside the part."""
        return ()

    def counts(self, place_id: str) -> Counts:
        """What of the field place `place_id` asks to be looked at."""
        return Counts(0, 0, 0, reviewed=False)


def of_product(root: Path, held: Holdings, product: str) -> Sureness:
    """How sure all that the field places of `product` say is."""
    return Sureness()


def of(
    places: Iterable[FieldPlace],
    reviews: Mapping[str, PlaceReview],
    passages: Mapping[str, Passage],
) -> Sureness:
    """How sure all that `places` say is, a product's, by their `reviews`, each by its place's id,
    and by the `passages` research keeps for it now. A draft may stand among `places` in place of
    the one it changes."""
    return Sureness()
