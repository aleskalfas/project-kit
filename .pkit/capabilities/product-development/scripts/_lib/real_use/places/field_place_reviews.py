"""The fact review of a field place as its file holds it (product-development DEC-017 point 7): for
the account and for each used thing, the latest verdict on each statement and mark, by the key of
what it judged (`field_place_keys`), with the passages that say it and the questions it answers;
what was left out; the questions nothing answers; the answers all that rests on; and how many
passages were read. Here it is read and written, and nothing is decided on it: how sure a statement
is, `field_place_sureness` works out."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common.model import Holdings
from _lib.common.writes import Files
from _lib.records.fingerprint import Fingerprint


@dataclass(frozen=True)
class SaidBy:
    """A passage that says a statement: its slug, its own words that do, of which of the statement's
    models it says so, by their ids, and whether it addresses an AI, so that it counts for
    nothing."""

    passage: str
    quote: str
    models: tuple[str, ...] = ()
    addresses_an_ai: bool = False


@dataclass(frozen=True)
class Verdict:
    """The verdict on one statement or mark: its number in the review; its part; the key of what was
    judged, None where the file holds none that can be read; the words, or the mark, the other of
    the two None; the verdict, one of `fact_verdicts`'; the passages it cites that say it, and the
    slugs of those that do not; the numbers of the answers it rests on; the digest of each statement
    it disagrees with; the skill's `questions` it answers, each as `worked-2`; and why."""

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
    return None


def put(files: Files, place_rel: str, review: PlaceReview) -> str:
    """Put `review` into `files`, in the file beside that of its place, `place_rel`, in the place of
    an earlier one, and return where it lies."""
    raise NotImplementedError
