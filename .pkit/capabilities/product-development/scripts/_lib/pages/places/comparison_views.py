"""The two views the page of a product's field places gains once the person chose models to compare
(DEC-014 point 4): the table on top, each control across the models, and each model with all its
controls, each leading to the others; and the way from the card of a used thing to where it is
compared. Where no model is compared there are none, and the card of a thing made of others says
itself how its pieces worked together."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from _lib.pages.base import page_base
from _lib.pages.base.page_text import line
from _lib.pages.places import (
    compared_models,
    comparison_table,
    control_section,
    model_section,
    thing_markup,
)
from _lib.pages.places.place_pictures import Placed
from _lib.real_use.models.field_comparison import Comparison, Control
from _lib.real_use.places import field_place_lines, field_places
from _lib.real_use.places.field_place_sureness import Sureness
from _lib.real_use.places.field_places import FieldPlace

_BACK = f'<div class="places-after">{page_base.way("#known", "Back to the table")}</div>'

#: The views, by the name each has on the page: these two, and the places under them.
_VIEWS = {"by-control": "By control", "by-model": "By model", "by-place": "By place"}

#: What the words of the views say, for the lines the page folds away on top.
ABOUT = (
    (
        "A model",
        "It is one type of real thing, such as one make of machine, a group of types, one single "
        "thing, or a device built into others. You chose which are compared.",
    ),
    (
        "3 of 5",
        "It counts what is known of a control in one model: one for each of its pieces, and one "
        "for what went wrong with the whole. A piece that has pieces of its own has a line of its "
        "own too, set in under what it is a piece of. For a control of no pieces, it counts one "
        "for each of its parts but what it was for. One that does not apply to the model is left "
        "out, and pictures and contested lines do not count.",
    ),
    (
        "1 in general",
        "Of one more, something is known only of a more general model, such as the group this one "
        "belongs to. What a thing was for holds here too. Of anything else, nobody knows whether "
        "this one had it. It is never counted as the model's own.",
    ),
    (
        "The tie between them is not judged",
        "No agent compared with its source that the one model belongs to the other. Where it does "
        "not, the line under it says nothing of this one.",
    ),
    (
        "1 from a device built in",
        "Of one more, something is known only of a device that was built into this model. It is "
        "never counted as the model's own.",
    ),
    (
        "Seen in one of them",
        "It was seen in one single thing, or in one type, that belongs to this model. It is an "
        "example, and is not counted.",
    ),
    (
        "Model not said",
        "The source names no model, so nobody knows that it holds for all.",
    ),
    ("Not asked yet", "Nobody asked you so far which model it is of."),
)


def of(comparison: Comparison, pictures: Mapping[str, Placed]) -> list[str]:
    """The views, empty where no model is compared."""
    compared = compared_models.of(comparison.models)
    if not compared:
        return []
    controls = [
        f"{control_section.of(each, compared, pictures)}\n{_BACK}" for each in comparison.controls
    ]
    models = [
        f'{model_section.of(each, comparison, pictures)}\n<div class="{each.look}">{_BACK}</div>'
        for each in compared
    ]
    ways = [page_base.way(f"#{at}", said) for at, said in _VIEWS.items()]
    return [
        f'<nav class="places-ways" aria-label="The page">{"".join(ways)}</nav>',
        "<div>",  # The line of the model shown alone stays in sight as far as this goes.
        *compared_models.alone(
            compared,
            [
                comparison_table.of(comparison, compared),
                _head("by-control"),
                *(controls or ["<p>No used thing is kept yet.</p>"]),
                _head("by-model"),
                *models,
            ],
        ),
        "</div>",
        _head("by-place"),
    ]


def _head(view: str) -> str:
    return f'<h2 class="places-view" id="{view}">{_VIEWS[view]}</h2>'


def style(comparison: Comparison) -> str:
    """The style that follows the choice of one model alone, empty where there is none."""
    return compared_models.style(compared_models.of(comparison.models))


def at_cards(
    comparison: Comparison, places: Sequence[FieldPlace], sureness: Sureness
) -> dict[str, str]:
    """What the card of a used thing at its place says, by the thing's id: where each control it is,
    or is a piece of, is compared; or, where none is, how its own pieces worked together."""
    by_id = {each.whole.thing.id: each for each in comparison.controls}
    if not comparison.models.compared:
        return {
            thing.id: _explained(thing_markup.together(thing, since, beside))
            for place in places
            for thing in place.in_use
            if thing.pieces
            for control in [by_id.get(thing.id)]
            for since in [control.written_since if control is not None else ()]
            for beside in [field_place_lines.beside_of(place, thing.kept, sureness)]
        }
    ways: dict[str, str] = {}
    for control in comparison.controls:
        named = (each.named.id for each in control.pieces)
        for thing_id in dict.fromkeys((control.whole.thing.id, *named)):
            ways[thing_id] = ways.get(thing_id, "") + _way(control)
    return ways


def _explained(told: str) -> str:
    what = line(field_places.SAID[field_places.WORKED_TOGETHER])
    return page_base.facts([page_base.fact(what, told)])


def _way(control: Control) -> str:
    name = line(control.whole.thing.name)
    return page_base.way(
        f"#{comparison_table.anchor(control)}", f"In every model: <bdi>{name}</bdi>"
    )
