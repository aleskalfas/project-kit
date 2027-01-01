"""The escaper of words a person or an agent typed."""

from __future__ import annotations

_OPENING = "<!--"
_ESCAPED = "&lt;!--"


def escape(words: str) -> str:
    """``words`` with each opening of an HTML comment written as text, for a command to
    place in a note of its own: no reader, an older copy's among them, then finds a
    hidden line in them, in a code fence or out of one. The page shows the opening as it
    was typed, save in code, where it shows the escape."""
    return words.replace(_OPENING, _ESCAPED)
