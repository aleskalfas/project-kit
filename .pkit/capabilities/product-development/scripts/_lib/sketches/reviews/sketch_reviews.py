"""What the fact reviews of a sketch request say (product-development DEC-015 points 4, 5 and 7):
each what the capability's fact reviewer found when it held the request's words against what it had
read, or why no review could be made; the latest is the one that counts. `fact_reviews` makes one,
and `fact_findings` tells what it left open. Here stands what only a sketch asks of it: whether the
words it judged are still the request's, which findings take the person's why before the sketch is
drawn, and those whys. How reviews are kept is `sketch_review_files`'."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from _lib.common.model import Holdings
from _lib.common.reading import as_list, as_mapping, as_text
from _lib.research.facts import fact_findings, fact_reviews, fact_verdicts
from _lib.research.facts.fact_findings import Finding
from _lib.sketches.reviews.sketch_proposal import Proposal

#: The key a request's file of reviews holds them under.
REVIEWS = "reviews"

#: The findings against which a sketch is drawn only with the person's why (DEC-015 point 5).
_TAKE_A_WHY = frozenset(
    {fact_verdicts.CONTRADICTED, fact_findings.DISPUTED, fact_findings.MISLEADING}
)


@dataclass(frozen=True)
class Review:
    """One review of a request's words, as its file holds it."""

    data: Mapping[str, Any]

    @property
    def not_reviewed(self) -> str | None:
        """Why no review could be made, in the command's words; None where one was."""
        entry = as_mapping(self.data.get(fact_reviews.NOT_REVIEWED))
        return (as_text(entry.get(fact_reviews.WORDS)) or "") if entry else None

    @property
    def verdicts(self) -> Counter[str]:
        """How many claims have each verdict."""
        claims = map(as_mapping, as_list(self.data.get(fact_reviews.CLAIMS)))
        return Counter(str(each.get(fact_reviews.VERDICT)) for each in claims)

    @property
    def passages_kept(self) -> int:
        """How many passages research had kept for the product when it was made."""
        return self._count(fact_reviews.KEPT)

    @property
    def passages_not_read(self) -> int:
        """How many of those were not read for each of the real things."""
        return self._count(fact_reviews.KEPT) - self._count(fact_reviews.READ)

    @property
    def answers_not_given(self) -> int:
        """How many answers were too many for the one run."""
        return self._count(fact_reviews.NOT_GIVEN)

    @property
    def findings(self) -> list[Finding]:
        """What it left open, the worst first."""
        return fact_findings.of(self.data, _TAKE_A_WHY.__contains__)

    @property
    def unanswered(self) -> list[Finding]:
        """Each finding that takes the person's why and has none."""
        return [each for each in self.findings if each.needs_a_why and each.despite is None]

    def judged(self, proposal: Proposal) -> bool:
        """Whether the words it judged are those of `proposal`."""
        return proposal.matches(self.data.get(fact_reviews.JUDGED))

    def with_whys(self, whys: Mapping[str, Mapping[str, Any]]) -> Review:
        """This review, keeping `whys`, each the person's, with who and when, by the name of the
        finding they went on against."""

        def kept(key: str, prefix: str) -> list[dict[str, Any]]:
            return [
                {**each, **({fact_reviews.DESPITE: whys[name]} if name in whys else {})}
                for each in map(as_mapping, as_list(self.data.get(key)))
                for name in (fact_findings.name(prefix, each),)
            ]

        return Review(
            {
                **self.data,
                fact_reviews.CLAIMS: kept(fact_reviews.CLAIMS, fact_findings.CLAIM),
                fact_reviews.LEFT_OUT: kept(fact_reviews.LEFT_OUT, fact_findings.LEFT_OUT),
            }
        )

    def _count(self, key: str) -> int:
        number = as_mapping(self.data.get(fact_reviews.PASSAGES)).get(key)
        return number if isinstance(number, int) else 0


# --- a request's ---------------------------------------------------------------------------------


def of_request(held: Holdings, request_id: str) -> list[Review]:
    """The reviews of the request `request_id`, the latest last."""
    record = held.fact_reviews.get(request_id)
    entries = as_list(record.data.get(REVIEWS)) if record is not None else []
    return [Review(as_mapping(each)) for each in entries]


def latest(held: Holdings, request_id: str) -> Review | None:
    """The review of the request `request_id` that counts, None where it has none."""
    return next(reversed(of_request(held, request_id)), None)
