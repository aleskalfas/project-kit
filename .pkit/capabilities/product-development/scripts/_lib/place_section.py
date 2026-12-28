"""One field place on the page of a product's field places (DEC-012 points 1, 2 and 6): its account,
its used things, each a card, and its questions. A part that holds nothing says why in the open, in
the place of what it would hold; each statement shows how many sources it has and folds away their
passages; and a guess, or what a finding claims, stands apart from the question it is about."""

from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import TypeVar

from _lib import field_places, note_document, place_pictures
from _lib.field_places import (
    Cited,
    FieldPlace,
    Part,
    Question,
    SetAside,
    Shown,
    Statement,
    Step,
    UsedThing,
)
from _lib.page_text import line, link, text
from _lib.place_pictures import Placed
from _lib.record_lines import count

#: What each part that holds nothing looks like in the style, by the mark it carries.
_LOOKS = {field_places.NOT_FOUND: "not-found", field_places.DOES_NOT_APPLY: "does-not-apply"}

T = TypeVar("T")


def section(place: FieldPlace, names: Mapping[str, str], pictures: Mapping[str, Placed]) -> str:
    """The section of `place`. `names` holds the name of each field place and used thing on the
    page, by its id, and `pictures` each picture on it, by its."""
    account = place.account
    told = [
        _part(account.purpose, _statements),
        _part(account.steps, lambda steps: _steps(steps, place)),
        _part(account.received, _statements),
        _part(account.passed_on, _statements),
    ]
    things = "\n".join(_thing(each, place, pictures) for each in place.in_use)
    used = f'<div class="used">{things}</div>' if things else "<p>None yet.</p>"
    questions = "".join(_question(each) for each in place.open_questions)
    asked = f'<ul class="questions">{questions}</ul>' if questions else "<p>None.</p>"
    code = place.id.partition("--")[2]
    return (
        f'<section class="place" id="{text(place.id)}">\n'
        f'<header><h2 dir="auto">{line(place.name)}</h2><p class="code">{text(code)}</p></header>\n'
        f'<dl class="account">{"".join(told)}</dl>\n'
        f"<h3>The things used there</h3>\n{used}\n"
        f"<h3>Open questions</h3>\n{asked}\n"
        f"{_past(place, names)}</section>"
    )


def counted(place: FieldPlace) -> str:
    """How much stands at `place`."""
    things = count(len(place.in_use), "thing", "things")
    asked = len(place.open_questions)
    return f"{things}, {count(asked, 'open question', 'open questions')}" if asked else things


def set_aside(what: SetAside, name: str, names: Mapping[str, str]) -> str:
    """The line of what is set aside, named `name`: why, and what takes its place."""
    instead = ""
    if what.replaced_by:
        other = names.get(what.replaced_by)
        takes = (
            f'<a href="#{text(what.replaced_by)}">{line(other)}</a>'
            if other is not None
            else text(what.replaced_by)
        )
        instead = f'<span class="soft">In its place: {takes}</span>'
    return (
        f'<li dir="auto"><b>{line(name)}</b><span class="soft">Set aside: {line(what.why)}</span>'
        f"{instead}</li>"
    )


def _part(part: Part[T], told: Callable[[Sequence[T]], str]) -> str:
    """A part under what it is: what it holds, as `told` writes it, or why it holds nothing."""
    what = line(field_places.SAID[part.key])
    if part.missing is None:
        return f"<div><dt>{what}</dt><dd>{told(part.holds)}</dd></div>"
    look = _LOOKS.get(part.mark or "", "not-written")
    return (
        f'<div class="gap"><dt>{what}</dt><dd class="mark {look}">{line(part.missing)}</dd></div>'
    )


def _statements(statements: Sequence[Statement]) -> str:
    return f'<ul class="statements">{"".join(_statement(each) for each in statements)}</ul>'


def _statement(statement: Statement) -> str:
    only = (
        f'<p class="only" dir="auto">Only for: {line(statement.holds_for)}</p>'
        if statement.holds_for
        else ""
    )
    return f'<li><p dir="auto">{line(statement.words)}</p>{only}{_sources(statement.sources)}</li>'


