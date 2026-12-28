"""What a part of a field place holds, as each page that shows one writes it (DEC-012 points 2 and
6): a statement with those it holds for, which models it is of and how many sources it has, their
passages folded away; and the mark of a part that holds nothing."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any

from _lib import field_models, field_places, note_document
from _lib.cited import Cited
from _lib.field_models import Of
from _lib.field_places import Marked, Part, Statement
from _lib.page_text import line, link, text
from _lib.record_lines import count

#: What each word that stands in place of what a part holds looks like in the style. Any other says
#: that something waits to be written or asked.
_LOOKS = {
    field_places.MARKS[field_places.NOT_FOUND]: "not-found",
    field_places.MARKS[field_places.DOES_NOT_APPLY]: "does-not-apply",
}


def look(missing: str | None) -> str:
    """What the word `missing`, which says why a part holds nothing, looks like in the style."""
    return f"mark {_LOOKS.get(missing or '', 'not-written')}"


def marked(marks: Sequence[Marked]) -> str:
    """Each mark that names its models, which stands beside what the part holds of others."""
    return "".join(
        f'<p class="{look(said)}">{line(said)}</p>{which(each.of)}'
        for each in marks
        for said in [field_places.MARKS[each.mark]]
    )


def held(part: Part[Any], told: str) -> str:
    """What `part` holds, which `told` writes, with each mark beside it, or why it holds nothing."""
    if part.missing is None:
        return f"{told}{marked(part.marked)}"
    return f'<p class="{look(part.missing)}">{line(part.missing)}</p>'


def words(statement: Statement) -> str:
    """What the statement says, for which period or kind alone it holds, where it does, and which
    models it is of, where the product has any."""
    return f"{bare(statement)}{which(statement.of)}"


def bare(statement: Statement) -> str:
    """`words`, where which models it is of stands beside them already."""
    only = (
        f'<p class="only" dir="auto">Only for: {line(statement.holds_for)}</p>'
        if statement.holds_for
        else ""
    )
    return f'<p dir="auto">{line(statement.words)}</p>{only}'


def which(of: Of | None) -> str:
    """Which models something is of, or that they are not said, or not asked."""
    if of is None:
        return ""
    if of.missing == field_models.SAID_NONE:
        return f'<p class="only">{line(of.missing)}</p>'
    named = "; ".join(map(line, of.names))
    return f'<p class="only" dir="auto">Which model: {named or of.missing}</p>'


def statements(of: Iterable[Statement]) -> str:
    """The list of the statements `of` a part, each with its models and its sources."""
    return listed(entry(words(each), each.sources) for each in of)


def entry(said: str, cited: Sequence[Cited]) -> str:
    """What is `said` as one of a list, with the sources `cited` for it."""
    return f"<li>{said}{sources(cited)}</li>"


def listed(entries: Iterable[str]) -> str:
    return f'<ul class="statements">{"".join(entries)}</ul>'


def sources(cited: Sequence[Cited]) -> str:
    """How many sources something has, and their passages, folded away."""
    many = counted(cited)
    if not cited:
        return f"<p>{many}</p>"
    passages = "".join(map(passage, cited))
    return f"<details><summary>{many}</summary>{passages}</details>"


def counted(cited: Sequence[Cited]) -> str:
    """How many sources a statement has. One with no passage is counted apart, since nothing then
    stands behind it."""
    if not cited:
        return '<span class="state warn">No source</span>'
    without = sum(not each.passage for each in cited)
    warned = f' <span class="state warn">{without} with no passage</span>' if without else ""
    return f"{count(len(cited), 'source', 'sources')}{warned}"


def passage(source: Cited) -> str:
    """The passage of `source`, with the page it was read on and the day."""
    if source.passage is None:
        return (
            f'<p class="state warn">The product\'s evidence file holds no record '
            f"{text(source.slug)}, so there is no passage.</p>"
        )
    quoted = (
        f'<blockquote dir="auto">{text(source.passage)}</blockquote>'
        if source.passage
        else '<p class="state warn">Its record quotes no passage.</p>'
    )
    own = source.note and source.note != note_document.QUOTED
    note = f" {line(source.note)}" if own else ""
    page = link(source.address, source.title or source.address or source.slug)
    return (
        f'{quoted}<p class="soft" dir="auto">{page}, read on '
        f'<span class="day">{text(source.on)}</span>.{note}</p>'
    )
