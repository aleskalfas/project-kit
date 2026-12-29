"""What a person's draft of a product's models says, read from the one YAML document `pkit product
models draft` takes on standard input (product-development DEC-014 points 1 and 5): the product's
first list, or what changes in the one it keeps. Under `models` it names its parts as the list's
file does, so what is handed over reads as what is kept:

- a new model: its `name`, the `slug` that names it in its id, its `kind`, whether it is `compared`,
  which it is not where the draft leaves that out, and its `ties`.
- one there already, by its `id`: the `name`, the `kind` and `compared` written anew, the `ties`
  added, or that it is `set-aside`, with `why` and the model it is `replaced-by`.
- a new tie: which `tie` it is, the other `model`, and its `sources`; or one there already, by its
  `number`, `set-aside` with `why` and the tie it is `replaced-by`, by its number.

A draft names a model by its id or its name, since a new one has no id yet. A tie is never changed,
since the yes to it was to its passages: another takes its place.

What is wrong in the document alone is refused here, in words that say where. Whether what it names
is there is for what plans the write and for the check."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common import given_document, ids
from _lib.common.plain_text import one_line
from _lib.common.writes import Refused
from _lib.real_use import persons_yes
from _lib.real_use.draft_values import each_once, mapping, number, optional_list, sources, words
from _lib.real_use.models import field_models

#: How a refusal names the document.
WHERE = "standard input"

#: The keys only a draft has: a new model's slug, and what sets a model or a tie aside.
SLUG = "slug"
SET_ASIDE = persons_yes.SET_ASIDE

#: What the yes to a model may write anew.
WRITTEN = (field_models.NAME, field_models.KIND, field_models.COMPARED)


@dataclass(frozen=True)
class Aside:
    """That a model or a tie is set aside: why, and what takes its place, None where nothing does:
    a model by its id or its name, a tie by its number."""

    why: str
    replaced_by: str | int | None


@dataclass(frozen=True)
class NewTie:
    """A tie the draft adds: which it is, the other model, by its id or its name, and its sources by
    their slugs."""

    tie: str
    to: str
    sources: tuple[str, ...]


@dataclass(frozen=True)
class EndedTie:
    """A tie there already that the draft sets aside, by its number."""

    number: int
    aside: Aside


@dataclass(frozen=True)
class NewModel:
    """A model the draft adds: its slug, and its name, its kind and whether it is compared, as the
    file holds them."""

    slug: str
    written: Mapping[str, Any]
    ties: tuple[NewTie, ...]


@dataclass(frozen=True)
class ChangedModel:
    """A model there already, by its id: what is written anew, as the file holds it, the ties added,
    those set aside, and whether the model itself is."""

    id: str
    written: Mapping[str, Any]
    ties: tuple[NewTie, ...]
    ended: tuple[EndedTie, ...]
    aside: Aside | None


@dataclass(frozen=True)
class Document:
    """What a draft says: the models it adds, in their order, and those it changes."""

    new: tuple[NewModel, ...]
    changed: tuple[ChangedModel, ...]


def read(text: str) -> Document:
    """The draft the document `text` holds. Raises Refused, saying where, for one of another
    form."""
    data = given_document.mapping(text, WHERE, (field_models.MODELS,))
    if field_models.MODELS not in data:
        raise Refused(f"the draft holds no `{field_models.MODELS}`")
    drafted = optional_list(data, field_models.MODELS, _model)
    changed = tuple(each for each in drafted if isinstance(each, ChangedModel))
    each_once([each.id for each in changed], "model")
    return Document(tuple(each for each in drafted if isinstance(each, NewModel)), changed)


def _model(value: object, at: str) -> NewModel | ChangedModel:
    keys = (field_models.ID, SLUG, *WRITTEN, field_models.TIES, SET_ASIDE)
    entry = mapping(value, keys, at)
    return _changed(entry, at) if field_models.ID in entry else _new(entry, at)


def _new(entry: Mapping[str, Any], at: str) -> NewModel:
    needed = (field_models.NAME, SLUG, field_models.KIND)
    lacks = [key for key in needed if key not in entry]
    if lacks:
        raise Refused(
            f"{at} has no `{lacks[0]}`: a new model takes a `{field_models.NAME}`, a `{SLUG}` and "
            f"a `{field_models.KIND}`, and one there already is named by its `{field_models.ID}`"
        )
    if SET_ASIDE in entry:
        raise Refused(f"{at} sets a new model aside: leave it out")
    slug = entry[SLUG]
    if not isinstance(slug, str) or not ids.is_segment(slug):
        raise Refused(
            f"{at}: `{slug}` is no slug: lower-case words of letters and digits, the first "
            f"beginning with a letter, joined by single hyphens, such as `faema-e61`"
        )
    ties = optional_list(entry, field_models.TIES, _tie, at)
    if any(isinstance(each, EndedTie) for each in ties):
        raise Refused(f"{at} sets a tie of a new model aside: leave it out")
    return NewModel(
        slug=slug,
        written={field_models.COMPARED: False, **_written(entry, at)},
        ties=tuple(each for each in ties if isinstance(each, NewTie)),
    )


def _changed(entry: Mapping[str, Any], at: str) -> ChangedModel:
    model_id = entry[field_models.ID]
    if ids.read_model(model_id) is None:
        raise Refused(
            f"{at}: `{model_id}` is no model's id, such as `cafe--mo-002-faema-e61`: a new model "
            f"takes a `{SLUG}` in its place"
        )
    if SLUG in entry:
        raise Refused(f"{at} gives a `{SLUG}` beside an `{field_models.ID}`: a slug never changes")
    aside = _aside(entry, at) if SET_ASIDE in entry else None
    if aside is not None and len(entry) > 2:
        raise Refused(f"{at} is set aside, so nothing more is written of it")
    if isinstance(aside, Aside) and isinstance(aside.replaced_by, int):
        raise Refused(f"{at}: `{aside.replaced_by}` is no model: give its id or its name")
    if len(entry) == 1:
        raise Refused(f"{at} says nothing of `{model_id}` to write")
    ties = optional_list(entry, field_models.TIES, _tie, at)
    ended = tuple(each for each in ties if isinstance(each, EndedTie))
    each_once([each.number for each in ended], f"tie of `{model_id}`")
    return ChangedModel(
        id=str(model_id),
        written=_written(entry, at),
        ties=tuple(each for each in ties if isinstance(each, NewTie)),
        ended=ended,
        aside=aside,
    )


def _written(entry: Mapping[str, Any], at: str) -> dict[str, Any]:
    """What `entry` writes of a model itself, as the file holds it."""
    written: dict[str, Any] = {}
    if field_models.NAME in entry:
        written[field_models.NAME] = words(entry, field_models.NAME, at)
    if field_models.KIND in entry:
        written[field_models.KIND] = _one_of(entry, field_models.KIND, field_models.KINDS, at)
    if field_models.COMPARED in entry:
        compared = entry[field_models.COMPARED]
        if not isinstance(compared, bool):
            raise Refused(f"{at}: `{field_models.COMPARED}` is `true` or `false`")
        written[field_models.COMPARED] = compared
    return written


def _tie(value: object, at: str) -> NewTie | EndedTie:
    new = (field_models.TIE, field_models.MODEL, field_models.SOURCES)
    entry = mapping(value, (*new, field_models.NUMBER, SET_ASIDE), at)
    if field_models.NUMBER in entry:
        if entry.keys() != {field_models.NUMBER, SET_ASIDE}:
            raise Refused(
                f"{at} names a tie there already, by its `{field_models.NUMBER}`, so beside it "
                f"stands only `{SET_ASIDE}`: a tie is never changed, and another, without a "
                f"`{field_models.NUMBER}`, takes its place"
            )
        aside = _aside(entry, at)
        if isinstance(aside.replaced_by, str):
            raise Refused(f"{at}: `{aside.replaced_by}` is no tie's number")
        return EndedTie(number(entry[field_models.NUMBER], at), aside)
    if SET_ASIDE in entry:
        raise Refused(f"{at} sets a tie aside without its `{field_models.NUMBER}`")
    without = (
        "a tie lists under `sources` the slug of each record of the product's evidence file whose "
        "passage says it. Where none does, leave the tie out"
    )
    return NewTie(
        tie=_one_of(entry, field_models.TIE, field_models.SAID_TIES, at),
        to=words(entry, field_models.MODEL, at),
        sources=tuple(sources(entry, at, without)),
    )


def _aside(entry: Mapping[str, Any], at: str) -> Aside:
    where = f"{at}, `{SET_ASIDE}`"
    said = mapping(entry[SET_ASIDE], (persons_yes.WHY, field_models.REPLACED_BY), where)
    instead = said.get(field_models.REPLACED_BY)
    if isinstance(instead, str) and one_line(instead):
        instead = one_line(instead)
    elif instead is not None or field_models.REPLACED_BY in said:
        instead = number(instead, f"{where}, `{field_models.REPLACED_BY}`")
    return Aside(words(said, persons_yes.WHY, where), instead)


def _one_of(entry: Mapping[str, Any], key: str, said: Mapping[str, str], at: str) -> str:
    """The value of `key`, one of those `said` puts in words. Raises Refused for any other."""
    value = entry.get(key)
    if not isinstance(value, str) or value not in said:
        named = "; ".join(f"`{each}`, {words}" for each, words in said.items())
        raise Refused(f"{at}: its `{key}` is none of these: {named}")
    return value
