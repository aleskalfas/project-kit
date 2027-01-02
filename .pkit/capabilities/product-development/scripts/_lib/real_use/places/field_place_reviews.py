"""The fact review of a field place as its file holds it (product-development DEC-017 point 7): for
the account and for each used thing, the latest verdict on each statement and mark, by the key of
what it judged (`field_place_keys`), with the passages that say it, whether it is said of the
right level, which of the used things it names they mean, and the questions it answers;
what was left out; the questions nothing answers; the answers all that rests on; and how many
passages were read. Here it is read and written, and nothing is decided on it: how sure a statement
is, `field_place_sureness` works out."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common import ids, layout
from _lib.common.model import Holdings, Record
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.common.writes import Files
from _lib.real_use.places import field_place_kept
from _lib.records import fingerprint
from _lib.records.fingerprint import Fingerprint
from _lib.research.facts import fact_reviews

_VERSION = 1

#: The keys of the file, and of what it holds of the account and of each used thing. Those it shares
#: with the other fact reviews are `fact_reviews`', and those of the person's whys
#: `field_place_kept`'s.
PLACE = "place"
OF = "of"
USED_THING = "used-thing"
NAME = "name"
AT = fact_reviews.AT
BY = field_place_kept.BY
PASSAGES = fact_reviews.PASSAGES
KEPT = fact_reviews.KEPT
READ = fact_reviews.READ
VERDICTS = "verdicts"
LEFT_OUT = fact_reviews.LEFT_OUT
UNANSWERED = "unanswered"
ANSWERS = fact_reviews.ANSWERS
DECLINED = "declined"

#: The keys of a verdict.
NUMBER = fact_reviews.NUMBER
PART = field_place_kept.PART
JUDGED = fact_reviews.JUDGED
WORDS = fact_reviews.WORDS
MARK = field_place_kept.MARK
VERDICT = fact_reviews.VERDICT
SAID_BY = "said-by"
NOT_SAID_BY = "not-said-by"
DISAGREES_WITH = "disagrees-with"
QUESTIONS = "questions"
WHY = fact_reviews.WHY
MODELS = field_place_kept.MODELS
USED_THINGS = field_place_kept.USED_THINGS
LEVEL = "level"

#: The title the run was given of a passage's page, and what says that this, not the passage, names
#: the models.
TITLE = "title"
MODELS_BY = "models-by"

#: Whether a statement is said of what its source speaks of (DEC-021 point 2): of just that, of
#: more, as of all oil lamps where the source speaks of one, or of less.
RIGHT = "right"
TOO_GENERAL = "too-general"
TOO_NARROW = "too-narrow"
LEVELS = (RIGHT, TOO_GENERAL, TOO_NARROW)


@dataclass(frozen=True)
class SaidBy:
    """A passage that says a statement: its slug, its own words that do, of which of the statement's
    models it says so, by their ids, whether it addresses an AI, so that it counts for nothing,
    which of the used things the statement names it means, by their ids, the `title` the run was
    given of its page, empty where it was given none, and whether it is that which names the models,
    `by_title`, and not the passage."""

    passage: str
    quote: str
    models: tuple[str, ...] = ()
    addresses_an_ai: bool = False
    used_things: tuple[str, ...] = ()
    title: str = ""
    by_title: bool = False


@dataclass(frozen=True)
class NamedJudged:
    """The verdict on one used thing a statement names, by its id and the name it had then: whether
    the passages that say the statement mean that thing, *says more* where they do not; and why."""

    used_thing: str
    name: str
    verdict: str
    why: str = ""


@dataclass(frozen=True)
class Verdict:
    """The verdict on one statement or mark: its number in the review; its part; the key of what was
    judged, None where the file holds none that can be read; the words, or the mark, the other of
    the two None; the verdict, one of `fact_verdicts`'; the passages it cites that say it, and the
    slugs of those that do not; the numbers of the answers it rests on; the digest of each statement
    it disagrees with; the skill's `questions` it answers, each as `worked-2`; why; whether it is
    said of the right `level`, one of `LEVELS`, and the verdict on each used thing it `named`, None
    and none where the reviewer gave none."""

    number: int
    part: str
    judged: Fingerprint | None
    words: str | None
    mark: str | None
    verdict: str
    said_by: tuple[SaidBy, ...] = ()
    not_said_by: tuple[str, ...] = ()
    answers: tuple[int, ...] = ()
    disagrees_with: tuple[str, ...] = ()
    questions: tuple[str, ...] = ()
    why: str = ""
    level: str | None = None
    named: tuple[NamedJudged, ...] = ()


@dataclass(frozen=True)
class FoundLeftOut:
    """What the answers say and the place lacked: its number, the part that lacked it, the question
    it answers, None where it answers none, what the answers say, in the reviewer's words, whether
    it misleads, how, and the numbers of the answers."""

    number: int
    part: str
    question: str | None
    says: str
    misleads: bool
    how: str
    answers: tuple[int, ...]


@dataclass(frozen=True)
class Found:
    """What a review found: how many passages research had `kept` for the product, and how many were
    `read` for the thing; its verdicts; what was left out; the questions nothing answers; and the
    answers it rests on, each as the file holds it."""

    kept: int
    read: int
    verdicts: tuple[Verdict, ...]
    left_out: tuple[FoundLeftOut, ...] = ()
    unanswered: tuple[str, ...] = ()
    answers: tuple[Mapping[str, Any], ...] = ()


@dataclass(frozen=True)
class NotReviewed:
    """Why no review could be made, by its name and in the command's words."""

    why: str
    words: str


