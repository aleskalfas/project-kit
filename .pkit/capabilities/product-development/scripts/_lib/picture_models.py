"""Which models a field picture shows, as its report's record of pictures keeps it beside its rights
(product-development DEC-014 point 2): each with where that came from, or that it is not said, on
whose word and the day. Until the person was asked it keeps nothing, and reads *not asked yet* once
the product has models. The report and its Markdown copy hold none of it, so a model may take
another name and neither is out of date."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib import field_models, field_pictures, ids, notes, project_pictures
from _lib.field_models import FieldModels, Of
from _lib.model import Holdings
from _lib.plain_text import one_line
from _lib.reading import as_list, as_mapping, as_text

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


def named(picture: Mapping[str, Any]) -> list[str]:
    """The id of each model `picture` is said to show."""
    return [as_text(as_mapping(each).get(MODEL)) or "" for each in _shows(picture)]


def of(models: FieldModels, picture: Mapping[str, Any]) -> Of | None:
    """Which models `picture` shows, by its product's `models`. None where it keeps nothing of it
    and the product has none."""
    if as_mapping(picture.get(MODELS)).get(SHOWS) == field_models.NOT_SAID:
        return models.of(field_models.NOT_SAID)
    return models.of(named(picture))


def told(models: FieldModels, picture: Mapping[str, Any]) -> str | None:
    """How prose says which models `picture` shows, each with where that came from, and on whose
    word; None where there is nothing to ask."""
    shown, kept = of(models, picture), as_mapping(picture.get(MODELS))
    if shown is None or not shown.asked:
        return shown.missing if shown is not None else None
    whence = [SAID_FROM.get(str(as_mapping(each).get(FROM)), "") for each in _shows(picture)]
    said = [
        f"{one_line(each.name or each.id)}, {where}"
        for each, where in zip(shown.models, whence, strict=True)
    ]
    word = f"on the word of {one_line(str(kept.get(BY, '')))} on {kept.get(ON, '')}"
    return f"{'; '.join(said) or shown.missing}, {word}"


def unasked(held: Holdings, models: FieldModels, product: str) -> dict[str, list[str]]:
    """The codes of the pictures nobody was asked about, which models they show, by each report of
    `product` that keeps any. One the person removed is none of them."""
    found: dict[str, list[str]] = {}
    for report_id, record in sorted(held.pictures.items()):
        for picture in notes.picture_entries(record.data):
            read = ids.read_picture(picture.get(field_pictures.ID))
            if read is None or read.product != product or project_pictures.removal(picture):
                continue
            shown = of(models, picture)
            if shown is not None and not shown.asked:
                found.setdefault(report_id, []).append(read.code)
    return found


def _shows(picture: Mapping[str, Any]) -> list[Any]:
    return as_list(as_mapping(picture.get(MODELS)).get(SHOWS))
