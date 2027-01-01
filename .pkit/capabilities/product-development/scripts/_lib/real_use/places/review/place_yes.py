"""The yes that what is judged of a field place runs under (product-development DEC-017 point 1;
DEC-015 point 8): the question names the most all its runs may cost, and as much for a second look
once what they find is mended, since only what changed is judged then. While that sum has room, a
later call goes on under it and asks nothing. Where it has none, the person is asked again."""

from __future__ import annotations

from collections.abc import Sequence

from _lib.common.phrasing import count
from _lib.common.plain_text import one_line
from _lib.real_use.places.review import place_read_for
from _lib.real_use.places.review.place_read_for import ReadFor
from _lib.real_use.places.review.place_ready import Ready
from _lib.real_use.places.review.place_subjects import Scope
from _lib.real_use.places.review.place_waiting import Which
from _lib.records import acting
from _lib.records.acting import Context
from _lib.research.facts import fact_limits, fact_yes
from _lib.research.facts.fact_limits import PlaceJudgingLimits
from _lib.research.facts.fact_yes import For, Yes

_NO_QUESTION = (
    "Nothing was judged. A yes answers the question before it, once, and no question that waits "
    "for one names as much as this. "
)


def given(
    ctx: Context,
    scope: Scope,
    which: Which,
    read: ReadFor,
    shares: Sequence[Sequence[Ready]],
    limits: PlaceJudgingLimits,
    *,
    decided: bool,
    anew: bool,
) -> Yes:
    """The yes to judge `shares`, each in a run: the one that stands, where what is left of its sum
    covers them, or a new one, always where `anew`. Raises acting.Asked where nobody can be asked,
    or `decided` answers no question that named the sum, and Refused where the person says no."""
    what, cents = _what(which), len(shares) * limits.cents
    stands = None if anew else fact_yes.standing(ctx.root, scope.product, what)
    if stands is not None and stands.covers(cents):
        return stands
    most = cents * (1 + limits.share_again)
    question = _question(scope, read, shares, most, limits)
    if not decided:
        # Kept first, so that the yes of somebody asked elsewhere answers this very question.
        fact_yes.asked(ctx.root, scope.product, what, most)
        acting.consent(ctx, question, decided)
    yes = fact_yes.given(ctx.root, scope.product, what, most)
    if yes is None:
        fact_yes.asked(ctx.root, scope.product, what, most)
        raise acting.Asked(f"{_NO_QUESTION}{question}")
    return yes


def end(ctx: Context, product: str, which: Which) -> None:
    """Have no later call go on under the yes that stands for `which`, once it is written."""
    if (yes := fact_yes.standing(ctx.root, product, _what(which))) is not None:
        yes.end()


def _what(which: Which) -> For:
    return (("judging a field place", which.name),)


def _question(
    scope: Scope,
    read: ReadFor,
    shares: Sequence[Sequence[Ready]],
    most: float,
    limits: PlaceJudgingLimits,
) -> str:
    ready = [each for share in shares for each in share]
    judged = sum(len(each.to_judge) for each in ready)
    answers = sum(len(each.basis.answers) for each in ready)
    unread = max(each.basis.passages - each.basis.passages_read for each in ready)
    named = ", ".join(f"`{one_line(each.subject.name)}`" for each in ready)
    statements = f"{count(judged, 'statement or mark', 'statements and marks')}, and "
    left = (
        f" Not read for some of them yet: up to {count(unread, 'passage', 'passages')} research "
        f"quoted, so something may be missing, and `pkit product research read-passages` reads on."
        if unread
        else ""
    )
    told = "".join(f"\n{line}" for line in place_read_for.told(scope, read))
    runs = count(len(shares), "run", "runs")
    question = (
        f"Have {statements if judged else ''}what is left out of {named}, judged against "
        f"{count(answers, 'answer', 'answers')} read for them? That takes {runs} of an agent and "
        f"costs at most {most / 100:.2f} US dollars in all, half of it for a second look once what "
        f"it finds is mended. One call may take up to {fact_limits.minutes(limits)} minutes. The "
        f"words of the place, and the passages it cites, go to the model's provider.{left}"
    )
    return f"{question}{told}"
