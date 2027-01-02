"""What one run came to, as the review of each subject it judged (product-development DEC-017 points
2 and 7): its verdicts, with those that counted already, what is left out, the questions nothing
answers, and the answers all that rests on, whole, so that it points into no reading."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from _lib.real_use.places import field_place_pieces
from _lib.real_use.places.field_place_kept import LeftOut
from _lib.real_use.places.field_place_reviews import (
    Found,
    FoundLeftOut,
    NotReviewed,
    Reviewed,
    Verdict,
)
from _lib.real_use.places.review.place_case import Case, Line, Of
from _lib.real_use.places.review.place_subjects import Subject
from _lib.real_use.places.review.place_verdicts import Came, Judged
from _lib.research.facts import fact_questions, fact_reviews, fact_verdicts

#: The key of an answer's number, as a review's file holds it.
_NUMBER = fact_reviews.NUMBER


@dataclass(frozen=True)
class Tried:
    """What a command that had a subject judged came to: the `basis` of the subject as it was then;
    its review, or why there is none; of what is left out, by its number there, each that the person
    had left out knowingly; how many answers were too many for its run; how many passages may say
    more than was read; and how many things of the place its run was told the names of alone."""

    basis: str
    reviewed: Reviewed
    still: Mapping[int, LeftOut] = field(default_factory=dict)
    not_given: int = 0
    may_say_more: int = 0
    names_alone: int = 0

    @property
    def is_judged(self) -> bool:
        return self.reviewed.found is not None and self.reviewed.instead is None


def of_run(case: Case, came: Came, at: str) -> list[Tried]:
    """What the run that was given `case` `came` to, at the moment `at`, for each of its
    subjects."""
    return [_of_subject(case, each, came, at) for each in case.of]


def without(subject: Subject, why: NotReviewed, at: str) -> Tried:
    """That no review of `subject` could be made, and `why`."""
    return Tried(subject.basis, Reviewed(subject.number, subject.name, at, None, why))


def _of_subject(case: Case, of: Of, came: Came, at: str) -> Tried:
    ready, answers = of.ready, _Answers(case, of)
    digests = {line.number: line.said.key.sha256 for each in case.of for line in each.lines}
    verdicts = [
        _new(line, came.judged[line.number], answers, digests)
        if line.judged
        else _stood(line, ready.known[line.said.key].verdict, answers)
        for line in of.lines
    ]
    left_out, still = [], {}
    for each in sorted(came.left_out, key=lambda one: not one.misleads):
        if each.thing != of.number:
            continue
        number = len(left_out) + 1
        if each.known is not None:
            still[number] = ready.knowingly[each.known - 1]
        left_out.append(
            FoundLeftOut(
                number=number,
                part=each.part,
                question=each.question,
                says=each.says,
                misleads=each.misleads,
                how=each.how,
                answers=answers.numbers(each.answers),
            )
        )
    found = Found(
        kept=ready.basis.passages,
        read=ready.basis.passages_read,
        verdicts=tuple(verdicts),
        left_out=tuple(left_out),
        unanswered=_unanswered(of, verdicts),
        answers=answers.rested_on(),
    )
    reviewed = Reviewed(ready.subject.number, ready.subject.name, at, found)
    return Tried(
        basis=ready.subject.basis,
        reviewed=reviewed,
        still=still,
        not_given=ready.basis.not_given,
        may_say_more=ready.basis.may_say_more,
        names_alone=_names_alone(case),
    )


def _names_alone(case: Case) -> int:
    """Of how many used things of the place the run was told nothing but the name: neither judged in
    it, nor made of one it judged, at any depth, or the other way round."""
    judged = [each.ready.subject.thing for each in case.of if each.ready.subject.thing is not None]
    things = field_place_pieces.standing(case.scope.places)
    ids = {each.id for each in judged}
    told = ids | {piece.id for each in judged for piece in field_place_pieces.beneath(each, things)}
    return sum(
        each.id not in told
        and ids.isdisjoint(one.id for one in field_place_pieces.beneath(each, things))
        for each in case.scope.place.in_use
    )


def _new(line: Line, judged: Judged, answers: _Answers, digests: Mapping[int, str]) -> Verdict:
    """The verdict of the run on `line`."""
    said_by = {each.passage for each in judged.said_by}
    return _verdict(
        line,
        verdict=judged.verdict,
        said_by=judged.said_by,
        not_said_by=tuple(s.slug for s in line.said.sources if s.slug not in said_by),
        answers=answers.numbers(judged.answers),
        disagrees_with=tuple(dict.fromkeys(digests[each] for each in judged.disagrees_with)),
        questions=judged.questions,
        why=judged.why,
        level=judged.level,
        named=judged.named,
    )


def _stood(line: Line, stood: Verdict, answers: _Answers) -> Verdict:
    """The verdict on `line` that counted already."""
    return _verdict(
        line,
        verdict=stood.verdict,
        said_by=stood.said_by,
        not_said_by=stood.not_said_by,
        answers=answers.known(line),
        disagrees_with=stood.disagrees_with,
        questions=stood.questions,
        why=stood.why,
        level=stood.level,
        named=stood.named,
    )


def _verdict(line: Line, **held: Any) -> Verdict:
    return Verdict(
        number=line.number,
        part=line.said.part,
        judged=line.said.key,
        words=None if line.is_mark else line.said.words,
        mark=line.said.words if line.is_mark else None,
        **held,
    )


def _unanswered(of: Of, verdicts: Iterable[Verdict]) -> tuple[str, ...]:
    """The questions asked of a subject that nothing answers: no answer that counts, and no
    statement."""
    answered = {
        each.answer.question
        for each in of.answers
        if each.thing == of.number and not each.addresses_an_ai
    }
    answered |= {question for each in verdicts for question in each.questions}
    # A part that says something that holds answers what the place asks for it.
    own = fact_questions.PART if of.ready.subject.thing else fact_questions.ACCOUNT
    says = {each.part for each in verdicts if each.words and each.verdict == fact_verdicts.HOLDS}
    answered |= {
        f"{own}-{number}"
        for number, part in enumerate(fact_questions.OF_PLACE[own], start=1)
        if part in says
    }
    return tuple(each for each in of.ready.questions if each not in answered)


class _Answers:
    """The answers the review of one subject rests on, numbered from 1 as they are named: of those
    its run was given, and of those an earlier verdict rested on."""

    def __init__(self, case: Case, of: Of) -> None:
        self._given: dict[int, dict[str, Any]] = {}
        for each in case.of:
            basis = each.ready.basis
            numbers = {answer.number for answer in basis.answers}
            for entry in fact_reviews.rested_on(basis, numbers):
                self._given[each.answers_after + entry[_NUMBER]] = entry
        self._known = of.ready.known
        self._named: list[dict[str, Any]] = []

    def numbers(self, given: Iterable[int]) -> tuple[int, ...]:
        """The numbers, in the review, of the answers the run names by `given`."""
        return tuple(dict.fromkeys(self._number(self._given[each]) for each in given))

    def known(self, line: Line) -> tuple[int, ...]:
        """The numbers of the answers the verdict that counted already on `line` rests on."""
        held = self._known[line.said.key].answers
        return tuple(dict.fromkeys(self._number(dict(each)) for each in held))

    def rested_on(self) -> tuple[Mapping[str, Any], ...]:
        return tuple({_NUMBER: number, **each} for number, each in enumerate(self._named, start=1))

    def _number(self, answer: dict[str, Any]) -> int:
        bare = {key: value for key, value in answer.items() if key != _NUMBER}
        if bare not in self._named:
            self._named.append(bare)
        return self._named.index(bare) + 1
