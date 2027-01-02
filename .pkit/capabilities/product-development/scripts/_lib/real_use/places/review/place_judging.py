"""Having what a field place says judged (product-development DEC-017 points 1 to 3): what has no
review yet is shared over runs, no thing split; the person is asked with what that may cost; as many
runs go as one call has time for, and what each came to is kept as soon as it ended, so that a later
call goes on from there. Where no review can be made, why is kept in its place, from what was tried
here. Nothing of the project is written."""

from __future__ import annotations

import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace

from _lib.common import looking_run
from _lib.common.looking_run import NO_TIME, TIMED_OUT
from _lib.common.model import Holdings
from _lib.common.plain_text import one_line
from _lib.common.writes import Refused
from _lib.real_use.places import field_place_of_models, field_place_reviews
from _lib.real_use.places.field_place_reviews import NotReviewed
from _lib.real_use.places.review import (
    place_brief,
    place_case,
    place_file,
    place_known,
    place_read_for,
    place_ready,
    place_shares,
    place_tried,
    place_verdicts,
    place_waiting,
    place_yes,
)
from _lib.real_use.places.review.place_case import Case
from _lib.real_use.places.review.place_ready import Ready
from _lib.real_use.places.review.place_subjects import Scope, Subject
from _lib.real_use.places.review.place_tried import Tried
from _lib.real_use.places.review.place_verdicts import Came
from _lib.real_use.places.review.place_waiting import Waiting, Which
from _lib.records.acting import Context
from _lib.records.shaping import shaping
from _lib.research.facts import fact_limits, fact_passages, fact_readings, fact_run
from _lib.research.facts.fact_limits import FactLimits, PlaceJudgingLimits
from _lib.research.facts.fact_reviewer import NotPaid, NotRead
from _lib.research.facts.fact_run import NotJudged


@dataclass
class Call:
    """What one call came to: whether `nothing` was left to judge, so that it started no run; the
    subjects `left` for a later one; and the names of those whose earlier review stands, since none
    could be made once more."""

    nothing: bool = False
    left: list[Subject] = field(default_factory=list)
    stands: list[str] = field(default_factory=list)


def judge(
    ctx: Context, held: Holdings, scope: Scope, which: Which, *, decided: bool, again: bool
) -> Call:
    """Have the subjects of `scope` judged that no review waits for in `which`, or, `again`, each of
    them. Says aloud what of the answers was dropped. Raises Refused where a thing was never read
    for, or the call was interrupted, and acting.Asked where the yes is missing. Hold no lock: the
    runs take long."""
    limits, waiting = fact_limits.read(), place_waiting.read(ctx.root, which)
    todo = [
        each
        for each in scope.subjects
        if again or not _is_judged(each, waiting.judged(each.basis), scope)
    ]
    if not todo:
        return Call(nothing=True)
    on, at = ctx.on.isoformat(), shaping.written(ctx.moment)
    readings = fact_readings.of_product(ctx.root, held.location, scope.product)
    wanted = replace(scope, subjects=tuple(todo))
    read = place_read_for.of(ctx.root, wanted, readings, on, limits)
    without = [
        place_tried.without(each, read.without[each.number], at)
        for each in todo
        if each.number in read.without
    ]
    if not read.subjects:
        return _ended(ctx, which, waiting, Call(), without)
    ready = _ready(ctx, held, scope, read, waiting, limits.place_judging, again=again)
    shares = place_shares.shared(scope, ready, _alone(waiting), limits.place_judging)
    yes = place_yes.given(
        ctx, wanted, which, read, shares, limits.place_judging, decided=decided, anew=again
    )
    if again:
        place_waiting.once_more(ctx.root, which, (each.basis for each in read.subjects))
    call = _ended(ctx, which, waiting, Call(), without)
    return _run(ctx, which, scope, shares, yes.pay, call, at, limits)


def _is_judged(subject: Subject, tried: Tried | None, scope: Scope) -> bool:
    """Whether `subject` was judged as it stands, as what was `tried` of it tells, None for nothing,
    and no verdict of that is to be given anew."""
    if tried is None or tried.reviewed.found is None:
        return False
    verdicts = {each.judged: each for each in tried.reviewed.found.verdicts}
    return not any(
        field_place_of_models.is_to_judge_anew(each, verdicts[each.key], scope.passages)
        for each in subject.said
        if each.key in verdicts
    )


