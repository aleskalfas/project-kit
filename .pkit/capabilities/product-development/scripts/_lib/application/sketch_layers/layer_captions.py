"""A storyboard's captions as its page with layers reads them (product-development DEC-018 point 3):
without the frame's number, which that page says itself, and held against the words the request has
for the frame, which are what a review judged."""

from __future__ import annotations

import re

from _lib.common.plain_text import one_line


def without_its_number(caption: str, number: int) -> str:
    """`caption`, drawn at the frame `number`, without that number at its start. Another number,
    such as a year, is a word of it."""
    return one_line(re.sub(rf"^\s*0*{number}\.(?!\d)\s*", "", caption))


def says_the_same(caption: str, words: str) -> bool:
    """Whether `caption` is `words`, but for its capitals and a stop at its end."""
    return _told(caption) == _told(words)


def _told(words: str) -> str:
    return one_line(words).rstrip(" .").casefold()
