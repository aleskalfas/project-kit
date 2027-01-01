"""The fact review of a field place as product-development's tests lay one down (DEC-017 point 7).
`reviewed` holds every statement, other name, explanation and mark of a place true, each said by
all it cites, of all its models, and every passage read, but for what the test gives otherwise, each
by where it lies in the place's file. It is written by the capability's own write, so a test of
what stands on a review says only what is not plain. No agent runs."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from typing import Any

from tests import product_development_world as pd
from tests.product_development_viewer import PRODUCT
from tests.product_development_world import World

KEYS, REVIEWS = pd.LIB["field_place_keys"], pd.LIB["field_place_reviews"]

AT = "2027-01-02T10:00:00+01:00"


def judgeable(here: World, place_id: str) -> dict[str, Any]:
    """All a review of the place `place_id` judges, by where it lies in the place's file."""
    held = pd.LIB["model"].read(here.root, pd.LOCATION)
    places = pd.LIB["field_places"].of_product(here.root, held, PRODUCT)
    [place] = [each for each in places if each.id == place_id]
    passages = pd.LIB["fact_passages"].of_product(here.root, pd.LOCATION, PRODUCT)
    return {each.at: each for each in KEYS.judgeable(place, places, passages)}


def verdict(each: Any, number: int, **otherwise: Any) -> Any:
    """The verdict that `each` holds, said by all it cites, or what is given `otherwise`."""
    is_mark = each.kind == KEYS.MARK
    plain = REVIEWS.Verdict(
        number=number,
        part=each.part,
        judged=each.key,
        words=None if is_mark else each.words,
        mark=each.words if is_mark else None,
        verdict="holds",
        said_by=tuple(
            REVIEWS.SaidBy(one.slug, one.passage.split(".")[0], each.models) for one in each.sources
        ),
    )
    return replace(plain, **otherwise)


def reviewed(
    here: World,
    place_id: str,
    otherwise: Mapping[str, Mapping[str, Any]] | None = None,
    found: Mapping[int | None, Mapping[str, Any]] | None = None,
) -> str:
    """Lay down the review of the place `place_id`, and return its path. `otherwise` gives, by where
    a statement lies, what its verdict says otherwise, and `found`, by a used thing's number, None
    for the account, what the review found of it otherwise."""
    said = judgeable(here, place_id)
    kept = len(pd.LIB["fact_passages"].of_product(here.root, pd.LOCATION, PRODUCT))
    of: dict[int | None, list[Any]] = {}
    for each in said.values():
        of.setdefault(each.thing, []).append(each)
    numbers = {at: number for number, at in enumerate(said, 1)}
    entries = []
    for thing, every in of.items():
        verdicts = tuple(
            verdict(each, numbers[each.at], **(otherwise or {}).get(each.at, {})) for each in every
        )
        what = REVIEWS.Found(kept=kept, read=kept, verdicts=verdicts)
        what = replace(what, **(found or {}).get(thing, {}))
        entries.append(REVIEWS.Reviewed(thing, every[0].name, AT, what))
    return lay_review(here, REVIEWS.PlaceReview(place_id, tuple(entries)))


def lay_review(here: World, review: Any) -> str:
    """Write `review` beside its place, as the capability writes it, and return its path."""
    writes = pd.LIB["writes"]
    files = writes.Files(here.root, writes.for_writing(here.root))
    rel = REVIEWS.put(files, f"{pd.LOCATION}/products/{PRODUCT}/{review.place}.yaml", review)
    for path, text in files.texts.items():
        (here.root / path).write_text(text, encoding="utf-8")
    return rel