@dataclass(frozen=True)
class Declined:
    """That the person wanted no review: who said so, and the moment."""

    by: str
    moment: str


@dataclass(frozen=True)
class Reviewed:
    """What a review holds of one used thing, by its number, or of the account, None: its name, or
    the place's, as it was then; the moment; what was `found`, None where it was never judged; and,
    where the latest try made no review, or the person wanted none, that."""

    thing: int | None
    name: str
    at: str
    found: Found | None
    instead: NotReviewed | Declined | None = None


@dataclass(frozen=True)
class PlaceReview:
    """The review of the field place `place`, by its id."""

    place: str
    of: tuple[Reviewed, ...]


def of(held: Holdings, place_id: str) -> PlaceReview | None:
    """The review of the field place `place_id`, None where it has none. What a hand edit gave
    another shape reads as not there, and the backbone's data validation says so."""
    record = held.place_reviews.get(place_id)
    if record is None:
        return None
    entries = map(as_mapping, as_list(record.data.get(OF)))
    return PlaceReview(place_id, tuple(map(of_entry, entries)))


def verdicts(held: Holdings, place_id: str) -> dict[Fingerprint, Verdict]:
    """Each verdict of the review of the field place `place_id`, by the key of what it judged,
    whether or not it counts; none where the place has no review."""
    review = of(held, place_id)
    found = [each.found for each in review.of if each.found is not None] if review else []
    return {
        verdict.judged: verdict
        for each in found
        for verdict in each.verdicts
        if verdict.judged is not None
    }


def put(files: Files, place_rel: str, review: PlaceReview) -> str:
    """Put `review` into `files`, in the file beside that of its place, `place_rel`, in the place of
    an earlier one, and return where it lies."""
    written = record(place_rel, review)
    files.put(written.rel, written.data)
    return written.rel


def record(place_rel: str, review: PlaceReview) -> Record:
    """The file `review` is written as, beside that of its place, `place_rel`."""
    data = {
        "pkit_schema": layout.FIELD_PLACE_REVIEW,
        "schema_version": _VERSION,
        PLACE: ids.reference(ids.FIELD_PLACE_NAMESPACE, review.place),
        OF: [entry_of(each) for each in review.of],
    }
    return Record(layout.fact_review_path(place_rel), data)


# --- read ----------------------------------------------------------------------------------------


def of_entry(entry: Mapping[str, Any]) -> Reviewed:
    """What the file holds of one used thing, or of the account, as `entry`."""
    return Reviewed(
        thing=_number(entry.get(USED_THING)),
        name=_text(entry, NAME),
        at=_text(entry, AT),
        found=_found(entry) if VERDICTS in entry else None,
        instead=_instead(entry),
    )


def _instead(entry: Mapping[str, Any]) -> NotReviewed | Declined | None:
    if none_made := as_mapping(entry.get(fact_reviews.NOT_REVIEWED)):
        return NotReviewed(_text(none_made, WHY), _text(none_made, WORDS))
    declined = as_mapping(entry.get(DECLINED))
    return Declined(_text(declined, BY), _text(declined, AT)) if declined else None


def _found(entry: Mapping[str, Any]) -> Found:
    passages = as_mapping(entry.get(PASSAGES))
    return Found(
        kept=_number(passages.get(KEPT)) or 0,
        read=_number(passages.get(READ)) or 0,
        verdicts=tuple(_verdict(as_mapping(each)) for each in as_list(entry.get(VERDICTS))),
        left_out=tuple(_left_out(as_mapping(each)) for each in as_list(entry.get(LEFT_OUT))),
        unanswered=_texts(entry, UNANSWERED),
        answers=tuple(as_mapping(each) for each in as_list(entry.get(ANSWERS))),
    )


def _verdict(entry: Mapping[str, Any]) -> Verdict:
    return Verdict(
        number=_number(entry.get(NUMBER)) or 0,
        part=_text(entry, PART),
        judged=fingerprint.read(entry.get(JUDGED)),
        words=as_text(entry.get(WORDS)),
        mark=as_text(entry.get(MARK)),
        verdict=_text(entry, VERDICT),
        said_by=tuple(_said_by(as_mapping(each)) for each in as_list(entry.get(SAID_BY))),
        not_said_by=_texts(entry, NOT_SAID_BY),
        answers=_numbers(entry, ANSWERS),
        disagrees_with=_texts(entry, DISAGREES_WITH),
        questions=_texts(entry, QUESTIONS),
        why=_text(entry, WHY),
        level=level if (level := _text(entry, LEVEL)) in LEVELS else None,
        named=tuple(_named(as_mapping(each)) for each in as_list(entry.get(USED_THINGS))),
    )


