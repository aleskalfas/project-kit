"""The words of a sentence as somebody wrote it, for what looks for a name in one: a word is what
stands between two spaces, without the signs around it, so a name is found in whole words alone and
`C/41` is another word than `C`."""

from __future__ import annotations

import re
import unicodedata

from _lib.common.plain_text import one_line

_APOSTROPHES = "'\N{RIGHT SINGLE QUOTATION MARK}"
_POSSESSIVE = re.compile(rf"[{_APOSTROPHES}]s\Z", re.IGNORECASE)


def of(text: str) -> list[str]:
    """The words of `text`, in order, as it writes them."""
    bare = (each.strip(_punctuation(each)) for each in one_line(text).split())
    return [each for each in bare if each]


def _punctuation(word: str) -> str:
    """The signs of `word` that are no part of it where they stand at its ends."""
    return "".join(each for each in word if each == "`" or unicodedata.category(each)[0] == "P")


def without_possessive(word: str) -> str:
    """`word` as it names its thing, such as `barista` for `barista's`."""
    return _POSSESSIVE.sub("", word)


def alike(word: str) -> str:
    """One spelling for `word` whatever its case, its accents and its apostrophes, to tell whether
    two are the same."""
    signs = unicodedata.normalize("NFKD", word.casefold())
    return "".join(
        each for each in signs if not unicodedata.combining(each) and each not in _APOSTROPHES
    )
