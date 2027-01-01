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


def no_passages(product: str) -> NoReview:
    """That research kept no passage for `product`."""
    return NoReview(NO_SOURCE_KEPT, f"no source was kept: research quoted nothing for `{product}`")


def passages(root: Path, location: str, product: str) -> dict[str, Passage]:
    """The passages research kept for `product`, by their slugs, one at least. Raises NoReview where
    it kept none."""
    found = fact_passages.of_product(root, location, product)
    if not found:
        raise no_passages(product)
    return found


def refuse_unread(root: Path, product: str, unread: Mapping[str, str], on: str, how: str) -> None:
    """Stop where a real thing was not read for, one of those `unread`, each its name by its key:
    raises NoReview where reading for each was tried on the day `on` and gave nothing, and else
    Refused, with `how` to have them read, the command."""
    if not unread:
        return
    if (why := tried(root, product, unread, on)) is not None:
        raise why
    raise Refused(
        f"what research quoted was not read yet for {_named(unread)}, so there is nothing to judge "
        f"the words by: `{how}`"
    )


def tried(root: Path, product: str, unread: Mapping[str, str], on: str) -> NoReview | None:
    """That reading for each of `unread` was tried on the day `on` and gave nothing, with why; None
    where nobody tried for one of them."""
    failed = fact_readings.failed(root, product, on)
    if not unread or any(key not in failed for key in unread):
        return None
    first = failed[next(iter(unread))]
    words = f"what research quoted could not be read for {_named(unread)}: {first.words}"
    return NoReview(first.why, words)


def _named(unread: Mapping[str, str]) -> str:
    return ", ".join(f"`{each}`" for each in unread.values())