def _named(entry: Mapping[str, Any]) -> NamedJudged:
    return NamedJudged(
        used_thing=_text(entry, USED_THING),
        name=_text(entry, NAME),
        verdict=_text(entry, VERDICT),
        why=_text(entry, WHY),
    )


def _said_by(entry: Mapping[str, Any]) -> SaidBy:
    return SaidBy(
        passage=_text(entry, fact_reviews.PASSAGE),
        quote=_text(entry, fact_reviews.QUOTE),
        models=_texts(entry, MODELS),
        addresses_an_ai=entry.get(fact_reviews.ADDRESSES_AN_AI) is True,
        used_things=_texts(entry, USED_THINGS),
        title=_text(entry, TITLE),
        by_title=entry.get(MODELS_BY) == TITLE,
    )


def _left_out(entry: Mapping[str, Any]) -> FoundLeftOut:
    return FoundLeftOut(
        number=_number(entry.get(NUMBER)) or 0,
        part=_text(entry, PART),
        question=as_text(entry.get(fact_reviews.QUESTION)),
        says=_text(entry, fact_reviews.SAYS),
        misleads=entry.get(fact_reviews.MISLEADS) is True,
        how=_text(entry, fact_reviews.HOW),
        answers=_numbers(entry, ANSWERS),
    )


def _text(entry: Mapping[str, Any], key: str) -> str:
    return as_text(entry.get(key)) or ""


def _texts(entry: Mapping[str, Any], key: str) -> tuple[str, ...]:
    return tuple(each for each in as_list(entry.get(key)) if isinstance(each, str))


def _numbers(entry: Mapping[str, Any], key: str) -> tuple[int, ...]:
    found = (_number(each) for each in as_list(entry.get(key)))
    return tuple(each for each in found if each is not None)


def _number(value: object) -> int | None:
    return value if isinstance(value, int) and not isinstance(value, bool) else None


# --- written -------------------------------------------------------------------------------------


def entry_of(each: Reviewed) -> dict[str, Any]:
    """`each` as the file holds it."""
    return {
        **({USED_THING: each.thing} if each.thing is not None else {}),
        NAME: each.name,
        AT: each.at,
        **(_found_data(each.found) if each.found is not None else {}),
        **(_instead_data(each.instead) if each.instead is not None else {}),
    }


def _instead_data(instead: NotReviewed | Declined) -> dict[str, Any]:
    if isinstance(instead, Declined):
        return {DECLINED: {BY: instead.by, AT: instead.moment}}
    return {fact_reviews.NOT_REVIEWED: {WHY: instead.why, WORDS: instead.words}}


def _found_data(found: Found) -> dict[str, Any]:
    return {
        PASSAGES: {KEPT: found.kept, READ: found.read},
        VERDICTS: [_verdict_data(each) for each in found.verdicts],
        LEFT_OUT: [_left_out_data(each) for each in found.left_out],
        **({UNANSWERED: list(found.unanswered)} if found.unanswered else {}),
        ANSWERS: [dict(each) for each in found.answers],
    }


def _verdict_data(each: Verdict) -> dict[str, Any]:
    return _filled(
        {
            NUMBER: each.number,
            PART: each.part,
            JUDGED: each.judged.as_data() if each.judged is not None else None,
            WORDS: each.words,
            MARK: each.mark,
            VERDICT: each.verdict,
            SAID_BY: [_said_by_data(one) for one in each.said_by],
            NOT_SAID_BY: list(each.not_said_by),
            ANSWERS: list(each.answers),
            DISAGREES_WITH: list(each.disagrees_with),
            QUESTIONS: list(each.questions),
            WHY: each.why,
            LEVEL: each.level,
            USED_THINGS: [_named_data(one) for one in each.named],
        }
    )


def _named_data(each: NamedJudged) -> dict[str, Any]:
    return _filled(
        {USED_THING: each.used_thing, NAME: each.name, VERDICT: each.verdict, WHY: each.why}
    )


def _said_by_data(each: SaidBy) -> dict[str, Any]:
    return _filled(
        {
            fact_reviews.PASSAGE: each.passage,
            fact_reviews.QUOTE: each.quote,
            TITLE: each.title,
            MODELS: list(each.models),
            MODELS_BY: TITLE if each.by_title else None,
            USED_THINGS: list(each.used_things),
            fact_reviews.ADDRESSES_AN_AI: each.addresses_an_ai or None,
        }
    )


def _left_out_data(each: FoundLeftOut) -> dict[str, Any]:
    return _filled(
        {
            NUMBER: each.number,
            PART: each.part,
            fact_reviews.QUESTION: each.question,
            fact_reviews.SAYS: each.says,
            fact_reviews.MISLEADS: each.misleads,
            fact_reviews.HOW: each.how,
            ANSWERS: list(each.answers),
        }
    )


def _filled(data: Mapping[str, Any]) -> dict[str, Any]:
    """`data` without each key that holds nothing."""
    return {key: value for key, value in data.items() if value not in (None, "", [])}
