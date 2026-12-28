"""The short names the sketch explorer lists a thing by, where its file holds only longer words
(product-development DEC-007 point 6; DEC-008 point 1): cut between words, never inside one. The
words stand whole on the thing's own page."""

from __future__ import annotations

import re

#: The longest name of a view, and of a record known by a sentence, in characters.
_OF_A_VIEW = 45
_OF_A_SENTENCE = 80

#: Where a clause ends, the full stop of an abbreviation such as `e.g.` ending none, and what may
#: stand before the name of what a view shows, and between it and the words that follow.
_CLAUSE_ENDS = re.compile(r"(?:[,;:]|(?<!\.\w)\.)(?=\s|$)")
_ARTICLE = r"(?:(?:the|a|an)\s+)?"
_PARTED = r"(?:\s-\s|[\s,;:.–—])+"


def of_view(kept_as: str | None, shows: str | None, element: str | None) -> str | None:
    """The name of a view, which its list gives under its element: the short name `kept_as`, which
    the person gave it, or the first clauses of what it `shows`, without the name of the `element`
    they begin with; None where it has no words."""
    if kept_as:
        return kept_as.replace("-", " ")
    words = " ".join((shows or "").split())
    if element:
        named = re.escape(element.replace("-", " "))
        words = re.sub(rf"^{_ARTICLE}{named}{_PARTED}(?=\w)", "", words, flags=re.IGNORECASE)
    ends = [each.start() for each in _CLAUSE_ENDS.finditer(words)]
    fits = [end for end in (*ends, len(words)) if 0 < end <= _OF_A_VIEW]
    return words[: fits[-1]] if fits else _cut(words, _OF_A_VIEW)


def of_sentence(words: str | None) -> str | None:
    """The name of a record that is known by the sentence `words`; None where it has none."""
    return _cut(" ".join((words or "").split()), _OF_A_SENTENCE)


def _cut(words: str, most: int) -> str | None:
    """As many whole `words` as `most` characters hold, the mark that some are left out among
    them."""
    if len(words) <= most:
        return words or None
    whole = words[:most].rpartition(" ")[0] or words[: most - 1]
    return f"{whole.rstrip(',;:. ')}…"
