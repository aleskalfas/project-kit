"""Where the review of a field place stands for the subjects one command has judged
(product-development DEC-017 points 3 and 4): the whole review as it would be kept, what it left
open, the lines the person reads, and the digest by which their yes is to just those."""

from __future__ import annotations

from dataclasses import dataclass

from _lib.common.model import Holdings
from _lib.common.plain_text import one_line
from _lib.real_use import drafts
from _lib.real_use.places import field_place_reviews
from _lib.real_use.places.field_place_reviews import Declined, NotReviewed
from _lib.real_use.places.review import place_findings, place_open_lines, place_whole_review
from _lib.real_use.places.review.place_findings import Findings
from _lib.real_use.places.review.place_subjects import Scope
from _lib.real_use.places.review.place_waiting import Waiting
from _lib.real_use.places.review.place_whole_review import Whole
from _lib.research.facts import fact_questions


@dataclass(frozen=True)
class State:
    """The review, `whole`, and its `findings`."""

    whole: Whole
    findings: Findings

    def lines(self, listed_by: str | None) -> list[str]:
        """What it says, all of it with None for the command that lists all, `listed_by`; and why
        each subject that could not be judged was not."""
        told = (
            place_open_lines.lines(self.findings, self.whole, listed_by=listed_by)
            if self.whole.judged
            else []
        )
        return [*told, *self.not_reviewed]

    @property
    def not_reviewed(self) -> list[str]:
        """Which subjects no review could be made of, and why, a line each."""
        missing = {each.number for each in self.whole.missing}
        tried = {each.number for each in self.whole.without} - missing
        return [
            f"Not reviewed: {one_line(each.name)}, since {each.instead.words}."
            for each in self.whole.review.of
            if each.thing in tried and isinstance(each.instead, NotReviewed)
        ]

    def digest(self, draft: str, listed_by: str) -> str:
        """The digest of what the person is shown: the draft, by its own digest, and the lines."""
        return drafts.digest([draft, *self.lines(listed_by)])


def of(held: Holdings, scope: Scope, waiting: Waiting, declined: Declined | None = None) -> State:
    """Where the review of the subjects of `scope` stands, by what waits and what `held` keeps. One
    nobody had judged is `declined`, where that is given."""
    kept = field_place_reviews.of(held, scope.place.id)
    return _of(held, scope, place_whole_review.of(scope, kept, waiting, declined))


def as_kept(held: Holdings, scope: Scope) -> State | None:
    """Where the kept review of the place of `scope` stands, None where it has none that judged
    anything."""
    kept = field_place_reviews.of(held, scope.place.id)
    if kept is None:
        return None
    whole = place_whole_review.as_kept(scope, kept)
    return _of(held, scope, whole) if whole.judged else None


def _of(held: Holdings, scope: Scope, whole: Whole) -> State:
    reviews = {
        each.id: review
        for each in scope.places
        if (review := field_place_reviews.of(held, each.id)) is not None
    }
    return State(whole, place_findings.of(scope, whole, reviews, fact_questions.by_name()))
