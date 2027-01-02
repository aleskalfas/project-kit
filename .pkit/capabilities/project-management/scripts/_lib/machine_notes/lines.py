"""The reader of lines, which knows fenced code."""

from __future__ import annotations

from dataclasses import dataclass

# Both forms, since a test may put `_lib` itself on the import path.
try:
    from _lib.body_rules import numbered_lines_outside_fences
except ImportError:  # pragma: no cover
    from body_rules import numbered_lines_outside_fences  # type: ignore[no-redef]


@dataclass(frozen=True)
class Line:
    """One line of a text: its index, its words, and whether a fenced code block
    holds it, a fence's own lines included."""

    index: int
    text: str
    fenced: bool


def read_lines(text: str, *, in_list_items: bool = False) -> tuple[Line, ...]:
    """Every line of ``text`` in order. A fence never closed holds nothing, as
    ``body_rules.lines_outside_fences`` reads it. With ``in_list_items``, a fence nested
    in a list item is read as ``body_rules.numbered_lines_outside_fences`` reads it."""
    outside = {
        index for index, _line in numbered_lines_outside_fences(text, in_list_items=in_list_items)
    }
    return tuple(
        Line(index, line, index not in outside) for index, line in enumerate(text.splitlines())
    )
