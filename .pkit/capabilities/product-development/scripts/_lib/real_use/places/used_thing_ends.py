"""How `show` tells what stands at the other end of a used thing (product-development DEC-020 points
1 and 2): what it is a piece of, and what acted on it, or had its effect shown by it. Each is said
at that other thing, and worked out here."""

from __future__ import annotations

from collections.abc import Sequence

from _lib.common.plain_text import one_line
from _lib.real_use.places import acts, field_place_lines, field_place_pieces, field_places
from _lib.real_use.places.acts import Act
from _lib.real_use.places.field_place_sureness import Sureness
from _lib.real_use.places.field_places import FieldPlace

#: How prose says, before its name, what another thing did to this one, by the part that says so.
_DID = {
    field_places.ACTED_ON: "acted on by",
    field_places.SHOWED_EFFECT: "showed the effect of",
}


def lines(
    places: Sequence[FieldPlace], sureness: Sureness, thing_id: str, indent: str
) -> list[str]:
    """The lines on what the used thing `thing_id` is a piece of and on what acted on it, among
    `places`, its product's."""
    wholes = [
        each
        for each in field_place_pieces.standing(places).values()
        if thing_id in {piece.id for piece in each.pieces}
    ]
    return [
        *(f"{indent}a piece of: {each.id} {one_line(each.name)}" for each in wholes),
        *(
            line
            for each in acts.of(places, sureness).on(thing_id)
            for line in _act(each, sureness, indent)
        ),
    ]


def _act(act: Act, sureness: Sureness, indent: str) -> list[str]:
    said = act.statement
    beside = field_place_lines.sureness_beside(act.place, sureness)
    only = f"  (holds for: {one_line(said.holds_for)})" if said.holds_for else ""
    return [
        f"{indent}{_DID[act.part]}: {field_place_lines.with_id(act.by)}",
        f"{indent}  - {one_line(said.words)}{only}{field_place_lines.of_models(said.of)}"
        f"{beside.told(said.at)}",
        f"{indent}    {field_place_lines.named_line(act.on, act.meant)}",
    ]
