"""Having the words of a sketch of how something real was judged, before it is drawn
(product-development DEC-015 points 4, 5 and 8): the one run is asked about with what it may cost,
is given the proposal, what was read of its real things, what an agent saw in the pictures it names
and, once the words were mended, what the run before found; and its answer becomes a review. Where
no run could be made, or one gave nothing, the review says so, with why, in words of this module's
own and nobody else's. Nothing is written here: whoever asked keeps the review."""

from __future__ import annotations

import math
from collections.abc import Iterator
from pathlib import Path

from _lib.common.model import Holdings
from _lib.common.phrasing import count
from _lib.common.plain_text import one_line
from _lib.common.writes import Refused
from _lib.real_use import kept_pictures
from _lib.records import acting
from _lib.records.acting import Context
from _lib.records.shaping import shaping
from _lib.research.facts import (
    fact_findings,
    fact_judging,
    fact_limits,
    fact_reviews,
    fact_verdicts,
)
from _lib.research.facts.fact_basis import Basis
from _lib.research.facts.fact_judging import Case, Manner, NotJudged, Seen
from _lib.research.facts.fact_limits import FactLimits
from _lib.sketches.reviews import sketch_readings
from _lib.sketches.reviews.sketch_proposal import Proposal
from _lib.sketches.reviews.sketch_readings import NoReview
from _lib.sketches.reviews.sketch_reviews import Review

#: How the words of a sketch are judged: by what somebody who sees only the drawing would believe,
#: and the worst verdict on a claim stands (DEC-015 point 4). The examples are of no field the
#: judging is tried on.
OF_A_SKETCH = Manner(
    shown_as="Drawn as",
    proposal="the proposal for a drawing of them",
    comes_of="the drawing",
    meets="sees only the drawing, frame by frame",
    misleads=(
        "It misleads where they would take the very thing that is drawn to work, run or be "
        "otherwise than the answers say. Say a loom's pedal is drawn up, then down, and an answer "
        "says that it rests halfway too: they take it for a thing with two places, so it misleads. "
        "That there was another way beside the one drawn, or an exception to it, misleads nobody, "
        "unless the drawing says or shows that there was none. Say one weaver at the loom is "
        "drawn, and answers say that some wove without a pedal, and that nobody wove on feast "
        "days: nobody is misled about the loom they see."
    ),
    resolve=fact_verdicts.worst,
)


def judged(
    ctx: Context,
    held: Holdings,
    product: str,
    proposal: Proposal,
    before: Review | None,
    *,
    decided: bool,
) -> Review:
    """The review of `proposal`, a request's of `product`, made by one run on the person's yes to
    what it may cost, given what the review `before` found, None for a first one. Says aloud what of
    the run's answer was dropped. Raises Refused where a real thing was never read for, or the run
    was interrupted, and acting.Asked where the yes is missing. Hold no lock: a run takes long."""
    limits = fact_limits.read()
    at, words = shaping.written(ctx.moment), proposal.fingerprint().as_data()
    try:
        most = limits.judging.answers_bytes
        basis = sketch_readings.of(ctx.root, held, product, proposal, most, ctx.on.isoformat())
        case = _case(ctx.root, held, proposal, basis, before)
        acting.consent(ctx, _question(case, basis, limits), decided)
        verdicts = fact_judging.judge(ctx.root, case, limits, OF_A_SKETCH)
    except NoReview as exc:
        return Review(fact_reviews.none_made(at, words, exc.why, exc.words))
    except NotJudged as exc:
        if exc.told:
            print(one_line(exc.told), file=ctx.err)
        return Review(fact_reviews.none_made(at, words, exc.why, str(exc)))
    except KeyboardInterrupt as exc:
        raise Refused("interrupted, so the words were not judged, and nothing was kept") from exc
    if verdicts.dropped:
        why = "; ".join(f"{many} {each}" for each, many in verdicts.dropped.most_common())
        ctx.say(f"Dropped {verdicts.dropped.total()} of what the run said: {why}.")
    return Review(fact_reviews.made(at, words, basis, verdicts))


def _case(
    root: Path, held: Holdings, proposal: Proposal, basis: Basis, before: Review | None
) -> Case:
    """What the run is given. Of the review `before` it gets what may still be a fault: what is
    left out and misleads nobody is none."""
    found = before.findings if before is not None else []
    return Case(
        things=basis.things,
        answers=basis.answers,
        pictures=tuple(_seen(root, held, proposal)),
        ideas=proposal.ideas,
        claims=proposal.claims,
        found_before=tuple(each.told for each in found if each.kind != fact_findings.HARMLESS),
    )


def _seen(root: Path, held: Holdings, proposal: Proposal) -> Iterator[Seen]:
    """What an agent saw in each picture the proposal names that one looked at."""
    kept = kept_pictures.named(root, held, proposal.pictures)
    for picture_id, picture in kept.items():
        if picture.seen:
            yield Seen(picture_id, tuple(f"{each.what}: {each.words}" for each in picture.seen))


def _question(case: Case, basis: Basis, limits: FactLimits) -> str:
    """The question that takes the person's yes to the run, with what it may cost at most."""
    judging = limits.judging
    minutes = math.ceil((judging.seconds + judging.ending) / 60)
    pictures = ", and what an agent saw in its pictures" if case.pictures else ""
    unread = basis.passages - basis.passages_read
    left = (
        f" Not read for them yet: {count(unread, 'passage', 'passages')} research quoted, so "
        f"something may be missing. `pkit product research read-passages` reads on."
        if unread
        else ""
    )
    return (
        f"Have the words of this sketch, {count(len(case.claims), 'claim', 'claims')}, judged "
        f"against the {basis.said}? That takes one run of an agent, about "
        f"{judging.cents / 100:.2f} US dollars at the most, and some "
        f"{count(minutes, 'minute', 'minutes')} at the most. The words, the answers with their "
        f"quotes{pictures} go to the model's provider.{left}"
    )
