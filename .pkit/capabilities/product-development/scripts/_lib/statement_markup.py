"""What a part of a field place holds, as each page that shows one writes it (DEC-012 points 2 and
6): a statement with those it holds for and how many sources it has, and the mark of a part that
holds nothing."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from _lib import field_places
from _lib.field_places import Cited, Part, Statement
from _lib.page_text import line
from _lib.record_lines import count

#: What each mark looks like in the style. A part with none is not written yet.
_LOOKS = {field_places.NOT_FOUND: "not-found", field_places.DOES_NOT_APPLY: "does-not-apply"}


def look(part: Part[Any]) -> str:
    """What a part that holds nothing looks like in the style."""
    return f"mark {_LOOKS.get(part.mark or '', 'not-written')}"


def words(statement: Statement) -> str:
    """What the statement says, and for which period or kind alone it holds, where it does."""
    only = (
        f'<p class="only" dir="auto">Only for: {line(statement.holds_for)}</p>'
        if statement.holds_for
        else ""
    )
    return f'<p dir="auto">{line(statement.words)}</p>{only}'


def counted(sources: Sequence[Cited]) -> str:
    """How many sources a statement has. One with no passage is counted apart, since nothing then
    stands behind it."""
    if not sources:
        return '<span class="state warn">No source</span>'
    without = sum(not each.passage for each in sources)
    warned = f' <span class="state warn">{without} with no passage</span>' if without else ""
    return f"{count(len(sources), 'source', 'sources')}{warned}"
