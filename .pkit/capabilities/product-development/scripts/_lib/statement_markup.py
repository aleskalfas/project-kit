"""What a part of a field place holds, as each page that shows one writes it (DEC-012 points 2 and
6): a statement with those it holds for and how many sources it has, and the mark of a part that
holds nothing."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from _lib import field_places
from _lib.cited import Cited
from _lib.field_models import Of
from _lib.field_places import Marked, Part, Statement
from _lib.page_text import line
from _lib.record_lines import count

#: What each mark looks like in the style. A part with none is not written yet.
_LOOKS = {field_places.NOT_FOUND: "not-found", field_places.DOES_NOT_APPLY: "does-not-apply"}


def look(part: Part[Any]) -> str:
    """What a part that holds nothing looks like in the style."""
    return _look(part.mark)


def _look(mark: str | None) -> str:
    return f"mark {_LOOKS.get(mark or '', 'not-written')}"


def marked(marks: Sequence[Marked]) -> str:
    """Each mark that names its models, which stands beside what the part holds of others."""
    return "".join(
        f'<p class="{_look(each.mark)}">{line(field_places.MARKS[each.mark])}</p>{_of(each.of)}'
        for each in marks
    )


def words(statement: Statement) -> str:
    """What the statement says, for which period or kind alone it holds, where it does, and which
    models it is of, where the product has any."""
    only = (
        f'<p class="only" dir="auto">Only for: {line(statement.holds_for)}</p>'
        if statement.holds_for
        else ""
    )
    return f'<p dir="auto">{line(statement.words)}</p>{only}{_of(statement.of)}'


def _of(of: Of | None) -> str:
    """Which models something is of, or that they are not said, or not asked."""
    if of is None:
        return ""
    named = "; ".join(map(line, of.names))
    return f'<p class="only" dir="auto">Which model: {named or of.missing}</p>'


def counted(sources: Sequence[Cited]) -> str:
    """How many sources a statement has. One with no passage is counted apart, since nothing then
    stands behind it."""
    if not sources:
        return '<span class="state warn">No source</span>'
    without = sum(not each.passage for each in sources)
    warned = f' <span class="state warn">{without} with no passage</span>' if without else ""
    return f"{count(len(sources), 'source', 'sources')}{warned}"
