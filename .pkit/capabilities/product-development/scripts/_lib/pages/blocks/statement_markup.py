"""What a part of a field place holds, as each page that shows one writes it (DEC-012 points 2 and
6): a statement with those it holds for, which models it is of, whether that is the right level,
which used things it names and whether its passages mean them (DEC-020 point 2; DEC-021 point 2),
and how sure it is, which opens its passages; and the mark of a part that holds nothing, with how
sure that is. Their look is `statement_markup.css`, and that of how sure they are is
`sureness_markup`'s."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from typing import Any

from _lib.common.phrasing import count
from _lib.common.plain_text import capital, one_line
from _lib.pages.base import page_base
from _lib.pages.base.page_text import line, link, text
from _lib.pages.blocks import passage_markup, sureness_markup
from _lib.real_use.cited import Cited
from _lib.real_use.models import field_models
from _lib.real_use.models.field_models import Mention, Of
from _lib.real_use.places import field_place_covered, field_place_sureness, field_places
from _lib.real_use.places.field_place_review_lines import Beside
from _lib.real_use.places.field_place_sureness import Meant, Sure
from _lib.real_use.places.field_places import Marked, OtherName, Part, Statement
from _lib.research import note_document
from _lib.research.facts import fact_passages, fact_quoted, fact_verdicts

#: What each word that stands in place of what a part holds looks like in the style. Any other says
#: that something waits to be written or asked.
_LOOKS = {
    field_places.MARKS[field_places.NOT_FOUND]: "not-found",
    field_places.MARKS[field_places.DOES_NOT_APPLY]: "does-not-apply",
}

#: What only a contested statement says is missing by that word, which looks as it does beside one.
_CONTESTED = Sure(field_place_sureness.CONTESTED)


def mark(missing: str, tag: str = "p") -> str:
    """The word `missing`, which says why a part holds nothing, as a line of its own or, by the
    `tag` `span`, in one."""
    if missing == _CONTESTED.said:
        return sureness_markup.state(_CONTESTED)
    look = _LOOKS.get(missing, "not-written")
    return f'<{tag} class="statement-markup-mark statement-markup-{look}">{line(missing)}</{tag}>'


def marked(marks: Sequence[Marked], part: str, beside: Beside) -> str:
    """Each mark of the `part` that names its models, which stands beside what the part holds of
    others, with what stands `beside` it."""
    return "".join(
        f"<div><p>{mark(field_places.MARKS[each.mark], 'span')} "
        f"{sureness_markup.of(beside, each.at)}</p>{which(each.of)}"
        f"{sureness_markup.whys_folded(beside, part, each)}</div>"
        for each in marks
    )


def held(part: Part[Any], told: str, beside: Beside) -> str:
    """What `part` holds, which `told` writes, with each mark beside it, or why it holds nothing;
    and what was left out of it."""
    said = f"{told}{marked(part.marked, part.key, beside)}" if part.missing is None else ""
    held = [said or nothing(part, beside), sureness_markup.left_out(beside, part.key)]
    return f'<div class="statement-markup-held">{"".join(held)}</div>'


def nothing(part: Part[Any], beside: Beside) -> str:
    """Why `part` holds nothing and, where that is a mark its review judged, how sure it is."""
    why = mark(part.missing or "", "span")
    if part.mark is None or part.key == field_places.FIELD_PICTURES:
        return why
    kept = sureness_markup.whys_folded(beside, part.key, part.mark)
    return f"<p>{why} {sureness_markup.of(beside, part.at)}</p>{kept}"


def words(statement: Statement, beside: Beside) -> str:
    """What the statement says, for which period or kind alone it holds, where it does, which
    models it is of, where the product has any, and which used things it says so of, where it names
    any, with what its review says of the last two, which stands `beside` it."""
    told = f"{_said(statement)}{which(statement.of)}"
    return f"{told}{_level(beside, statement)}{_says_so_of(statement, beside)}"


def bare(statement: Statement, beside: Beside) -> str:
    """`words`, where which models it is of stands beside them already."""
    return f"{_said(statement)}{_level(beside, statement)}{_says_so_of(statement, beside)}"


def _level(beside: Beside, statement: Statement) -> str:
    """That the statement is said of more or of less than its source speaks of, or that nobody
    judged that; empty where neither is so."""
    said = beside.level_said(statement.at)
    if said is None:
        return ""
    at = line(said)
    quiet = said == field_place_covered.LEVEL_NOT_JUDGED
    return page_base.note(at) if quiet else page_base.warning(at)


def _says_so_of(statement: Statement, beside: Beside) -> str:
    named = page_base.listed(
        (_named(each, beside.named(statement.at, each.id)) for each in statement.used_things),
        page_base.CLOSE,
    )
    return f"{_only('Says so of:')}{named}" if statement.used_things else ""


def _said(statement: Statement) -> str:
    only = _only(f"Only for: {line(statement.holds_for)}") if statement.holds_for else ""
    return f'<p class="statement-markup-words" dir="auto">{line(statement.words)}</p>{only}'


def _named(thing: Mention, meant: Meant | None) -> str:
    """A used thing a statement says so of, leading to its card, which a page that shows such a
    statement holds for each thing in use; and whether the statement's passages `meant` that one,
    *not judged* too where None says that no review was asked."""
    name = line(thing.name or thing.id)
    if thing.name is None:
        return page_base.warning(f"{name}, which the product does not hold")
    if thing.set_aside:
        return page_base.note(f"{name}, set aside")
    judged = meant.judged if meant is not None else fact_verdicts.NOT_JUDGED
    return f"{page_base.way(f'#{thing.id}', name)}{_meant(judged)}"


def _meant(judged: str) -> str:
    """The verdict on whether the passages of a statement mean a used thing it names; empty where
    they do."""
    if judged == fact_verdicts.HOLDS:
        return ""
    said = f"Whether this very thing is meant: {line(field_place_covered.meant_said(judged))}"
    return page_base.note(said) if judged == fact_verdicts.NOT_JUDGED else page_base.warning(said)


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


def statements(of: Iterable[Statement], part: str, beside: Beside) -> str:
    """The list of the statements `of` a `part`, each with its models and what stands `beside` it,
    what is contested last."""
    return listed(
        judged_entry(words(each, beside), each, part, beside) for each in beside.contested_last(of)
    )


def judged_entry(said: str, what: Statement | OtherName, part: str, beside: Beside) -> str:
    """What is `said` of the statement, or the other name, `what` of a `part`, as one of a list,
    with how sure it is, which opens the passages it cites."""
    sure = f"{sureness_markup.of(beside, what.at)}{_lacking(what.sources)}"
    cited = passages(
        what.sources,
        lambda each: beside.by_title(what, each.slug),
        lambda each: beside.quote(what, each.slug),
    )
    opened = f"{sureness_markup.whys(beside.against(part, what))}{cited}"
    return _entry(f"{said}{page_base.fold(sure, opened, quiet=True)}")


def entry(said: str, cited: Sequence[Cited]) -> str:
    """What is `said` as one of a list, with the sources `cited` for it, where no review judges
    it."""
    return _entry(f"{said}{sources(cited)}")


def closed_entry(statement: Statement, beside: Beside) -> str:
    """The statement as one of a list on a page that opens no passage, with how sure it is."""
    sure = f"{sureness_markup.of(beside, statement.at)}{_lacking(statement.sources)}"
    return _entry(f"{words(statement, beside)}<p>{sure}</p>")


def named_entry(leads: str, statement: Statement, sure: Sure, judged: str) -> str:
    """The statement as one of a list at a used thing it names, under what `leads` to the thing it
    stands at, which opens its passages; with how `sure` it is, and the verdict, `judged`, on
    whether its passages mean the thing it is listed at."""
    told = f"<p>{sureness_markup.state(sure)}{_lacking(statement.sources)}</p>"
    return _entry(f"{leads}{_said(statement)}{which(statement.of)}{told}{_meant(judged)}")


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
    """How many sources something has, those with no passage counted apart."""
    return f"{count(len(cited), 'source', 'sources') if cited else ''}{_lacking(cited)}"


def _lacking(cited: Sequence[Cited]) -> str:
    """That nothing is cited, or how many of those `cited` have no passage, since nothing then
    stands behind them; empty where each has one."""
    if not cited:
        return f" {page_base.warning('No source', 'span')}"
    without = sum(not each.passage for each in cited)
    return f" {page_base.warning(f'{without} with no passage', 'span')}" if without else ""


def passages(
    cited: Iterable[Cited],
    by_title: Callable[[Cited], str] = lambda _: "",
    quote: Callable[[Cited], str] = lambda _: "",
) -> str:
    """The passage of each source `cited`, with the page it was read on, the day, the model that
    only the title of that page names, as `by_title` says it, and what its review quoted of it, as
    `quote` gives that, marked."""
    told = "".join(
        f'<div class="statement-markup-passage">{_passage(each, by_title(each), quote(each))}</div>'
        for each in cited
    )
    return f'<div class="statement-markup-passages">{told}</div>'


def _passage(source: Cited, by_title: str, quote: str) -> str:
    if source.passage is None:
        return page_base.warning(
            f"The product's evidence file holds no record {text(source.slug)}, so there is no "
            "passage."
        )
    quoted = (
        passage_markup.of(
            fact_quoted.pieces(fact_passages.composed(one_line(source.passage)), [quote])
        )
        if source.passage
        else page_base.warning("Its record quotes no passage.")
    )
    own = source.note and source.note != note_document.QUOTED
    note = f" {line(source.note)}" if own else ""
    page = link(source.address, source.title or source.address or source.slug)
    day = f'<span class="statement-markup-day">{text(source.on)}</span>'
    of_model = f" {capital(line(by_title))}." if by_title else ""
    return quoted + page_base.note(f"{page}, read on {day}.{of_model}{note}")
