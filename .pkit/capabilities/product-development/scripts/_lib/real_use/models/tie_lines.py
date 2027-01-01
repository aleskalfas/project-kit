"""How what the fact review says of the ties between a field's models is told (product-development
DEC-021 point 2): beside each tie, whether its passages tell it, with their words; and the ties it
goes against, or that nobody judged, as they wait for somebody."""

from __future__ import annotations

from collections.abc import Sequence

from _lib.common.phrasing import count
from _lib.common.plain_text import one_line
from _lib.real_use.models.field_models import FieldModels, Model, Tie
from _lib.real_use.models.tie_reviews import Claim, TieReviewed
from _lib.research.facts import fact_findings, fact_quote_lines, fact_verdicts
from _lib.research.facts.fact_findings import Quote

#: The verdicts that go against a tie: no passage it cites tells it.
AGAINST = (fact_verdicts.CONTRADICTED, fact_verdicts.SAYS_MORE, fact_verdicts.NO_SOURCE)

_AGAINST = {
    fact_verdicts.CONTRADICTED: "contested, a passage it cites denies it",
    fact_verdicts.SAYS_MORE: "contested, it says more than its passages tell",
    fact_verdicts.NO_SOURCE: "contested, no passage it cites tells it",
}


def beside(tie: Tie) -> str:
    """What the review says against `tie`, after two spaces and in brackets; empty where it says
    nothing against it."""
    return f"  ({_AGAINST[tie.judged]})" if tie.judged in _AGAINST else ""


def whole(models: FieldModels, each: Model, tie: Tie, indent: str) -> list[str]:
    """What the review says of `tie`, of the model `each` of `models`, with its words; none for a
    tie that is not judged by its passages, or that is set aside."""
    if (each.id, tie.number) not in {(one.model, one.number) for one in models.claims}:
        return []
    said = _AGAINST.get(tie.judged, fact_findings.SAID_OF.get(tie.judged, tie.judged))
    review = tie.review
    if review is None:
        return [f"{indent}its review: {said}"]
    return [f"{indent}its review: {said}{_why(review)}", *_quotes(tie, review, f"{indent}  ")]


def _why(review: TieReviewed) -> str:
    """Why, and why the latest try made none, where it made none."""
    told = [
        one_line(review.found.why) if review.found is not None else "",
        f"The latest try made no review: {review.instead.words}." if review.instead else "",
    ]
    said = " ".join(filter(None, told))
    return f". {said}" if said else ""


def _quotes(tie: Tie, review: TieReviewed, indent: str) -> list[str]:
    addresses = {each.slug: each.address for each in tie.sources}
    found = review.found.said_by if review.found is not None else ()
    quotes = (
        Quote("", q.quote, q.passage, addresses.get(q.passage, ""), None, q.addresses_an_ai)
        for q in found
    )
    return fact_quote_lines.of(quotes, indent)


def judged_lines(models: FieldModels, claims: Sequence[Claim]) -> list[str]:
    """What the review of `models` says of each of `claims`, what is open first, then how many of
    them hold."""
    ties = {(each.id, tie.number): (each, tie) for each in models.models for tie in each.ties}
    found = [
        (claim, *ties[claim.model, claim.number])
        for claim in claims
        if (claim.model, claim.number) in ties
    ]
    opened = sorted(
        (each for each in found if each[2].judged != fact_verdicts.HOLDS),
        key=lambda each: fact_verdicts.WORST_FIRST.index(each[2].judged),
    )
    lines = ["What is open, the worst first:" if opened else "Nothing is open."]
    for claim, each, tie in opened:
        lines.append(f"  tie {tie.number} of `{each.id}`: {claim.words}")
        lines += whole(models, each, tie, "    ")
    hold = count(len(found) - len(opened), "tie holds", "ties hold")
    return [*lines, f"  {hold}."]


def waiting(models: FieldModels) -> str | None:
    """How many of the *is one of* ties of `models` the review goes against, and how many nobody
    judged; None where neither is."""
    ties = {(each.id, tie.number): tie.judged for each in models.models for tie in each.ties}
    judged = [ties[claim.model, claim.number] for claim in models.claims]
    against = sum(each in AGAINST for each in judged)
    unjudged = judged.count(fact_verdicts.NOT_JUDGED)
    said = [
        *([f"{against} contested"] if against else []),
        *([f"{unjudged} not judged"] if unjudged else []),
    ]
    return f"of the ties that say what is one of what: {'; '.join(said)}" if said else None
