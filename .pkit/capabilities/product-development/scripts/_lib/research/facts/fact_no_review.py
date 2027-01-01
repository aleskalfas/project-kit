"""When nothing can be held against what was read, whatever it is (DEC-015 points 5 and 8): where
research kept no passage, or a reading tried today gave nothing. Only a command says so, from what
it tried itself. Where nobody tried to read yet, a review can still be made, so that is refused with
how to have the passages read."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from _lib.common.writes import Refused
from _lib.research.facts import fact_passages, fact_readings
from _lib.research.facts.fact_passages import Passage

#: Why no review could be made where research kept no passage.
NO_SOURCE_KEPT = "no-source-kept"


class NoReview(Exception):
    """That no review can be made: why, by its name, and in the command's own words."""

    def __init__(self, why: str, words: str) -> None:
        super().__init__(words)
        self.why = why
        self.words = words


def passages(root: Path, location: str, product: str) -> dict[str, Passage]:
    """The passages research kept for `product`, by their slugs, one at least. Raises NoReview where
    it kept none."""
    found = fact_passages.of_product(root, location, product)
    if not found:
        raise NoReview(
            NO_SOURCE_KEPT, f"no source was kept: research quoted nothing for `{product}`"
        )
    return found


def refuse_unread(root: Path, product: str, unread: Mapping[str, str], on: str, how: str) -> None:
    """Stop where a real thing was not read for, one of those `unread`, each its name by its key:
    raises NoReview where reading for each was tried on the day `on` and gave nothing, and else
    Refused, with `how` to have them read, the command."""
    if not unread:
        return
    failed = fact_readings.failed(root, product, on)
    named = ", ".join(f"`{each}`" for each in unread.values())
    if all(key in failed for key in unread):
        first = failed[next(iter(unread))]
        raise NoReview(
            first.why, f"what research quoted could not be read for {named}: {first.words}"
        )
    raise Refused(
        f"what research quoted was not read yet for {named}, so there is nothing to judge the "
        f"words by: `{how}`"
    )
