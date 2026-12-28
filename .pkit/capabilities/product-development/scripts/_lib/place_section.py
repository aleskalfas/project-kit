"""One field place on the page of a product's field places (DEC-012 points 1, 2 and 6): its account,
its used things, each a card, and its questions. A part that holds nothing says why in the open, in
the place of what it would hold; and a guess, or what a finding claims, stands apart from the
question it is about. A thing made of others names them (DEC-014 point 3)."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import TypeVar

from _lib import field_places, page_base, place_pictures, statement_markup, thing_markup
from _lib.field_places import (
    FieldPlace,
    Part,
    Question,
    Shown,
    Step,
    UsedThing,
)
from _lib.page_text import line, text
from _lib.persons_yes import SetAside
from _lib.place_pictures import Placed
from _lib.record_lines import count

T = TypeVar("T")


def section(
    place: FieldPlace,
    names: Mapping[str, str],
    pictures: Mapping[str, Placed],
    at_cards: Mapping[str, str],
) -> str:
    """The section of `place`. `names` holds the name of each field place and used thing on the
    page, by its id, and `pictures` each picture on it, by its. A used thing the product holds and
    the page does not is set aside, or its place is. `at_cards` holds what stands at the end of a
    used thing's card, by its id."""
    account = place.account
    told = [
        _part(account.purpose, statement_markup.statements),
        _part(account.steps, lambda steps: _steps(steps, names)),
        _part(account.received, statement_markup.statements),
        _part(account.passed_on, statement_markup.statements),
    ]
    things = "\n".join(_thing(each, place, names, pictures, at_cards) for each in place.in_use)
    used = f'<div class="used">{things}</div>' if things else "<p>None yet.</p>"
    questions = [page_base.box(_question(each)) for each in place.open_questions]
    asked = page_base.listed(questions, page_base.ROOM) if questions else "<p>None.</p>"
    held = page_base.box(f'<dl class="account">{"".join(told)}</dl>')
    code = place.id.partition("--")[2]
    return (
        f'<section class="place" id="{text(place.id)}">\n'
        f'<header><h2 dir="auto">{line(place.name)}</h2>{page_base.note(text(code))}</header>\n'
        f"{held}\n"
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
    """What a list says of what is set aside, named `name`: why, and what takes its place."""
    instead = ""
    if what.replaced_by:
        other = names.get(what.replaced_by)
        takes = (
            f'<a href="#{text(what.replaced_by)}">{line(other)}</a>'
            if other is not None
            else text(what.replaced_by)
        )
        instead = page_base.note(f"In its place: {takes}")
    return f"<b>{line(name)}</b>{page_base.note(f'Set aside: {line(what.why)}')}{instead}"


def _part(part: Part[T], told: Callable[[Sequence[T]], str]) -> str:
    """A part under what it is: what it holds, as `told` writes it, or why it holds nothing."""
    what = line(field_places.SAID[part.key])
    if part.missing is None:
        held = statement_markup.held(part, told(part.holds) if part.holds else "")
        return page_base.fact(what, held)
    return page_base.fact(what, statement_markup.mark(part.missing, "span"), short=True)


def _steps(steps: Sequence[Step], names: Mapping[str, str]) -> str:
    lines = "".join(
        f"<li>{statement_markup.statements(each.statements)}{_used(each, names)}</li>"
        for each in steps
    )
    return f'<ol class="steps">{lines}</ol>'


def _used(step: Step, names: Mapping[str, str]) -> str:
    """The things a step names, each leading to its card where the page has one, at this place or at
    another."""
    said = []
    for used in step.used_things:
        if used.name is None:
            gone = page_base.warning(f"{text(used.id)}, which the product does not hold")
            said.append(f"<li>{gone}</li>")
        elif used.id not in names:
            said.append(f"<li>{page_base.note(f'{line(used.name)}, set aside')}</li>")
        else:
            said.append(f'<li><a href="#{text(used.id)}" dir="auto">{line(used.name)}</a></li>')
    return f'<ul class="with">{"".join(said)}</ul>' if said else ""


def _thing(
    thing: UsedThing,
    place: FieldPlace,
    names: Mapping[str, str],
    pictures: Mapping[str, Placed],
    at_cards: Mapping[str, str],
) -> str:
    due = thing.unwritten
    parts = [
        _part(each, statement_markup.statements)
        for each in thing.parts.values()
        if each.written or each in due
    ]
    if thing.pieces:
        made_of = thing_markup.made_of(thing.pieces, names)
        what = line(field_places.SAID[field_places.PIECES])
        parts.append(page_base.fact(what, made_of))
    if thing.pictures.written or thing.pictures in due:
        parts.append(_part(thing.pictures, lambda held: _shown(held, pictures)))
    code = thing.id.removeprefix(f"{place.id}--")
    way = at_cards.get(thing.id, "")
    beneath = f'<div class="at-card">{way}</div>' if way else ""
    held = (
        f'<header class="thing"><h4 dir="auto">{line(thing.name)}</h4>'
        f"{page_base.note(text(code))}</header>"
        f"{thing_markup.names(thing)}{page_base.facts(parts)}{beneath}"
    )
    return page_base.box(held, tag="article", anchor=thing.id)


def _shown(shown: Sequence[Shown], pictures: Mapping[str, Placed]) -> str:
    smalls = "".join(place_pictures.small(pictures[each.picture], each) for each in shown)
    return f'<ul class="smalls">{smalls}</ul>'


def _question(question: Question) -> str:
    guess, claimed = question.guess, question.claimed
    beside = ""
    if guess is not None:
        beside += (
            f'<div class="guess"><b>A guess, nobody\'s statement</b><p dir="auto">'
            f"{line(guess.words)}</p>{page_base.note(f'Why: {line(guess.why)}')}</div>"
        )
    if claimed is not None:
        report = text(claimed.report or "that is not named")
        beside += (
            '<div class="guess"><b>A finding claims it, and its passage does not say it</b>'
            f'<p dir="auto">{line(claimed.words)}</p>{page_base.note(f"In the report {report}")}'
            "</div>"
        )
    return f'<p dir="auto">{line(question.words)}</p>{beside}'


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
    held = page_base.listed([*aside, *closed], page_base.LINES)
    return f'<div class="past">{page_base.fold(", ".join(parts), held)}</div>\n'


def _closed(question: Question) -> str:
    why = f": {line(question.why)}" if question.why else ""
    state = page_base.note(f"{line(question.state or 'in no state')}{why}")
    return f"<b>{line(question.words)}</b>{state}"
