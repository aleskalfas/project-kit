"""What the person is told, and asked, of something whose words hold though no source of it says of
which model (product-development DEC-014 point 2): to name a source that does, or to say it without
the model."""

from __future__ import annotations

from _lib.real_use.places import field_place_keys, field_places
from _lib.real_use.places.field_place_keys import Judgeable
from _lib.real_use.places.field_place_of_models import OfModels


def told(said: Judgeable, of: OfModels, models: str) -> str:
    """Of which `models`, in words, no source of `said` says it, by what the review found `of` them,
    and how that is mended."""
    if of.untitled:
        return (
            f"No passage says it of {models}, and the title of a passage's page, which may, was "
            f"not looked at yet: have it judged again."
        )
    return (
        f"Neither a passage nor the title of its page says it of {models}. Name a source that "
        f"does, or {_otherwise(said, of, models)}."
    )


def _otherwise(said: Judgeable, of: OfModels, models: str) -> str:
    if not of.all:
        return f"say it without {models}"
    if said.part == field_places.HAD_NONE:
        return "take the statement back"
    if said.kind == field_place_keys.OTHER_NAME:
        return "give the name without a model"
    return "write “model not said”"
