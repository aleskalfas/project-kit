"""Having the ties between a product's field models judged (product-development DEC-021 point 2):
each that says a model *is one of* another and has no verdict that counts, or, `again`, each, is
held against the passages it cites, shared over runs of the fact reviewer, on the person's yes to
what they may cost. What a run came to is kept beside the list as soon as it ended, so that a
later call goes on from there. Nobody is asked whether to keep it, since what an agent found is
no judgement of the person's."""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field

from _lib.common import ids, looking_run, numbering, writes
from _lib.common.looking_run import NO_TIME
from _lib.common.phrasing import count
from _lib.common.plain_text import one_line
from _lib.common.writes import Files, Refused
from _lib.real_use.models import field_models, tie_case, tie_reviews, tie_verdicts
from _lib.real_use.models.field_models import FieldModels
from _lib.real_use.models.tie_reviews import Claim, Found, NotReviewed, TieReviewed
from _lib.real_use.models.tie_verdicts import Came
from _lib.records import acting, recording
from _lib.records.acting import Context
from _lib.records.shaping import shaping
from _lib.research.facts import (
    fact_limits,
    fact_no_review,
    fact_passages,
    fact_run,
    fact_sum,
    fact_verdicts,
)
from _lib.research.facts.fact_limits import FactLimits, PlaceJudgingLimits
from _lib.research.facts.fact_passages import Passage
from _lib.research.facts.fact_reviewer import NotPaid, NotRead
from _lib.research.facts.fact_run import NotJudged
from _lib.research.facts.fact_yes import For

#: What the write of a review is, for a location that nothing records yet.
_SAVES = "a review of the ties between field models"
_NO_PASSAGE = "the product's evidence file holds none of the passages it cites"


@dataclass
class Call:
    """What one call came to: the ties it was `to_judge`; those `without` a review, since none could
    be made; and those `left` for a later call."""

    to_judge: tuple[Claim, ...]
    without: list[Claim] = field(default_factory=list)
    left: list[Claim] = field(default_factory=list)


def read(ctx: Context, product: str) -> FieldModels:
    """The list of `product` as it is kept now, with its review. Raises Refused where it keeps
    none."""
    held = recording.held(Files(ctx.root, writes.for_writing(ctx.root)))
    recording.product_held(held, product)
    models = field_models.of_product(ctx.root, held, product)
    if models.rel is None:
        raise Refused(
            f"`{product}` keeps no list of its field's models: write one first, "
            f"`pkit product models draft {product}`"
        )
    return models


def open_claims(models: FieldModels, *, again: bool) -> tuple[Claim, ...]:
    """Those of the ties of `models` that are to be judged."""
    judged = {
        (each.id, tie.number)
        for each in models.models
        for tie in each.ties
        if tie.judged != fact_verdicts.NOT_JUDGED
    }
    return tuple(each for each in models.claims if again or (each.model, each.number) not in judged)


def judge(
    ctx: Context, product: str, claims: tuple[Claim, ...], *, decided: bool, again: bool
) -> Call:
    """Have `claims`, ties of `product`, judged. Says aloud what was dropped and what was kept.
    Raises Refused where the call was interrupted, and acting.Asked where the yes is missing. Hold
    no lock: the runs take long."""
    limits = fact_limits.read()
    its = limits.place_judging
    location = Files(ctx.root, writes.for_writing(ctx.root)).location
    passages = fact_passages.of_product(ctx.root, location, product)
    call = Call(claims)
    bare = [each for each in claims if not tie_case.cited([each], passages)]
    shares = tie_case.shared([each for each in claims if each not in bare], passages, its)
    if shares:
        cents = len(shares) * its.cents
        question = _question([each for share in shares for each in share], len(shares), cents, its)
        yes = fact_sum.given(
            ctx,
            product,
            _what(product),
            question,
            cents=cents,
            most=cents,
            decided=decided,
            anew=again,
        )
        _run(ctx, product, shares, passages, yes.pay, call, limits)
    if bare:
        reason = NotReviewed(fact_no_review.NO_SOURCE_KEPT, _NO_PASSAGE)
        _keep(ctx, product, {each: reason for each in bare})
        call.without += bare
    if not call.left:
        fact_sum.end(ctx, product, _what(product))
    return call


