"""What is said of a control and of its pieces, and the pictures of them, that no compared model has
of its own, as the control's section ends with it (DEC-014 point 4): what no source names a model
for, what nobody was asked about, and what is of models not compared. What a thing was for stands
higher up in the section, whatever model it is of."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import TypeVar

from _lib import field_models, field_places, place_pictures, statement_markup
from _lib.field_comparison import Control, NotCompared, Spread, ThingCompared
from _lib.field_places import Shown, Statement
from _lib.page_text import line
from _lib.place_pictures import Placed
from _lib.statement_markup import bare, entry, which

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
            (each.what, f"{which(each.what.of)}{_shown_too(each)}") for each in spread.not_compared
        ],
        lambda spread: [
            (each.what, f"{_shows(pictures[each.what.picture])}{_shown_too(each)}")
            for each in spread.not_compared
        ],
    )
    groups = [_group(each, things, pictures) for each in _GROUPS]
    return "".join([*groups, _group(others, things, pictures, _marks(things))])


def _group(
    group: _Group,
    things: Sequence[ThingCompared],
    pictures: Mapping[str, Placed],
    marks: str = "",
) -> str:
    said = "".join(
        _under(thing, key, statement_markup.listed(found))
        for thing in things
        for key, part in thing.parts.items()
        if key != field_places.PURPOSE
        and (
            found := [
                entry(f"{bare(each)}{beside}", each.sources)
                for each, beside in group.statements(part.said)
            ]
        )
    )
    figures = "".join(
        place_pictures.whole(pictures[shown.picture], shown, thing.thing.name, beside)
        for thing in things
        for shown, beside in group.pictures(thing.pictures)
    )
    if not (said or marks or figures):
        return ""
    lines = f"<dl>{said}{marks}</dl>" if said or marks else ""
    shown = f'<div class="gallery">{figures}</div>' if figures else ""
    return f'<div class="apart"><h4>{group.head}</h4>{lines}{shown}</div>'


def _marks(things: Sequence[ThingCompared]) -> str:
    """The marks that name none of the compared models."""
    return "".join(
        _under(thing, key, statement_markup.marked(part.marks_not_compared))
        for thing in things
        for key, part in thing.parts.items()
        if part.marks_not_compared
    )


def _under(thing: ThingCompared, key: str, held: str) -> str:
    """What is `held` in one part, under the thing's name and the part's."""
    what = field_places.SAID[key]
    return f"<div><dt><bdi>{line(thing.thing.name)}</bdi>: {what}</dt><dd>{held}</dd></div>"


def _shows(picture: Placed) -> str:
    return which(picture.kept.of) if picture.kept is not None else ""


def _shown_too(each: NotCompared[T]) -> str:
    """At which compared models it stands too, across a tie."""
    if not each.shown_at:
        return ""
    names = "; ".join(f"<bdi>{line(model.name)}</bdi>" for model in each.shown_at)
    return f'<p class="soft">Through a tie, it stands at {names} too.</p>'
