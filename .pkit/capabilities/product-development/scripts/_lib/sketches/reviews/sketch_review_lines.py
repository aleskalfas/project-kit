"""How a fact review of a sketch request is told (product-development DEC-015 points 5 and 7): how
many claims held, what stayed open, the worst first, each with the words it rests on, and what the
review could not know; or that there is none, with why. `show`, the status, the commands that judge
and write a request, and the sketch explorer all tell it from here. An idea, and a request written
before anyone was asked, have no review and nothing is said of one."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from _lib.common import layout, model
from _lib.common.model import Holdings
from _lib.common.phrasing import count
from _lib.common.reading import as_text
from _lib.real_use.places import field_places
from _lib.research.facts import fact_findings, fact_reviews, fact_verdicts
from _lib.research.facts.fact_findings import Finding, Quote
from _lib.sketches import sketches
from _lib.sketches.requests import sketch_requests as requests
from _lib.sketches.reviews import sketch_proposal, sketch_reviews
from _lib.sketches.reviews.sketch_reviews import Review

#: What is said where a request holds neither a review nor why there is none.
NONE_KEPT = "no review is kept, nor why there is none"


def summary(review: Review) -> str:
    """What `review` came to, in a line: how many claims held, and how many findings of each kind,
    the worst first; or that the words were not reviewed, with why."""
    why = review.not_reviewed
    if why is not None:
        return f"not reviewed: {why}"
    verdicts = review.verdicts
    without = verdicts[fact_verdicts.OF_NO_REAL_THING]
    judged = verdicts.total() - without
    kinds: dict[str, int] = {}
    for each in review.findings:
        kinds[each.said] = kinds.get(each.said, 0) + 1
    said = [f"{verdicts[fact_verdicts.HOLDS]} of {count(judged, 'claim', 'claims')} held"]
    said += [f"{many} {kind}" for kind, many in kinds.items()]
    if without:
        sentences = count(without, "sentence", "sentences")
        they = "it says" if without == 1 else "they say"
        said.append(f"{sentences} not judged, since {they} nothing of a real thing")
    return "; ".join(said)


def finding_lines(finding: Finding, indent: str) -> list[str]:
    """What `finding` says, with the words it rests on under it, and why the person went on."""
    lines = [f"{indent}{finding.name}, {finding.told}"]
    lines += quote_lines(finding.quotes, f"{indent}  ")
    if finding.despite is not None:
        lines.append(f"{indent}  drawn all the same: {finding.despite}")
    return lines


def quote_lines(quotes: Iterable[Quote], indent: str) -> list[str]:
    """The words of the sources a finding rests on, a line each."""
    return [f"{indent}{_quoted(each)}" for each in quotes]


def _quoted(quote: Quote) -> str:
    of = f", of {quote.model}" if quote.model else ""
    suspect = ", a passage that addresses an AI" if quote.addresses_an_ai else ""
    return f"“{quote.quote}” ({quote.passage}{of}{suspect}; {quote.source})"


def review_lines(review: Review, indent: str = "", *, listed_by: str = "") -> list[str]:
    """What `review` says: what it came to, each finding, the worst first, and what it did not take
    in. Given the command that lists what is left out and misleads nobody, `listed_by`, no more is
    said of that than how much there is, and that command."""
    lines = [f"{indent}{summary(review)}"]
    unlisted = False
    for each in review.findings:
        if listed_by and each.kind == fact_findings.HARMLESS:
            unlisted = True
        else:
            lines += finding_lines(each, f"{indent}  ")
    if unlisted:
        lines.append(f"{indent}  what is left out and misleads nobody is not listed: {listed_by}")
    return [*lines, *not_taken_in(review.data, f"{indent}  ")]


def not_taken_in(review: Mapping[str, Any], indent: str) -> list[str]:
    """What of the passages research had quoted, and of the answers read, the review `review`
    did not take in; none where it took in all."""
    lines = []
    kept, read = (
        fact_reviews.how_many(review, key) for key in (fact_reviews.KEPT, fact_reviews.READ)
    )
    if kept > read:
        not_read = count(kept - read, "passage", "passages")
        lines.append(f"{indent}not read for it: {not_read} research had quoted")
    if many := fact_reviews.how_many(review, fact_reviews.MAY_SAY_MORE):
        more = count(many, "passage", "passages")
        lines.append(f"{indent}may say more than was read: {more}, each too full for one run")
    if many := fact_reviews.how_many(review, fact_reviews.NOT_GIVEN):
        not_given = count(many, "answer", "answers")
        lines.append(f"{indent}not weighed: {not_given}, too many for one run")
    return lines


# --- a request, and a product's sketches ----------------------------------------------------------


def request_lines(root: Path, held: Holdings, product: str, data: Mapping[str, Any]) -> list[str]:
    """The lines `show` gives the review of the request `data` of `product`, in the project at
    `root`; none for one that does not show how it was."""
    if requests.shows(data) != requests.HOW_IT_WAS:
        return []
    review = sketch_reviews.latest(held, str(data.get("id")))
    if review is None:
        return [f"  what the fact review found: not reviewed: {NONE_KEPT}"]
    lines = [f"  what the fact review found, {review.data.get(fact_reviews.AT, '')}:"]
    lines += review_lines(review, "    ")
    if newer := _newer(root, held, product, review):
        passages = count(newer, "passage", "passages")
        lines.append(f"    quoted by research since: {passages}")
    if requests.state(data) == requests.OPEN and _changed_since(root, held, product, data, review):
        lines.append(
            "    the words changed since, so no sketcher is started on them until they are judged "
            f"again: `pkit product sketch request judge {data.get('id')}`"
        )
    return lines


def _newer(root: Path, held: Holdings, product: str, review: Review) -> int:
    """How many passages more research keeps for `product` now than when `review` was made."""
    if review.not_reviewed is not None:
        return 0
    records = model.evidence_records(root, layout.evidence_of(held.location, product)) or {}
    now = sum(1 for each in records.values() if (as_text(each.get("excerpt")) or "").strip())
    return max(0, now - review.passages_kept)


def _changed_since(
    root: Path, held: Holdings, product: str, data: Mapping[str, Any], review: Review
) -> bool:
    read_by = field_places.around(root, held, product)
    proposal = sketch_proposal.of(held, product, data, read_by)
    return proposal is not None and not review.judged(proposal)


def unreviewed_lines(held: Holdings, product: str, indent: str) -> list[str]:
    """The lines that list the sketches of `product` whose latest version shows how it was and was
    not reviewed, each with why; none where each was (DEC-002 point 11)."""
    lines = []
    for sketch_id, record in sketches.of_product(held, product).items():
        request = sketches.request_of(held, sketches.latest(record.data))
        if request is None or requests.shows(request.data) != requests.HOW_IT_WAS:
            continue
        review = sketch_reviews.latest(held, str(request.data.get("id")))
        why = NONE_KEPT if review is None else review.not_reviewed
        if why is not None:
            lines.append(f"{indent}  {sketch_id}  {why}")
    head = f"{indent}sketches of how something real was, not reviewed against what research found:"
    return [head, *lines] if lines else []


def document(held: Holdings, data: Mapping[str, Any]) -> dict[str, Any] | None:
    """What the sketch explorer shows of the review of the request `data`: what it came to, and
    each finding with its words, why, the quotes it rests on and why the person went on; None for a
    request that does not show how it was."""
    if requests.shows(data) != requests.HOW_IT_WAS:
        return None
    review = sketch_reviews.latest(held, str(data.get("id")))
    if review is None:
        return {"said": f"not reviewed: {NONE_KEPT}", "findings": []}
    return {
        "said": summary(review),
        "findings": [
            {
                "said": each.said,
                "words": each.words,
                "why": each.why,
                "quotes": quotes_shown(each.quotes),
                "despite": each.despite,
            }
            for each in review.findings
        ],
    }


def quotes_shown(quotes: Iterable[Quote]) -> list[dict[str, Any]]:
    """The words of the sources a finding rests on, as the sketch explorer shows them."""
    return [{"quote": q.quote, "source": q.source, "model": q.model} for q in quotes]
