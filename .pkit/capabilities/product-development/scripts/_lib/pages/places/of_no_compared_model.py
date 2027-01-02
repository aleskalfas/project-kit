"""What is said of a control and of its pieces, and the pictures of them, that no compared model has
of its own, as the control's section ends with it (DEC-014 point 4): what no source names a model
for, what nobody was asked about, and what is of models not compared. Of those, only what stands at
no compared model is listed, with how much stands at one that they belong with. What a thing was for
stands higher up in the section, whatever model it is of."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import TypeVar

from _lib.common.phrasing import count
from _lib.pages.base import page_base
from _lib.pages.base.page_text import line
from _lib.pages.blocks import statement_markup
from _lib.pages.blocks.statement_markup import bare, judged_entry, which
from _lib.pages.places import place_pictures, thing_markup
from _lib.pages.places.place_pictures import Placed
from _lib.real_use.models import field_models
from _lib.real_use.models.field_comparison import Control, Spread, ThingCompared
from _lib.real_use.places import field_places
from _lib.real_use.places.field_place_review_lines import Beside
from _lib.real_use.places.field_places import Shown, Statement

T = TypeVar("T")

#: What is of none of the compared models, each with the markup that says more of whose it is.
_Of = Callable[[Spread[T]], Sequence[tuple[T, str]]]


@dataclass(frozen=True)
class _Group:
    """One reason why something is of no compared model, and what of a part's statements, and of a
    thing's pictures, it holds for."""

    head: str
    statements: _Of[Statement]
    pictures: _Of[Shown]


_GROUPS = (
    _Group(
        "Said of no named model",
        lambda spread: [(each, "") for each in spread.not_said],
        lambda spread: [(each, "") for each in spread.not_said],
    ),
    _Group(
        f"Which model: {field_models.NOT_ASKED}",
        lambda spread: [(each, "") for each in spread.not_asked],
        lambda spread: [(each, "") for each in spread.not_asked],
    ),
)


def told(control: Control, pictures: Mapping[str, Placed]) -> str:
    """The end of the section of `control`; empty where all is of compared models."""
    things = [control.whole] + [
        each.found for each in control.pieces if each.found is not None and each.gone is None
    ]
    others = _Group(
        "Of models not compared",
        lambda spread: [
            (each.what, which(each.what.of)) for each in spread.not_compared if not each.shown_at
        ],
        lambda spread: [
            (each.what, _shows(pictures[each.what.picture]))
            for each in spread.not_compared
            if not each.shown_at
        ],
    )
    groups = [_group(each, things, pictures) for each in _GROUPS]
    beside = _stand_above(things)
    return "".join([*groups, _group(others, things, pictures, _marks(things), beside)])


def _group(
    group: _Group,
    things: Sequence[ThingCompared],
    pictures: Mapping[str, Placed],
    marks: str = "",
    above: str = "",
) -> str:
    said = "".join(
        _under(thing, key, statement_markup.listed(found))
        for thing in things
        for beside in (thing_markup.beside(thing),)
        for key, part in thing.parts.items()
        if key != field_places.PURPOSE
        and (
            found := [
                judged_entry(f"{bare(each, beside)}{whose}", each, key, beside)
                for each, whose in _contested_last(group.statements(part.said), beside)
            ]
        )
    )
    figures = "".join(
        place_pictures.whole(pictures[shown.picture], shown, thing.thing.name, beside)
        for thing in things
        for shown, beside in group.pictures(thing.pictures)
    )
    if not (said or marks or figures or above):
        return ""
    lines = page_base.facts([said, marks]) if said or marks else ""
    shown = f'<div class="places-gallery">{figures}</div>' if figures else ""
    head = f'<h4 class="places-apart-head">{group.head}</h4>'
    return f'<div class="places-apart">{head}{above}{lines}{shown}</div>'


def _contested_last(
    said: Sequence[tuple[Statement, str]], beside: Beside
) -> list[tuple[Statement, str]]:
    whose = {each.at: markup for each, markup in said}
    return [(each, whose[each.at]) for each in beside.contested_last(each for each, _ in said)]


def _marks(things: Sequence[ThingCompared]) -> str:
    """The marks that name none of the compared models."""
    return "".join(
        _under(
            thing,
            key,
            statement_markup.marked(part.marks_not_compared, key, thing_markup.beside(thing)),
        )
        for thing in things
        for key, part in thing.parts.items()
        if part.marks_not_compared
    )


def _under(thing: ThingCompared, key: str, held: str) -> str:
    """What is `held` in one part, under the thing's name and the part's."""
    return page_base.fact(f"<bdi>{line(thing.thing.name)}</bdi>: {field_places.SAID[key]}", held)


def _shows(picture: Placed) -> str:
    return which(picture.kept.of) if picture.kept is not None else ""


def _stand_above(things: Sequence[ThingCompared]) -> str:
    """How much of the models not compared stands higher up already, at a compared one that each
    belongs with; empty where nothing does."""
    statements = sum(
        _shown(part.said)
        for thing in things
        for key, part in thing.parts.items()
        if key != field_places.PURPOSE
    )
    figures = sum(_shown(thing.pictures) for thing in things)
    many = [
        *([count(statements, "statement", "statements")] if statements else []),
        *([count(figures, "picture", "pictures")] if figures else []),
    ]
    if not many:
        return ""
    return page_base.note(f"Above already, at the models they belong with: {' and '.join(many)}.")


def _shown(spread: Spread[T]) -> int:
    """How many of those of models not compared stand at a compared one."""
    return sum(bool(each.shown_at) for each in spread.not_compared)
