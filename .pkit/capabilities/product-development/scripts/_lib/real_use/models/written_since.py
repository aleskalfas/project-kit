"""What the explanation of how the pieces of a used thing worked together draws on that was written
anew since it was (product-development DEC-014 point 3), worked out from the moments the person said
yes, and stored nowhere."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from _lib.real_use.models.field_models import Mention
from _lib.real_use.places import field_places
from _lib.real_use.places.field_places import UsedThing
from _lib.records.shaping import shaping


@dataclass(frozen=True)
class WrittenSince:
    """What was written anew since a control's explanation: in the control or in the piece `of`,
    each part by its key."""

    of: Mention
    parts: tuple[str, ...]


def of(whole: UsedThing, pieces: Iterable[UsedThing]) -> tuple[WrittenSince, ...]:
    """What the explanation of how the pieces of `whole` worked together draws on that was written
    anew since it was: a statement at the control or at one of its `pieces`, theirs among them, or
    which pieces one of them has."""
    if not whole.worked_together or not whole.given:
        return ()
    explained = max(
        index
        for index, yes in enumerate(whole.given)
        if index == 0 or field_places.WORKED_TOGETHER in yes.changed
    )
    drawn_on = (field_places.HAD_NONE, *field_places.THING_PARTS, field_places.PIECES)
    found = [_since(whole, [yes.changed for yes in whole.given[explained + 1 :]], drawn_on)]
    moment = shaping.moment(whole.given[explained].moment)
    for piece in pieces:
        written = [part.key for part in piece.all_said if part.holds]
        written += [field_places.PIECES] if piece.pieces else []
        since = [
            yes.changed or written
            for yes in piece.given
            if moment is not None and (at := shaping.moment(yes.moment)) is not None and at > moment
        ]
        found.append(_since(piece, since, drawn_on))
    return tuple(each for each in found if each.parts)


def _since(
    thing: UsedThing, changed: Iterable[Sequence[str]], drawn_on: Iterable[str]
) -> WrittenSince:
    keys = {key for each in changed for key in each}
    parts = tuple(key for key in drawn_on if key in keys)
    return WrittenSince(Mention(thing.id, thing.name), parts)
