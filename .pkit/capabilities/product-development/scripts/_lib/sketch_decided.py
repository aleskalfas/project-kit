"""What a sketch's data file keeps of what the person decided of the sketch since it was drawn
(product-development DEC-007 points 1, 4 and 6): that it is set aside or taken up again, a behaviour
note set aside, each with why, and that it still holds, with the reason; each with who and the
moment, after those before it. No version's page or parts are among it."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib import ids, shaping, shaping_writes, sketch_looks, sketch_versions, sketches
from _lib import sketch_requests as requests
from _lib.acting import Context
from _lib.model import Holdings
from _lib.reading import as_list
from _lib.writes import Refused


def set_aside(ctx: Context, sketch_id: str, data: Mapping[str, Any], why: str) -> dict[str, Any]:
    """The sketch `data` set aside. Raises Refused for one that is."""
    if sketches.is_set_aside(data):
        raise Refused(f"the sketch `{sketch_id}` is set aside already")
    return _with(ctx, data, shaping.STATES, {shaping.STATE: shaping.SET_ASIDE, shaping.WHY: why})


def taken_up(ctx: Context, sketch_id: str, data: Mapping[str, Any], why: str) -> dict[str, Any]:
    """The sketch `data` taken up again. Raises Refused for one that is not set aside."""
    if not sketches.is_set_aside(data):
        raise Refused(f"the sketch `{sketch_id}` is not set aside, so there is nothing to take up")
    return _with(ctx, data, shaping.STATES, {shaping.STATE: sketches.TAKEN_UP, shaping.WHY: why})


def note_set_aside(
    ctx: Context, held: Holdings, sketch_id: str, data: Mapping[str, Any], number: int, why: str
) -> tuple[dict[str, Any], str]:
    """The sketch `data` with its behaviour note `number` set aside, and that note's words. Raises
    Refused for one it does not have, or one set aside already."""
    cited = ids.sketch_note_cited(sketch_id, number)
    words = {
        note.get(requests.NUMBER): str(note.get(requests.WORDS, ""))
        for _, note in sketch_versions.notes(held, sketches.versions(data))
    }
    if number not in words:
        listed = ", ".join(f"`{ids.sketch_note_cited(sketch_id, each)}`" for each in words)
        raise Refused(f"the sketch has no behaviour note `{cited}`: it has {listed or 'none'}")
    if number in sketch_versions.aside(data):
        raise Refused(f"the behaviour note `{cited}` is set aside already")
    entry = {sketches.NOTE: number, shaping.WHY: why}
    return _with(ctx, data, sketches.ASIDE, entry), words[number]


def confirmed(
    ctx: Context, held: Holdings, sketch_id: str, data: Mapping[str, Any], because: str
) -> dict[str, Any]:
    """The sketch `data`, which needs a look, confirmed to hold still: its fingerprints taken again,
    and the reason kept. Raises Refused where what it was drawn from is gone, which no confirmation
    ends."""
    now = sketch_looks.confirmed(held, data)
    left = sketch_looks.reasons(held, now)
    if left:
        said = "; ".join(each.look.said() for each in left)
        raise Refused(f"the sketch `{sketch_id}` cannot be confirmed: {said}")
    return _with(ctx, now, sketches.CONFIRMATIONS, {sketches.BECAUSE: because})


def _with(
    ctx: Context, data: Mapping[str, Any], key: str, entry: Mapping[str, Any]
) -> dict[str, Any]:
    """The sketch `data` with `entry`, who made it and the moment, after those it keeps under
    `key`."""
    return {**data, key: [*as_list(data.get(key)), shaping_writes.stamped(ctx, entry)]}
