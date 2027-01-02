"""The passages research keeps, as the page of a sketch with its layers shows them
(product-development DEC-018 point 5): each with what was quoted of it marked, and none that
addresses an AI. Such a passage is held back whole, its page's title too, also where the review that
quoted it did not know that it does."""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path

from _lib.common.writes import Refused
from _lib.research.facts import fact_passages, fact_quoted, fact_readings
from _lib.research.facts.fact_findings import Quote
from _lib.research.facts.fact_passages import Passage
from _lib.research.facts.fact_quoted import Quoted


@dataclass(frozen=True)
class Passages:
    """A product's passages by their slugs, `kept`, and the slugs of those `addressing` an AI."""

    kept: Mapping[str, Passage] = field(default_factory=dict)
    addressing: frozenset[str] = frozenset()

    def holds_back(self, slugs: Collection[str]) -> bool:
        """Whether any passage of `slugs` addresses an AI."""
        return not self.addressing.isdisjoint(slugs)

    def shown(self, quotes: Iterable[Quote]) -> tuple[tuple[Quoted, ...], int]:
        """The passages `quotes` are from, as they are shown, and how many quotes are held back."""
        every = tuple(quotes)
        shown = [
            each
            for each in every
            if not each.addresses_an_ai and not self.holds_back(each.passages)
        ]
        return fact_quoted.of(shown, self.kept), len(every) - len(shown)


def of_product(root: Path, location: str, product: str) -> Passages:
    """Those of `product`. One with the words of a passage that a reading named as addressing an AI
    is as that one. Raises Refused where a reading cannot be read, since nothing then says which
    passages to hold back."""
    try:
        kept = fact_passages.of_product(root, location, product)
    except Refused:
        # The backbone's data validation says what is wrong with the file. The review's own quotes
        # stand in for its passages.
        return Passages()
    named = fact_readings.addressing(fact_readings.of_product(root, location, product), kept)
    words = {kept[slug].words for slug in named}
    return Passages(kept, frozenset(slug for slug, each in kept.items() if each.words in words))
