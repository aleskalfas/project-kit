"""The yes that runs which judge go on under (product-development DEC-015 point 8), whatever they
judge: while the sum a yes named has room for them, a later call goes on under it and asks nothing.
Where it has none, the person is asked again, with what all may cost."""

from __future__ import annotations

from _lib.records import acting
from _lib.records.acting import Context
from _lib.research.facts import fact_yes
from _lib.research.facts.fact_yes import For, Yes

_NO_QUESTION = (
    "Nothing was judged. A yes answers the question before it, once, and no question that waits "
    "for one names as much as this. "
)


def given(
    ctx: Context,
    product: str,
    what: For,
    question: str,
    *,
    cents: float,
    most: float,
    decided: bool,
    anew: bool,
) -> Yes:
    """The yes to `what`, for `product`: the one that stands, where what is left of its sum covers
    `cents`, or a new one up to `most`, which `question` names, always where `anew`. Raises
    acting.Asked where nobody can be asked, or `decided` answers no question that named the sum, and
    Refused where the person says no."""
    stands = None if anew else fact_yes.standing(ctx.root, product, what)
    if stands is not None and stands.covers(cents):
        return stands
    if not decided:
        # Kept first, so that the yes of somebody asked elsewhere answers this very question.
        fact_yes.asked(ctx.root, product, what, most)
        acting.consent(ctx, question, decided)
    yes = fact_yes.given(ctx.root, product, what, most)
    if yes is None:
        fact_yes.asked(ctx.root, product, what, most)
        raise acting.Asked(f"{_NO_QUESTION}{question}")
    return yes


def end(ctx: Context, product: str, what: For) -> None:
    """Have no later call go on under the yes that stands for `what`."""
    if (yes := fact_yes.standing(ctx.root, product, what)) is not None:
        yes.end()