def _ready(
    ctx: Context,
    held: Holdings,
    scope: Scope,
    read: place_read_for.ReadFor,
    waiting: Waiting,
    limits: PlaceJudgingLimits,
    *,
    again: bool,
) -> list[Ready]:
    """The subjects that were `read` for, each made ready. A verdict of the kept or the waiting
    review on words that stand counts, but where its subject is judged `again`, or passages were
    added since."""
    kept = field_place_reviews.of(held, scope.place.id)
    reviewed = [
        *(kept.of if kept is not None else ()),
        *(each.reviewed for each in waiting.tried.values()),
    ]
    found: list[Ready] = []
    for subject in read.subjects:
        earlier = [each for each in reviewed if each.thing == subject.number and each.found]
        known = place_known.verdicts(
            each
            for each in earlier
            if not again
            and subject.basis not in waiting.once_more
            and each.found is not None
            and each.found.kept == len(scope.passages)
        )
        before = earlier[-1] if earlier else None
        ready = place_ready.of(
            *(ctx.root, held.location, scope, read, subject, known, before, limits.file_bytes)
        )
        found.append(place_shares.fitted(scope, ready, limits))
    return found


def _alone(waiting: Waiting) -> set[str]:
    """The bases of the subjects whose run did not end in its time, so that each goes alone."""
    return {
        basis
        for basis, each in waiting.tried.items()
        if isinstance(each.reviewed.instead, NotReviewed) and each.reviewed.instead.why == TIMED_OUT
    }


def _run(
    ctx: Context,
    which: Which,
    scope: Scope,
    shares: Sequence[Sequence[Ready]],
    pay: Callable[[float], bool],
    call: Call,
    at: str,
    limits: FactLimits,
) -> Call:
    """Have as many of `shares` judged as the call has time for, each in a run that `pay` pays
    for."""
    its = limits.place_judging
    cases = {number: place_case.of(scope, share) for number, share in enumerate(shares)}
    by = time.monotonic() + its.call

    def one(case: Case) -> Came:
        if not looking_run.has_whole_time(by, its):
            raise NotJudged(NO_TIME)
        if not pay(its.cents):
            raise NotPaid
        code = fact_passages.new_code()
        return fact_run.judged(
            ctx.root,
            {place_file.FILE: place_file.text(case, code)},
            place_brief.text(case, limits),
            by,
            its,
            lambda answer: place_verdicts.read(answer, code, case, limits),
        )

    def keep(number: int, came: Came) -> None:
        place_waiting.add(ctx.root, which, place_tried.of_run(cases[number], came, at))
        for line in fact_run.dropped_lines(came.dropped):
            ctx.say(line)

    waiting = place_waiting.read(ctx.root, which)
    try:
        missing = looking_run.at_once(cases, one, its.at_once, keep, NotRead)
    except KeyboardInterrupt as exc:
        raise Refused(
            "interrupted. What the runs that ended came to is kept: give the same command again to "
            "go on"
        ) from exc
    return _ended(ctx, which, waiting, call, _without(ctx, cases, missing, call, at))


def _without(
    ctx: Context, cases: Mapping[int, Case], missing: Mapping[int, NotRead], call: Call, at: str
) -> list[Tried]:
    """Why each subject of a run that gave nothing has no review. One no run was started for is left
    to a later call."""
    found: list[Tried] = []
    for number, why in missing.items():
        subjects = [each.ready.subject for each in cases[number].of]
        if why.why == NO_TIME or isinstance(why, NotPaid):
            call.left += subjects
            continue
        if why.told:
            print(one_line(why.told), file=ctx.err)
        reason = NotReviewed(why.why, str(why))
        found += [place_tried.without(each, reason, at) for each in subjects]
    return found


def _ended(
    ctx: Context, which: Which, before: Waiting, call: Call, without: Sequence[Tried]
) -> Call:
    """Keep why some have no review, and name those whose earlier one stands."""
    if without:
        place_waiting.add(ctx.root, which, without)
    for each in without:
        stood = before.tried.get(each.basis)
        if stood is not None and stood.is_judged:
            call.stands.append(each.reviewed.name)
    return call
