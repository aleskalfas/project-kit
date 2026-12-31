"""Which model of a product's field a question asks about (product-development DEC-010 point 10):
the one it names alone, in whole words. It says what was asked, never what an answer or a picture
shows."""

from __future__ import annotations

from _lib.common import written_words
from _lib.real_use.models.field_models import FieldModels, Model


def named_alone(models: FieldModels, question: str) -> Model | None:
    """The one model of `models` that `question` names; None where it names none, or several. Where
    one name lies within a longer one, as `E61` in `Faema E61`, the longer is meant. A model set
    aside is read as the one that takes its place, and one nothing takes the place of is a model
    the question names and no list holds, so the question is about none here."""
    asked = _words(question)
    named = [
        (start, start + len(name), models.read_as(each.id))
        for each in models.models
        if (name := _words(each.name))
        for start in range(len(asked) - len(name) + 1)
        if asked[start : start + len(name)] == name
    ]
    meant = {
        found.id if found is not None else None
        for start, end, found in named
        if not any(
            first <= start and end <= last and last - first > end - start
            for first, last, _ in named
        )
    }
    return models.by_id.get(meant.pop() or "") if len(meant) == 1 else None


def _words(text: str) -> list[str]:
    return [
        written_words.alike(written_words.without_possessive(each))
        for each in written_words.of(text)
    ]
