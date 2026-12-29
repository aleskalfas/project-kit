"""What a sketch's data file keeps of what the person decided of the sketch alone since it was drawn
(product-development DEC-007 points 1 and 4): that it is set aside or taken up again, and a
behaviour note set aside, each with why, who and the moment, after those before it. What they decide
of a sketch and a kept view alike is `drawing_decided`'s."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.writes import Refused
from _lib.records.acting import Context
from _lib.records.shaping import shaping, shaping_writes
from _lib.sketches import sketch_versions, sketches
from _lib.sketches.requests import sketch_requests as requests


def set_aside(ctx: Context, sketch_id: str, data: Mapping[str, Any], why: str) -> dict[str, Any]:
    """The sketch `data` set aside. Raises Refused for one that is."""
    if sketches.is_set_aside(data):
        raise Refused(f"the sketch `{sketch_id}` is set aside already")
    return shaping_writes.with_entry(
        ctx, data, shaping.STATES, {shaping.STATE: shaping.SET_ASIDE, shaping.WHY: why}
    )


def taken_up(ctx: Context, sketch_id: str, data: Mapping[str, Any], why: str) -> dict[str, Any]:
    """The sketch `data` taken up again. Raises Refused for one that is not set aside."""
    if not sketches.is_set_aside(data):
        raise Refused(f"the sketch `{sketch_id}` is not set aside, so there is nothing to take up")
    return shaping_writes.with_entry(
        ctx, data, shaping.STATES, {shaping.STATE: sketches.TAKEN_UP, shaping.WHY: why}
    )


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
    return shaping_writes.with_entry(ctx, data, sketches.ASIDE, entry), words[number]
