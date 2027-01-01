"""What a field place is judged among (product-development DEC-017 point 2), read from the product's
files: its other places, the passages research keeps, and the models of its field; for a change of a
place, for one as it stands, and for one that keeps a review."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from _lib.common.model import Holdings
from _lib.real_use.models import field_models
from _lib.real_use.places import field_place_reviews, field_places
from _lib.real_use.places.field_places import FieldPlace
from _lib.real_use.places.review import place_subjects
from _lib.real_use.places.review.place_subjects import Scope
from _lib.research.facts import fact_passages


def of(root: Path, held: Holdings, product: str, place: FieldPlace) -> Scope:
    """The field place `place` of `product`, as it is or would be, among what `held` holds, with no
    subject to judge yet. Raises Refused where the passages cannot be read."""
    places = {each.id: each for each in field_places.of_product(root, held, product)}
    return Scope(
        product=product,
        place=place,
        places=tuple({**places, place.id: place}.values()),
        passages=fact_passages.of_product(root, held.location, product),
        models=field_models.of_product(root, held, product),
        subjects=(),
    )


def of_change(
    root: Path, held: Holdings, product: str, before: FieldPlace | None, after: FieldPlace
) -> Scope:
    """What the change of a place from `before`, None for a new one, to `after` has judged. `held`
    holds it as it was before."""
    places = field_places.of_product(root, held, product)
    return place_subjects.of_change(of(root, held, product, after), before, places)


def as_it_stands(
    root: Path, held: Holdings, product: str, place: FieldPlace, *, again: bool
) -> Scope:
    """What of the kept `place` was not reviewed yet, or not by the passages there are now, or,
    `again`, all of it."""
    review = field_place_reviews.of(held, place.id)
    return place_subjects.as_it_stands(of(root, held, product, place), review, again=again)


def of_these(scope: Scope, bases: frozenset[str]) -> Scope:
    """`scope` with the subjects of the place whose bases are among `bases`."""
    return replace(scope, subjects=tuple(each for each in scope.of_all() if each.basis in bases))
