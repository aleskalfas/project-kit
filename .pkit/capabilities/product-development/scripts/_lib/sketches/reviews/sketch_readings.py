"""What was read of the real things a proposal shows (product-development DEC-015 points 3 and 4),
as the one judging run goes by it (`fact_basis`): each thing once, whatever elements show it. Where
nothing was read of a thing, it says how to have it read; where no source was kept, or a reading
was tried and gave nothing, that no review can be made, with why."""

from __future__ import annotations

import shlex
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from _lib.common.model import Holdings
from _lib.research.facts import fact_basis, fact_no_review, fact_questions, fact_readings
from _lib.research.facts.fact_basis import Basis
from _lib.research.facts.fact_judging import Meant
from _lib.research.facts.fact_readings import Reading
from _lib.sketches.requests.sketch_real_things import RealThing
from _lib.sketches.reviews import sketch_proposal
from _lib.sketches.reviews.sketch_proposal import Proposal


@dataclass
class _Shown:
    """A real thing with the elements that show it, and the models meant, each as prose says it."""

    name: str
    by: list[str] = field(default_factory=list)
    models: list[str] = field(default_factory=list)


def of(
    root: Path, held: Holdings, product: str, proposal: Proposal, answers_bytes: int, on: str
) -> Basis:
    """What was read of the things of `proposal`, a request's of `product`, on the day `on`, with
    `answers_bytes` of answers at the most. Raises Refused where one was never read for, and
    fact_no_review.NoReview where none can be."""
    passages = fact_no_review.passages(root, held.location, product)
    readings = fact_readings.of_product(root, held.location, product)
    shown = _shown(held, proposal.things)
    _refuse_unread(root, product, shown, readings, on)
    things = [
        Meant(
            name=each.name,
            purpose=readings[key].purpose,
            what=readings[key].what,
            shown_by=tuple(each.by),
            models="; ".join(dict.fromkeys(each.models)) or None,
        )
        for key, each in shown.items()
    ]
    location = held.location
    return fact_basis.of(root, location, product, things, readings, passages, answers_bytes)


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
    """Stop where a thing of `shown` has no reading, as `fact_no_review.refuse_unread` does."""
    unread = {key: each.name for key, each in shown.items() if key not in readings}
    things = " ".join(
        f'--thing {shlex.quote(name)} "<what it is for>" worked|runs|neither'
        for name in unread.values()
    )
    how = f"pkit product research read-passages {product} {things}"
    fact_no_review.refuse_unread(root, product, unread, on, how)
