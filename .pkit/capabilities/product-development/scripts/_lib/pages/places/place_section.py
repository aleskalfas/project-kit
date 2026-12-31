"""One field place on the page of a product's field places (DEC-012 points 1, 2 and 6): its account,
its used things, each a card, and its questions. A part that holds nothing says why in the open, in
the place of what it would hold; and a guess, or what a finding claims, stands apart from the
question it is about. A thing made of others names them (DEC-014 point 3), and one that elements of
the product take after names those (DEC-016 point 1)."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import TypeVar

from _lib.common.phrasing import count
from _lib.pages.base import page_base
from _lib.pages.base.page_text import line, text
from _lib.pages.blocks import statement_markup
from _lib.pages.places import place_pictures, thing_markup
from _lib.pages.places.place_pictures import Placed
from _lib.real_use.persons_yes import SetAside
from _lib.real_use.places import field_places
from _lib.real_use.places.field_places import FieldPlace, Part, Question, Shown, Step, UsedThing

T = TypeVar("T")


def section(
    place: FieldPlace,
    names: Mapping[str, str],
    pictures: Mapping[str, Placed],
    at_cards: Mapping[str, str],
    after: Mapping[str, str],
) -> str:
    """The section of `place`. `names` holds the name of each field place and used thing on the
    page, by its id, and `pictures` each picture on it, by its. A used thing the product holds and
    the page does not is set aside, or its place is. By the id of a used thing, `at_cards` holds
    what stands at the end of its card, and `after` the fact of what takes after it."""
    account = place.account
    told = [
        _told(_part(account.purpose, statement_markup.statements)),
        _told(_part(account.steps, lambda steps: _steps(steps, names)), "places-account-steps"),
        _told(_part(account.received, statement_markup.statements)),
        _told(_part(account.passed_on, statement_markup.statements)),
    ]
    things = "\n".join(
        _thing(each, place, names, pictures, at_cards, after) for each in place.in_use
    )
    used = f'<div class="places-used">{things}</div>' if things else "<p>None yet.</p>"
    questions = [page_base.box(_question(each)) for each in place.open_questions]
    asked = page_base.listed(questions, page_base.ROOM) if questions else "<p>None.</p>"
    held = page_base.box(f'<div class="places-account">{"".join(told)}</div>')
    code = place.id.partition("--")[2]
    return (
        f'<section class="places-section" id="{text(place.id)}">\n'
        f'<header class="places-section-head"><h2 dir="auto">{line(place.name)}</h2>'
        f"{page_base.note(text(code))}</header>\n"
        f"{held}\n"
        f'<h3 class="places-head">The things used there</h3>\n{used}\n'
        f'<h3 class="places-head">Open questions</h3>\n{asked}\n'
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


def _told(part: str, look: str = "") -> str:
    """A part of the account in a piece of its own, whose `look` says where that stands."""
    named = f' class="{look}"' if look else ""
    return f"<div{named}>{page_base.facts([part])}</div>"


def _part(part: Part[T], told: Callable[[Sequence[T]], str]) -> str:
    """A part under what it is: what it holds, as `told` writes it, or why it holds nothing."""
    what = line(field_places.SAID[part.key])
    if part.missing is None:
        held = statement_markup.held(part, told(part.holds) if part.holds else "")
        return page_base.fact(what, held)
    return page_base.fact(what, statement_markup.mark(part.missing, "span"), short=True)


def _steps(steps: Sequence[Step], names: Mapping[str, str]) -> str:
    return thing_markup.steps(
        f"{statement_markup.statements(each.statements)}{_used(each, names)}" for each in steps
    )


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
            said.append(
                f'<li><a class="places-with-way" href="#{text(used.id)}" dir="auto">'
                f"{line(used.name)}</a></li>"
            )
    return f'<ul class="places-with">{"".join(said)}</ul>' if said else ""


def _thing(
    thing: UsedThing,
    place: FieldPlace,
    names: Mapping[str, str],
    pictures: Mapping[str, Placed],
    at_cards: Mapping[str, str],
    after: Mapping[str, str],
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
    if thing.id in after:
        parts.append(after[thing.id])
    code = thing.id.removeprefix(f"{place.id}--")
    way = at_cards.get(thing.id, "")
    beneath = f"<div>{way}</div>" if way else ""
    held = (
        '<div class="places-thing"><header class="places-thing-head">'
        f'<h4 dir="auto">{line(thing.name)}</h4>{page_base.note(text(code))}</header>'
        f"{thing_markup.names(thing)}{page_base.facts(parts)}{beneath}</div>"
    )
    return page_base.box(held, tag="article", anchor=thing.id)


def _shown(shown: Sequence[Shown], pictures: Mapping[str, Placed]) -> str:
    smalls = [place_pictures.small(pictures[each.picture], each) for each in shown]
    return page_base.listed(smalls, page_base.ROOM)


def _question(question: Question) -> str:
    guess, claimed = question.guess, question.claimed
    beside = ""
    if guess is not None:
        why = f"Why: {line(guess.why)}"
        beside += _unsaid("A guess, nobody's statement", guess.words, why)
    if claimed is not None:
        report = f"In the report {text(claimed.report or 'that is not named')}"
        beside += _unsaid(
            "A finding claims it, and its passage does not say it", claimed.words, report
        )
    return f'<p dir="auto">{line(question.words)}</p>{beside}'


def _unsaid(what: str, words: str, beside: str) -> str:
    """The `words` no source says, under `what` they are, with what stands `beside` them."""
    return (
        f'<div class="places-guess"><b class="places-guess-head">{what}</b>'
        f'<p dir="auto">{line(words)}</p>{page_base.note(beside)}</div>'
    )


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
    return f'<div class="places-after">{page_base.fold(", ".join(parts), held)}</div>\n'


def _closed(question: Question) -> str:
    why = f": {line(question.why)}" if question.why else ""
    state = page_base.note(f"{line(question.state or 'in no state')}{why}")
    return f"<b>{line(question.words)}</b>{state}"
