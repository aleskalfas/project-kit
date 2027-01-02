"""One subject of a field place made ready to be judged (product-development DEC-017 points 2 and
3): which of its statements and marks have no verdict yet that counts, and covers the level and the
used things they name, or one to give anew for a title the run was not given; the answers read for
it, what the person left out of it knowingly, and what an earlier look found."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from _lib.real_use.places.field_place_kept import LeftOut
from _lib.real_use.places.field_place_keys import Judgeable
from _lib.real_use.places.field_place_reviews import Reviewed, Verdict
from _lib.real_use.places.field_places import SAID
from _lib.real_use.places.review import place_subjects
from _lib.real_use.places.review.place_known import Known
from _lib.real_use.places.review.place_read_for import ReadFor
from _lib.real_use.places.review.place_subjects import Scope, Subject
from _lib.records.fingerprint import Fingerprint
from _lib.research.facts import fact_basis, fact_questions, fact_readings
from _lib.research.facts.fact_basis import Basis
from _lib.research.facts.fact_judging import Meant
from _lib.research.facts.fact_questions import Thing


@dataclass(frozen=True)
class Ready:
    """A subject to judge: `what` it was read for as; those of its statements and marks still `to
    judge`, and the verdicts `known` of the others; the answers, and how far its passages were read,
    its `basis`, whose things are it and then each thing set aside with it; the questions asked of
    it, in words, by their names; the slugs of the passages that address an AI; what the person left
    out of it `knowingly`; and what an earlier look found left out of it, a line each."""

    subject: Subject
    what: str
    to_judge: tuple[Judgeable, ...]
    known: Mapping[Fingerprint, Known]
    basis: Basis
    questions: Mapping[str, str]
    to_an_ai: frozenset[str]
    knowingly: tuple[LeftOut, ...]
    found_before: tuple[str, ...]


def of(
    root: Path,
    location: str,
    scope: Scope,
    read: ReadFor,
    subject: Subject,
    known: Mapping[Fingerprint, Known],
    before: Reviewed | None,
    answers_bytes: int,
) -> Ready:
    """`subject` made ready, by what was `read` for it, the verdicts `known` already, and what was
    found of it `before`, None for a first look, with `answers_bytes` of answers at the most."""
    names = [subject.name, *(each.name for each in subject.gone)]
    things = [_meant(name, read) for name in names]
    basis = fact_basis.of(
        root, location, scope.product, things, read.readings, scope.passages, answers_bytes
    )
    asked = read.readings[fact_questions.key_of(subject.name)].asked

    def stays(each: Judgeable, verdict: Verdict) -> bool:
        return place_subjects.stays(each, verdict, scope.passages)

    kept = subject.thing.kept if subject.thing is not None else scope.place.account.kept
    counting = {
        each.key: known[each.key]
        for each in subject.said
        if each.key in known and stays(each, known[each.key].verdict)
    }
    left_out = before.found.left_out if before is not None and before.found is not None else ()
    return Ready(
        subject=subject,
        what=things[0].what or "",
        to_judge=tuple(each for each in subject.said if each.key not in counting),
        known=counting,
        basis=basis,
        questions=Thing(subject.name, None, things[0].what, asked).questions,
        to_an_ai=fact_readings.addressing(read.readings, scope.passages),
        knowingly=kept.left_out,
        found_before=tuple(
            f"Left out of {SAID.get(each.part, each.part)}: {each.says}"
            for each in left_out
            if each.misleads
        ),
    )


def _meant(name: str, read: ReadFor) -> Meant:
    reading = read.readings[fact_questions.key_of(name)]
    return Meant(name=name, purpose=None, what=reading.what, shown_by=(), models=None)
