"""What was read of the real things a proposal shows (product-development DEC-015 points 3 and 4),
as the one judging run is given it: each thing once, whatever elements show it, and the answers to
it that still stand, numbered. Where nothing was read of a thing, it says how to have it read; where
no source was kept, or a reading was tried and gave nothing, that no review can be made, with
why."""

from __future__ import annotations

import shlex
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from _lib.common import model
from _lib.common.layout import evidence_of
from _lib.common.model import Holdings
from _lib.common.phrasing import count
from _lib.common.plain_text import one_line
from _lib.common.reading import as_text
from _lib.common.writes import Refused
from _lib.research.facts import fact_judging, fact_passages, fact_questions, fact_readings
from _lib.research.facts.fact_judging import Given, Meant
from _lib.research.facts.fact_limits import FactLimits
from _lib.research.facts.fact_passages import Passage
from _lib.research.facts.fact_readings import Reading
from _lib.sketches.requests.sketch_real_things import RealThing
from _lib.sketches.reviews import sketch_proposal
from _lib.sketches.reviews.sketch_proposal import Proposal

#: Why no review could be made where research kept no passage.
NO_SOURCE_KEPT = "no-source-kept"


class NoReview(Exception):
    """That no review can be made: why, by its name, and in the command's own words."""

    def __init__(self, why: str, words: str) -> None:
        super().__init__(words)
        self.why = why
        self.words = words


@dataclass(frozen=True)
class Read:
    """What the run is given of the things: each of them; the answers, and how many more were too
    many for one run; the address each passage they name is from; how many passages research kept
    for the product; and how many of these were read for every one of the things."""

    things: tuple[Meant, ...]
    answers: tuple[Given, ...]
    not_given: int
    sources: Mapping[str, str]
    passages: int
    passages_read: int


@dataclass
class _Shown:
    """A real thing with the elements that show it, and the models meant, each as prose says it."""

    name: str
    by: list[str] = field(default_factory=list)
    models: list[str] = field(default_factory=list)


def of(
    root: Path, held: Holdings, product: str, proposal: Proposal, limits: FactLimits, on: str
) -> Read:
    """What was read of the things of `proposal`, a request's of `product`, on the day `on`. Raises
    Refused where one was never read for, and NoReview where none can be."""
    passages = fact_passages.of_product(root, held.location, product)
    if not passages:
        raise NoReview(
            NO_SOURCE_KEPT, f"no source was kept: research quoted nothing for `{product}`"
        )
    readings = fact_readings.of_product(root, held.location, product)
    shown = _shown(held, proposal.things)
    _refuse_unread(root, product, shown, readings, on)
    suspect = fact_readings.addressing(readings, passages)
    every = _numbered([readings[key] for key in shown], passages, suspect)
    answers, not_given = fact_judging.fitting(every, limits)
    unread = {
        each.slug
        for key in shown
        for kind, questions in readings[key].asked.items()
        for each in readings[key].unread(kind, questions, passages)
    }
    return Read(
        things=tuple(
            Meant(
                name=each.name,
                purpose=readings[key].purpose,
                shown_by=tuple(each.by),
                models="; ".join(dict.fromkeys(each.models)) or None,
            )
            for key, each in shown.items()
        ),
        answers=tuple(answers),
        not_given=not_given,
        sources=_sources(root, held.location, product),
        passages=len(passages),
        passages_read=len(passages) - len(unread),
    )


def _shown(held: Holdings, things: Iterable[RealThing]) -> dict[str, _Shown]:
    found: dict[str, _Shown] = {}
    for each in things:
        shown = found.setdefault(fact_questions.key_of(each.name), _Shown(each.name))
        shown.by.append(sketch_proposal.shown_by(held, each))
        if each.models is not None:
            shown.models.append(each.models)
    return found


def _refuse_unread(
    root: Path,
    product: str,
    shown: Mapping[str, _Shown],
    readings: Mapping[str, Reading],
    on: str,
) -> None:
    """Refuse where a thing of `shown` has no reading: with why no review can be made, where one
    was tried for each today and gave nothing, or else with how to have them read."""
    unread = [key for key in shown if key not in readings]
    if not unread:
        return
    failed = fact_readings.failed(root, product, on)
    named = ", ".join(f"`{shown[key].name}`" for key in unread)
    if all(key in failed for key in unread):
        first = failed[unread[0]]
        raise NoReview(
            first.why, f"what research quoted could not be read for {named}: {first.words}"
        )
    things = " ".join(
        f'--thing {shlex.quote(shown[key].name)} "<what it is for>" worked|runs|neither'
        for key in unread
    )
    raise Refused(
        f"what research quoted was not read yet for {named}, so there is nothing to judge the "
        f"words by: `pkit product research read-passages {product} {things}`"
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
            yield Given(number, place, asked, answer, answer.passage in suspect)


def _sources(root: Path, location: str, product: str) -> dict[str, str]:
    """The address each passage research kept for `product` is from, by its slug."""
    records = model.evidence_records(root, evidence_of(location, product)) or {}
    return {
        slug: one_line(as_text(each.get("source_url")) or slug) for slug, each in records.items()
    }


def said(read: Read) -> str:
    """How a question says what the run is given."""
    things = ", ".join(f"`{each.name}`" for each in read.things)
    return f"{count(len(read.answers), 'answer', 'answers')} read for {things}"
