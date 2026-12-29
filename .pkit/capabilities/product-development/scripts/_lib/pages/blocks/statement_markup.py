"""What a part of a field place holds, as each page that shows one writes it (DEC-012 points 2 and
6): a statement with those it holds for, which models it is of and how many sources it has, their
passages folded away; and the mark of a part that holds nothing. Their look is
`statement_markup.css`."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any

from _lib.common.phrasing import count
from _lib.pages.base import page_base
from _lib.pages.base.page_text import line, link, text
from _lib.real_use.cited import Cited
from _lib.real_use.models import field_models
from _lib.real_use.models.field_models import Of
from _lib.real_use.places import field_places
from _lib.real_use.places.field_places import Marked, Part, Statement
from _lib.research import note_document

#: What each word that stands in place of what a part holds looks like in the style. Any other says
#: that something waits to be written or asked.
_LOOKS = {
    field_places.MARKS[field_places.NOT_FOUND]: "not-found",
    field_places.MARKS[field_places.DOES_NOT_APPLY]: "does-not-apply",
}


def mark(missing: str, tag: str = "p") -> str:
    """The word `missing`, which says why a part holds nothing, as a line of its own or, by the
    `tag` `span`, in one."""
    look = _LOOKS.get(missing, "not-written")
    return f'<{tag} class="statement-markup-mark statement-markup-{look}">{line(missing)}</{tag}>'


def marked(marks: Sequence[Marked]) -> str:
    """Each mark that names its models, which stands beside what the part holds of others."""
    return "".join(f"{mark(field_places.MARKS[each.mark])}{which(each.of)}" for each in marks)


def held(part: Part[Any], told: str) -> str:
    """What `part` holds, which `told` writes, with each mark beside it, or why it holds nothing."""
    if part.missing is None:
        return f"{told}{marked(part.marked)}"
    return mark(part.missing)


def words(statement: Statement) -> str:
    """What the statement says, for which period or kind alone it holds, where it does, and which
    models it is of, where the product has any."""
    return f"{bare(statement)}{which(statement.of)}"


def bare(statement: Statement) -> str:
    """`words`, where which models it is of stands beside them already."""
    only = _only(f"Only for: {line(statement.holds_for)}") if statement.holds_for else ""
    return f'<p class="statement-markup-words" dir="auto">{line(statement.words)}</p>{only}'


def which(of: Of | None) -> str:
    """Which models something is of, or that they are not said, or not asked."""
    if of is None:
        return ""
    if of.missing == field_models.SAID_NONE:
        return page_base.note(line(of.missing))
    named = "; ".join(map(line, of.names))
    return _only(f"Which model: {named or of.missing}")


def _only(said: str) -> str:
    """What bounds a statement, under its words."""
    return f'<p class="statement-markup-only" dir="auto">{said}</p>'


def statements(of: Iterable[Statement]) -> str:
    """The list of the statements `of` a part, each with its models and its sources."""
    return listed(entry(words(each), each.sources) for each in of)


def entry(said: str, cited: Sequence[Cited]) -> str:
    """What is `said` as one of a list, with the sources `cited` for it."""
    return _entry(f"{said}{sources(cited)}")


def counted_entry(statement: Statement) -> str:
    """The statement as one of a list on a page that opens no passage, with how many sources it
    has."""
    return _entry(f"{words(statement)}{page_base.note(counted(statement.sources))}")


def _entry(held: str) -> str:
    return f'<li class="statement-markup-entry">{held}</li>'


def listed(entries: Iterable[str]) -> str:
    return f'<ul class="statement-markup-list">{"".join(entries)}</ul>'


def sources(cited: Sequence[Cited]) -> str:
    """How many sources something has, and their passages, folded away."""
    many = counted(cited)
    if not cited:
        return f"<p>{many}</p>"
    return page_base.fold(many, passages(cited))


def counted(cited: Sequence[Cited]) -> str:
    """How many sources a statement has. One with no passage is counted apart, since nothing then
    stands behind it."""
    if not cited:
        return page_base.warning("No source", "span")
    without = sum(not each.passage for each in cited)
    warned = f" {page_base.warning(f'{without} with no passage', 'span')}" if without else ""
    return f"{count(len(cited), 'source', 'sources')}{warned}"


def passages(cited: Iterable[Cited]) -> str:
    """The passage of each source `cited`, with the page it was read on and the day."""
    told = "".join(
        f'<div class="statement-markup-passage">{_passage(each)}</div>' for each in cited
    )
    return f'<div class="statement-markup-passages">{told}</div>'


def _passage(source: Cited) -> str:
    if source.passage is None:
        return page_base.warning(
            f"The product's evidence file holds no record {text(source.slug)}, so there is no "
            "passage."
        )
    quoted = (
        f'<blockquote class="statement-markup-quote" dir="auto">{text(source.passage)}</blockquote>'
        if source.passage
        else page_base.warning("Its record quotes no passage.")
    )
    own = source.note and source.note != note_document.QUOTED
    note = f" {line(source.note)}" if own else ""
    page = link(source.address, source.title or source.address or source.slug)
    day = f'<span class="statement-markup-day">{text(source.on)}</span>'
    return quoted + page_base.note(f"{page}, read on {day}.{note}")
