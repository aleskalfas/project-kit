"""What one judging run goes by (DEC-015 points 3 and 4): the real things a proposal shows, and the
answers their readings hold that still stand, numbered from 1, as many as one run takes; and what
whoever sees the review is told of them: the address each passage is from, and how many passages
research kept and how many were read."""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from _lib.common import model
from _lib.common.layout import evidence_of
from _lib.common.phrasing import count
from _lib.common.plain_text import one_line
from _lib.common.reading import as_text
from _lib.research.facts import fact_judging, fact_questions, fact_readings
from _lib.research.facts.fact_judging import Given, Meant
from _lib.research.facts.fact_passages import Passage
from _lib.research.facts.fact_readings import Reading


@dataclass(frozen=True)
class Basis:
    """What the run is given of the things: each of them; the answers, and how many more were too
    many for one run; the address each passage they name is from; how many passages research kept
    for the product; how many of these were read for every one of the things; and how many of those
    read may say more, since each gave as many answers as one run may."""

    things: tuple[Meant, ...]
    answers: tuple[Given, ...]
    not_given: int
    sources: Mapping[str, str]
    passages: int
    passages_read: int
    may_say_more: int

    @property
    def said(self) -> str:
        """How a question says it."""
        things = ", ".join(f"`{each.name}`" for each in self.things)
        return f"{count(len(self.answers), 'answer', 'answers')} read for {things}"


def of(
    root: Path,
    location: str,
    product: str,
    things: Sequence[Meant],
    readings: Mapping[str, Reading],
    passages: Mapping[str, Passage],
    answers_bytes: int,
) -> Basis:
    """What a run goes by that judges a proposal on `things`, by the `readings` of `product`, each
    by its thing's key, one for each of `things` among them, and the `passages` research keeps:
    `answers_bytes` of answers at the most."""
    of_these = [readings[fact_questions.key_of(each.name)] for each in things]
    suspect = fact_readings.addressing(readings, passages)
    answers, not_given = fact_judging.fitting(_numbered(of_these, passages, suspect), answers_bytes)
    unread = {
        each.slug
        for reading in of_these
        for kind, questions in reading.asked.items()
        for each in reading.unread(kind, questions, passages)
    }
    more = {slug for reading in of_these for slug in reading.may_say_more(passages)} - unread
    return Basis(
        things=tuple(things),
        answers=tuple(answers),
        not_given=not_given,
        sources=_sources(root, location, product),
        passages=len(passages),
        passages_read=len(passages) - len(unread),
        may_say_more=len(more),
    )


def _numbered(
    readings: Sequence[Reading], passages: Mapping[str, Passage], suspect: frozenset[str]
) -> Iterator[Given]:
    """The answers of `readings` that still stand, numbered from 1, each thing's together: those to
    its questions, in their order, then whatever else is said of it."""
    number = 0
    for place, reading in enumerate(readings, start=1):
        questions = {
            f"{kind}-{at}": words
            for kind, asked in reading.asked.items()
            for at, words in enumerate(asked, start=1)
        }
        order = {name: rank for rank, name in enumerate(questions)}
        standing = reading.standing(passages)
        for answer in sorted(standing, key=lambda a: order.get(a.question or "", len(order))):
            number += 1
            asked = questions.get(answer.question or "")
            title = passages[answer.passage].title
            yield Given(number, place, asked, answer, answer.passage in suspect, title)


def _sources(root: Path, location: str, product: str) -> dict[str, str]:
    """The address each passage research kept for `product` is from, by its slug."""
    records = model.evidence_records(root, evidence_of(location, product)) or {}
    return {
        slug: one_line(as_text(each.get("source_url")) or slug) for slug, each in records.items()
    }