def _sources(sources: Sequence[Cited]) -> str:
    """How many sources a statement has, and their passages, folded away. A source with no passage
    is counted in the open, since nothing then stands behind it."""
    if not sources:
        return '<p class="state warn">No source</p>'
    many = count(len(sources), "source", "sources")
    without = sum(not each.passage for each in sources)
    warned = f' <span class="state warn">{without} with no passage</span>' if without else ""
    passages = "".join(_passage(each) for each in sources)
    return f"<details><summary>{many}{warned}</summary>{passages}</details>"


def _passage(source: Cited) -> str:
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


def _steps(steps: Sequence[Step], place: FieldPlace) -> str:
    things = {each.number: each for each in place.used_things}
    lines = "".join(
        f"<li>{_statements(each.statements)}{_used(each.used_things, things)}</li>"
        for each in steps
    )
    return f'<ol class="steps">{lines}</ol>'


def _used(numbers: Iterable[int], things: Mapping[int, UsedThing]) -> str:
    """The things a step names, each leading to its card where it has one."""
    said = []
    for number in numbers:
        thing = things.get(number)
        if thing is None:
            said.append(
                f'<li class="state warn">Thing {number}, which the place does not hold</li>'
            )
        elif thing.set_aside is not None:
            said.append(f'<li class="soft" dir="auto">{line(thing.name)}, set aside</li>')
        else:
            said.append(f'<li><a href="#{text(thing.id)}" dir="auto">{line(thing.name)}</a></li>')
    return f'<ul class="with">{"".join(said)}</ul>' if said else ""


def _thing(thing: UsedThing, place: FieldPlace, pictures: Mapping[str, Placed]) -> str:
    parts = "".join(_part(each, _statements) for each in thing.parts.values())
    shown = _part(thing.pictures, lambda held: _shown(held, pictures))
    code = thing.id.removeprefix(f"{place.id}--")
    return (
        f'<article class="thing" id="{text(thing.id)}">'
        f'<header><h4 dir="auto">{line(thing.name)}</h4><p class="code">{text(code)}</p></header>'
        f"<dl>{parts}{shown}</dl></article>"
    )


def _shown(shown: Sequence[Shown], pictures: Mapping[str, Placed]) -> str:
    smalls = "".join(place_pictures.small(pictures[each.picture], each) for each in shown)
    return f'<ul class="smalls">{smalls}</ul>'


def _question(question: Question) -> str:
    guess, claimed = question.guess, question.claimed
    beside = ""
    if guess is not None:
        beside += (
            f'<div class="guess"><b>A guess, nobody\'s statement</b><p dir="auto">'
            f'{line(guess.words)}</p><p class="soft" dir="auto">Why: {line(guess.why)}</p></div>'
        )
    if claimed is not None:
        beside += (
            '<div class="guess"><b>A finding claims it, and its passage does not say it</b>'
            f'<p dir="auto">{line(claimed.words)}</p>'
            f'<p class="soft">In the report {text(claimed.report or "that is not named")}</p></div>'
        )
    return f'<li><p dir="auto">{line(question.words)}</p>{beside}</li>'


def _past(place: FieldPlace, names: Mapping[str, str]) -> str:
    """The things set aside and the questions no longer open, folded away."""
    aside = [
        set_aside(each.set_aside, each.name, names)
        for each in place.used_things
        if each.set_aside is not None
    ]
    closed = [_closed(each) for each in place.questions if each not in place.open_questions]
    if not (aside or closed):
        return ""
    parts = [
        *([f"{len(aside)} set aside"] if aside else []),
        *([count(len(closed), "question closed", "questions closed")] if closed else []),
    ]
    return (
        f'<details class="past"><summary>{", ".join(parts)}</summary>'
        f'<ul class="lines">{"".join([*aside, *closed])}</ul></details>\n'
    )


def _closed(question: Question) -> str:
    why = f": {line(question.why)}" if question.why else ""
    return (
        f'<li dir="auto"><b>{line(question.words)}</b>'
        f'<span class="soft">{line(question.state or "in no state")}{why}</span></li>'
    )
