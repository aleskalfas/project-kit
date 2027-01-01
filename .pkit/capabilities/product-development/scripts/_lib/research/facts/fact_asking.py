"""The yes a call of the reading runs under (DEC-015 point 8): a new one, to the sum the command's
question names, or the one an earlier call left to go on under. A new sum always takes a question of
its own, so a call that goes on and finds no yes that covers it asks, and starts nothing."""

from __future__ import annotations

import math
from collections.abc import Iterable

from _lib.common.phrasing import count
from _lib.records import acting
from _lib.records.acting import Context
from _lib.research.facts import fact_plan, fact_yes
from _lib.research.facts.fact_call_lines import many
from _lib.research.facts.fact_limits import FactLimits
from _lib.research.facts.fact_plan import Wanted
from _lib.research.facts.fact_yes import Yes

# --- why nothing was read, before the question is asked anew --------------------------------------

_NO_QUESTION = (
    "Nothing was read. A yes answers the question before it, once, and no question that waits for "
    "one names as much as this. "
)
_NO_YES = "Nothing was read. No yes of yours to read for just these things stands any more. "
_USED_UP = "Nothing was read. What is left of the sum you said yes to covers no more. "


def new(ctx: Context, product: str, wanted: Wanted, limits: FactLimits, *, decided: bool) -> Yes:
    """A new yes to have what is `wanted` read, up to the sum the question names, under which what
    was given up on is tried again. Raises acting.Asked where nobody can be asked, or `decided`
    answers no question that named the sum, and Refused where the person says no."""
    question, cents = _question(product, wanted, limits)
    if not decided:
        if not ctx.terminal:
            raise _asked(ctx, product, wanted, limits)
        acting.consent(ctx, question, decided)
        fact_yes.asked(ctx.root, product, fact_yes.reading(wanted.things), cents)
    yes = fact_yes.given(ctx.root, product, fact_yes.reading(wanted.things), cents)
    if yes is None:
        raise _asked(ctx, product, wanted, limits, _NO_QUESTION)
    wanted.tries.try_again(wanted.things, wanted.passages.values())
    return yes


def going_on(ctx: Context, product: str, wanted: Wanted, limits: FactLimits) -> Yes:
    """The yes an earlier call left to go on under. Raises acting.Asked, with the question for a new
    one, where none stands for these things, or the one that does covers no run any more."""
    yes = fact_yes.standing(ctx.root, product, fact_yes.reading(wanted.things))
    if yes is None:
        raise _asked(ctx, product, wanted, limits, _NO_YES)
    if not yes.covers(fact_plan.planned(wanted, limits, anew=False).runs[0].cents(limits)):
        yes.end()
        raise _asked(ctx, product, wanted, limits, _USED_UP)
    return yes


def _asked(
    ctx: Context, product: str, wanted: Wanted, limits: FactLimits, why: str = ""
) -> acting.Asked:
    """That the person's word is needed, with the question, which then waits for its answer."""
    question, cents = _question(product, wanted, limits)
    fact_yes.asked(ctx.root, product, fact_yes.reading(wanted.things), cents)
    return acting.Asked(f"{why}{question}")


def _question(product: str, wanted: Wanted, limits: FactLimits) -> tuple[str, float]:
    """The question that takes the person's yes, and the most it may cost in all, in US cents, which
    is the sum up to which the yes covers the later calls too."""
    plan = fact_plan.planned(wanted, limits, anew=True)
    price = fact_plan.price(plan.runs, limits)
    # Rounded up, so that no less is said than it may take.
    dollars = math.ceil(round(price.cents, 3)) / 100
    of_all = f"the first {plan.in_the_sum} of " if plan.past else ""
    things = wanted.things
    others = [
        each.name for key, each in wanted.readings.items() if key not in {t.key for t in things}
    ]
    kept = f" Read before, under names of their own: {quoted(others)}." if others else ""
    question = (
        f"Have {of_all}{many(plan.passages)} that research quoted for `{product}` read for how "
        f"{quoted(each.name for each in things)} really {'was' if len(things) == 1 else 'were'}? "
        f"That costs at most {dollars:.2f} US dollars in all, with what may have to be read "
        f"again, and takes some {count(price.minutes, 'minute', 'minutes')}. The passages go to "
        f"the model's provider again.{_tried(wanted)}{kept}"
    )
    return question, price.cents


def _tried(wanted: Wanted) -> str:
    """That some of what is read was given up on before, since it may cost as much for nothing."""
    before = len(fact_plan.given_up(wanted))
    if not before:
        return ""
    return f" Tried before, twice, with no run that ended in its time: {many(before)} of them."


def quoted(names: Iterable[str]) -> str:
    return ", ".join(f"`{each}`" for each in names)