def _what(product: str) -> For:
    return (("judging the ties of field models", product),)


def _question(claims: Sequence[Claim], runs: int, cents: float, limits: PlaceJudgingLimits) -> str:
    named = "; ".join(each.words for each in claims)
    return (
        f"Have {count(len(claims), 'tie', 'ties')} judged against the passages they cite: {named}? "
        f"That takes {count(runs, 'run', 'runs')} of an agent and costs at most "
        f"{cents / 100:.2f} US dollars in all. One call may take up to "
        f"{fact_limits.minutes(limits)} minutes. The names of the models, and the passages the "
        f"ties cite, go to the model's provider."
    )


def _run(
    ctx: Context,
    product: str,
    shares: Sequence[tuple[Claim, ...]],
    passages: Mapping[str, Passage],
    pay: Callable[[float], bool],
    call: Call,
    limits: FactLimits,
) -> None:
    """Have as many of `shares` judged as the call has time for, each in a run that `pay` pays for,
    and keep what each came to."""
    its = limits.place_judging
    by = time.monotonic() + its.call

    def one(claims: tuple[Claim, ...]) -> Came:
        if not looking_run.has_whole_time(by, its):
            raise NotJudged(NO_TIME)
        if not pay(its.cents):
            raise NotPaid
        code = fact_passages.new_code()
        return fact_run.judged(
            ctx.root,
            {tie_case.FILE: tie_case.text(claims, passages, code)},
            tie_case.brief(claims, passages, limits),
            by,
            its,
            lambda answer: tie_verdicts.read(answer, code, claims, passages, limits),
        )

    def keep(number: int, came: Came) -> None:
        for line in fact_run.dropped_lines(came.dropped):
            ctx.say(line)
        _keep(ctx, product, dict(zip(shares[number], came.found, strict=True)))

    try:
        missing = looking_run.at_once(dict(enumerate(shares)), one, its.at_once, keep, NotRead)
    except KeyboardInterrupt as exc:
        raise Refused(
            "interrupted. What the runs that ended came to is kept: give the same command again to "
            "go on"
        ) from exc
    for number, why in missing.items():
        if why.why == NO_TIME or isinstance(why, NotPaid):
            call.left += shares[number]
            continue
        if why.told:
            print(one_line(why.told), file=ctx.err)
        reason = NotReviewed(why.why, str(why))
        _keep(ctx, product, {each: reason for each in shares[number]})
        call.without += shares[number]


def _keep(ctx: Context, product: str, came: Mapping[Claim, Found | NotReviewed]) -> None:
    """Write what `came` of each tie beside the list, for those that stand as they were judged. What
    the review held of them before goes, but a verdict that still counts stays where a later try
    made none."""
    at, list_id = shaping.written(ctx.moment), ids.field_models_id(product)
    with numbering.locked(ctx.root):
        files = Files(ctx.root, writes.recorded_alone(ctx.root, _SAVES))
        held = recording.held(files)
        models = field_models.of_product(ctx.root, held, product)
        stand = {(each.model, each.number): each.key for each in models.claims}
        kept = {(each.model, each.number): each for each in tie_reviews.of(held, list_id)}
        put = 0
        for claim, found in came.items():
            place = (claim.model, claim.number)
            if stand.get(place) != claim.key:
                continue
            before = kept.get(place)
            kept[place] = _reviewed(claim, found, before, at)
            put += 1
        if models.rel is None or not put:
            ctx.say("The ties changed while they were judged, so nothing of that is kept.")
            return
        # What is said of a tie the list lacks by now says nothing more.
        ties = [each for place, each in sorted(kept.items()) if place in stand]
        rel = tie_reviews.put(files, list_id, models.rel, ties)
        acting.content(ctx, files, f"Kept the review of {count(put, 'tie', 'ties')}: `{rel}`.")


def _reviewed(
    claim: Claim, came: Found | NotReviewed, before: TieReviewed | None, at: str
) -> TieReviewed:
    found = came if isinstance(came, Found) else None
    if found is None and before is not None and before.judged == claim.key:
        found = before.found
    instead = came if isinstance(came, NotReviewed) else None
    return TieReviewed(claim.model, claim.number, at, claim.key, claim.words, found, instead)
