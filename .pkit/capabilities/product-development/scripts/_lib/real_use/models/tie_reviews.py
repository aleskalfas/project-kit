"""The fact review of a product's list of its field's models (product-development DEC-021 point 2):
beside the list, in `<product>--field-models.fact-review.yaml`, what the capability's fact reviewer,
an agent, found when it held each tie that says a model *is one of* another against the passages it
cites, or why none could be made. A verdict counts while the tie, what its two ends are and are
called, and the passages stay as they were judged (`Claim.key`)."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from functools import cached_property
from typing import Any

from _lib.common import ids, layout
from _lib.common.model import Holdings, Record
from _lib.common.plain_text import one_line
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.common.writes import Files
from _lib.records import fingerprint
from _lib.records.fingerprint import Fingerprint
from _lib.research.facts import fact_passages, fact_reviews, fact_verdicts

#: The keys of the file.
FIELD_MODELS = "field-models"
TIES = "ties"
MODEL = fact_reviews.MODEL
TIE = "tie"
SAID_BY = "said-by"

#: The verdicts there are on a tie, and those the file may hold.
ON_A_TIE = (
    fact_verdicts.CONTRADICTED,
    fact_verdicts.SAYS_MORE,
    fact_verdicts.NO_SOURCE,
    fact_verdicts.HOLDS,
)
_KEPT = (*ON_A_TIE, fact_verdicts.NOT_JUDGED)

_VERSION = 1


@dataclass(frozen=True)
class End:
    """One of the two models of a tie, as it is read: its id, its name and its kind."""

    id: str
    name: str
    kind: str


@dataclass(frozen=True)
class Claim:
    """What a tie claims, by the model that holds it and its number there: that `one` is one of
    `other`, by the `passages` it cites, each by its slug, with its words, None where research keeps
    no such passage."""

    model: str
    number: int
    one: End
    other: End
    passages: tuple[tuple[str, str | None], ...]

    @property
    def words(self) -> str:
        return f"{one_line(self.one.name)} is one of {one_line(self.other.name)}"

    @cached_property
    def key(self) -> Fingerprint:
        """What a verdict on it was given on."""
        content = {
            "one": [self.one.id, self.one.name, self.one.kind],
            "other": [self.other.id, self.other.name, self.other.kind],
            "passages": [
                {"passage": slug, "words": _plain(words)} for slug, words in sorted(self.passages)
            ],
        }
        return fingerprint.take({"of": "field-models:is-one-of", "content": content})


def _plain(words: str | None) -> str | None:
    """The words of a passage as every reader of it takes them."""
    return fact_passages.composed(one_line(words)) if words is not None else None


@dataclass(frozen=True)
class Quoted:
    """A passage that tells the tie: its slug, its own words that do, and whether it addresses an
    AI, so that it counts for nothing."""

    passage: str
    quote: str
    addresses_an_ai: bool = False


@dataclass(frozen=True)
class Found:
    """The verdict on a tie, one of `fact_verdicts`; the passages that tell it; and why."""

    verdict: str
    said_by: tuple[Quoted, ...] = ()
    why: str = ""


@dataclass(frozen=True)
class NotReviewed:
    """Why no review could be made, by its name and in the command's words."""

    why: str
    words: str


@dataclass(frozen=True)
class TieReviewed:
    """What the review holds of a tie, by the model that holds it and its number there: the moment;
    what was `judged`, and its words then; what was `found`, None where it was never judged; and why
    the latest try made no review, where it made none."""

    model: str
    number: int
    at: str
    judged: Fingerprint | None
    words: str
    found: Found | None
    instead: NotReviewed | None = None


def of(held: Holdings, list_id: str) -> tuple[TieReviewed, ...]:
    """What the review of the list `list_id` holds of each tie; nothing where it has none. What a
    hand edit gave another shape reads as not there, and the backbone's data validation says so."""
    record = held.models_reviews.get(list_id)
    entries = as_list(record.data.get(TIES)) if record is not None else ()
    return tuple(_read(as_mapping(each)) for each in entries)


def put(files: Files, list_id: str, list_rel: str, ties: Iterable[TieReviewed]) -> str:
    """Put the review of the list `list_id`, whose file is `list_rel`, into `files`, and return
    where it lies."""
    data = {
        "pkit_schema": layout.FIELD_MODELS_REVIEW,
        "schema_version": _VERSION,
        FIELD_MODELS: ids.reference(ids.FIELD_MODELS_NAMESPACE, list_id),
        TIES: [_written(each) for each in ties],
    }
    record = Record(layout.fact_review_path(list_rel), data)
    files.put(record.rel, record.data)
    return record.rel


def _read(entry: Mapping[str, Any]) -> TieReviewed:
    number = entry.get(TIE)
    none_made = as_mapping(entry.get(fact_reviews.NOT_REVIEWED))
    found = Found(
        verdict=_text(entry, fact_reviews.VERDICT),
        said_by=tuple(_quoted(as_mapping(each)) for each in as_list(entry.get(SAID_BY))),
        why=_text(entry, fact_reviews.WHY),
    )
    return TieReviewed(
        model=_text(entry, MODEL),
        number=number if isinstance(number, int) else 0,
        at=_text(entry, fact_reviews.AT),
        judged=fingerprint.read(entry.get(fact_reviews.JUDGED)),
        words=_text(entry, fact_reviews.WORDS),
        found=found if found.verdict in _KEPT else None,
        instead=(
            NotReviewed(_text(none_made, fact_reviews.WHY), _text(none_made, fact_reviews.WORDS))
            if none_made
            else None
        ),
    )


def _quoted(entry: Mapping[str, Any]) -> Quoted:
    return Quoted(
        passage=_text(entry, fact_reviews.PASSAGE),
        quote=_text(entry, fact_reviews.QUOTE),
        addresses_an_ai=entry.get(fact_reviews.ADDRESSES_AN_AI) is True,
    )


def _text(entry: Mapping[str, Any], key: str) -> str:
    return as_text(entry.get(key)) or ""


def _written(each: TieReviewed) -> dict[str, Any]:
    """`each` as the file holds it, without what holds nothing."""
    found, instead = each.found, each.instead
    data = {
        MODEL: each.model,
        TIE: each.number,
        fact_reviews.AT: each.at,
        fact_reviews.JUDGED: each.judged.as_data() if each.judged is not None else None,
        fact_reviews.WORDS: each.words,
        fact_reviews.VERDICT: found.verdict if found is not None else None,
        SAID_BY: [_quoted_data(one) for one in found.said_by] if found is not None else None,
        fact_reviews.WHY: found.why if found is not None else None,
        fact_reviews.NOT_REVIEWED: (
            {fact_reviews.WHY: instead.why, fact_reviews.WORDS: instead.words}
            if instead is not None
            else None
        ),
    }
    return {key: value for key, value in data.items() if value not in (None, "", [])}


def _quoted_data(each: Quoted) -> dict[str, Any]:
    return {
        fact_reviews.PASSAGE: each.passage,
        fact_reviews.QUOTE: each.quote,
        **({fact_reviews.ADDRESSES_AN_AI: True} if each.addresses_an_ai else {}),
    }
