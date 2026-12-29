"""Which models a field picture shows, as its report's record of pictures keeps it beside its rights
(product-development DEC-014 point 2): each with where that came from, or that it is not said, on
whose word and the day. Until the person was asked it keeps nothing, and reads *not asked yet* once
the product has models. The report and its Markdown copy hold none of it, so a model may take
another name and neither is out of date."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.plain_text import one_line
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.pictures import field_pictures, project_pictures
from _lib.real_use.models import field_models
from _lib.real_use.models.field_models import FieldModels, Of
from _lib.research import notes

#: The keys of a picture's models: the models it shows, or that they are not said, each with where
#: that came from; and who said so and the day.
MODELS = field_models.MODELS
SHOWS = "shows"
MODEL = field_models.MODEL
FROM = field_pictures.FROM
BY = "by"
ON = "on"

#: Where it came from that a picture shows a model, as the file writes each, and how prose says it.
SAID_FROM = {
    "caption": "by its caption",
    "page": "by its page",
    "plate": "by a maker's plate the agent read on it",
    "person": "by the person's own knowledge",
}

#: What a picture shows, as its record keeps it: each model by its id with where that came from, or
#: that none is said.
Shows = str | Sequence[Mapping[str, str]]


def saying(picture: Mapping[str, Any], shows: Shows, by: str, on: str) -> dict[str, Any]:
    """`picture` with what it `shows`, by the word of `by` on the day `on`, in place of what was
    said before."""
    said = shows if isinstance(shows, str) else [dict(each) for each in shows]
    return {**picture, MODELS: {SHOWS: said, BY: by, ON: on}}


def named(picture: Mapping[str, Any]) -> list[str]:
    """The id of each model `picture` is said to show."""
    return [as_text(as_mapping(each).get(MODEL)) or "" for each in _shows(picture)]


def of(models: FieldModels, picture: Mapping[str, Any]) -> Of | None:
    """Which models `picture` shows, by its product's `models`. None where it keeps nothing of it
    and the product has none."""
    if as_mapping(picture.get(MODELS)).get(SHOWS) == field_models.NOT_SAID:
        return models.of(field_models.NOT_SAID)
    return models.of(named(picture))


def shown(models: FieldModels, picture: Mapping[str, Any]) -> str | None:
    """How prose says which models `picture` shows, each with where that came from; None where there
    is nothing to ask."""
    found = of(models, picture)
    if found is None:
        return None
    whence = [SAID_FROM.get(str(as_mapping(each).get(FROM)), "") for each in _shows(picture)]
    said = [
        f"{one_line(each.name or each.id)}, {where}"
        for each, where in zip(found.models, whence, strict=True)
    ]
    return "; ".join(said) or found.missing


def told(models: FieldModels, picture: Mapping[str, Any]) -> str | None:
    """How prose says which models `picture` shows, each with where that came from, and on whose
    word; None where there is nothing to ask."""
    said, kept = shown(models, picture), as_mapping(picture.get(MODELS))
    if said is None or not kept:
        return said
    return f"{said}, on the word of {one_line(str(kept.get(BY, '')))} on {kept.get(ON, '')}"


def unasked(held: Holdings, models: FieldModels, product: str) -> dict[str, list[str]]:
    """The codes of the pictures nobody was asked about, which models they show, by each report of
    `product` that keeps any. One the person removed is none of them."""
    found: dict[str, list[str]] = {}
    for report_id, record in sorted(held.pictures.items()):
        for picture in notes.picture_entries(record.data):
            read = ids.read_picture(picture.get(field_pictures.ID))
            if read is None or read.product != product or project_pictures.removal(picture):
                continue
            of_models = of(models, picture)
            if of_models is not None and not of_models.asked:
                found.setdefault(report_id, []).append(read.code)
    return found


def _shows(picture: Mapping[str, Any]) -> list[Any]:
    return as_list(as_mapping(picture.get(MODELS)).get(SHOWS))
