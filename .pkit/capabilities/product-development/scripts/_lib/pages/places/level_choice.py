"""The choice of a level on the card of a used thing (DEC-021 points 1 and 5): each model of the
field at which something is said of the thing, compared or not, folded away under its name with how
much is its own and how much is said of others. Opened by a tap, its own lines stand first, and
under them what is said of each other model, by its name."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from _lib.pages.base import page_base
from _lib.pages.base.page_text import line
from _lib.pages.places import known_at_model
from _lib.pages.places.place_pictures import Placed
from _lib.real_use.models.thing_at_level import ThingAt
from _lib.real_use.models.thing_levels import AtLevel
from _lib.real_use.places import field_place_lines
from _lib.real_use.places.field_place_sureness import Sureness

_WHAT = "One model alone, its own lines first"


def at_cards(
    levels: Mapping[str, Iterable[AtLevel]], sureness: Sureness, pictures: Mapping[str, Placed]
) -> dict[str, str]:
    """The choice on the card of each used thing of which something is said of a model, by its
    id."""
    return {
        thing_id: page_base.fact(_WHAT, page_base.listed(folds, page_base.CLOSE))
        for thing_id, every in levels.items()
        if (folds := [_fold(each, sureness, pictures) for each in every])
    }


def _fold(each: AtLevel, sureness: Sureness, pictures: Mapping[str, Placed]) -> str:
    name = f"<b><bdi>{line(each.at.model.name)}</bdi></b>"
    return page_base.fold(
        f"{name} {page_base.note(str(each.told), 'span')}", _held(each.at, sureness, pictures)
    )


def _held(at: ThingAt, sureness: Sureness, pictures: Mapping[str, Placed]) -> str:
    beside = field_place_lines.beside_of(at.place, at.thing.kept, sureness)
    parts = tuple(at.parts.values())
    gaps = known_at_model.gaps((), known_at_model.not_applying(parts))
    smalls = known_at_model.smalls(at.pictures.stands, pictures)
    return f'<div class="places-level">{known_at_model.facts(parts, beside)}{gaps}{smalls}</div>'
