"""One field place on the page of a product's field places (DEC-012 points 1, 2 and 6): its account,
its used things, each a card, and its questions. A part that holds nothing says why in the open, in
the place of what it would hold; and a guess, or what a finding claims, stands apart from the
question it is about. A thing made of others names them (DEC-014 point 3)."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import TypeVar

from _lib import field_places, place_pictures, statement_markup, thing_markup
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
        held = statement_markup.held(part, told(part.holds) if part.holds else "")
        return f"<div><dt>{what}</dt><dd>{held}</dd></div>"
    look = statement_markup.look(part.missing)
    return f'<div class="gap"><dt>{what}</dt><dd class="{look}">{line(part.missing)}</dd></div>'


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
            said.append(
                f'<li class="state warn">{text(used.id)}, which the product does not hold</li>'
            )
        elif used.id not in names:
            said.append(f'<li class="soft" dir="auto">{line(used.name)}, set aside</li>')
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
    parts = "".join(
        _part(each, statement_markup.statements)
        for each in thing.parts.values()
        if each.written or each in due
    )
    if thing.pieces:
        made_of = thing_markup.made_of(thing.pieces, names)
        what = line(field_places.SAID[field_places.PIECES])
        parts += f"<div><dt>{what}</dt><dd>{made_of}</dd></div>"
    if thing.pictures.written or thing.pictures in due:
        parts += _part(thing.pictures, lambda held: _shown(held, pictures))
    code = thing.id.removeprefix(f"{place.id}--")
    return (
        f'<article class="thing" id="{text(thing.id)}">'
        f'<header><h4 dir="auto">{line(thing.name)}</h4><p class="code">{text(code)}</p></header>'
        f"{thing_markup.names(thing)}<dl>{parts}</dl>"
        f"{at_cards.get(thing.id, '')}</article>"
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
