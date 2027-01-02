"""A storyboard's captions as its page with layers reads them (product-development DEC-018 point 3):
without the frame's number, which that page says itself, and held against the words the request has
for the frame, which are what a review judged."""

from __future__ import annotations

import re

from _lib.common.plain_text import one_line

#: Each curly quote, by the straight one that says the same.
_STRAIGHT = str.maketrans(
    {
        "\N{LEFT SINGLE QUOTATION MARK}": "'",
        "\N{RIGHT SINGLE QUOTATION MARK}": "'",
        "\N{LEFT DOUBLE QUOTATION MARK}": '"',
        "\N{RIGHT DOUBLE QUOTATION MARK}": '"',
    }
)

#: What closes a caption and says nothing. A question mark does: it makes what it closes a question.
_CLOSES = " .!\N{HORIZONTAL ELLIPSIS}"


def without_its_number(caption: str, number: int) -> str:
    """`caption`, drawn at the frame `number`, without that number at its start, as in `2.`, `2)`,
    `2:` or `Frame 2.`. Another number, such as a year, is a word of it, and so is one that goes on
    after its sign, such as a time."""
    return one_line(
        re.sub(rf"^\s*(?:frame\s+)?0*{number}[.):](?!\d)\s*", "", caption, flags=re.IGNORECASE)
    )


def says_the_same(caption: str, words: str) -> bool:
    """Whether `caption` is `words`, but for its capitals, the form of its quotes, and what closes
    it."""
    return _told(caption) == _told(words)


def _told(words: str) -> str:
    straight = one_line(words).translate(_STRAIGHT)
    # A stop stands on either side of a quote that closes with it.
    return re.sub(rf"[{re.escape(_CLOSES)}]+(?=[\"']*$)", "", straight).rstrip(_CLOSES).casefold()
