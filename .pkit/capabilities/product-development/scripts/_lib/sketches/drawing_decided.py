"""What the person decides of a drawing, a sketch or a kept view alike, that needs a look or should
get one (product-development DEC-008 point 7): that it still holds, with the reason, its
fingerprints taken again; and that a change broke it, a mark that stands until it is answered. Each
keeps who and the moment, after those before it."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.writes import Refused
from _lib.records.acting import Context
from _lib.records.shaping import shaping, shaping_writes
from _lib.sketches import sketch_looks, sketches
from _lib.sketches.kept_views import kept_views
from _lib.sketches.requests import sketch_requests as requests

#: The kinds of drawing that need a look, as namespaces.
KINDS = (ids.SKETCH_NAMESPACE, ids.VIEW_NAMESPACE)


def confirmed(
    ctx: Context, held: Holdings, kind: str, data: Mapping[str, Any], because: str
) -> dict[str, Any]:
    """The drawing `data`, of the kind `kind`, which needs a look, confirmed to hold still: the
    fingerprint of what each reason is of taken again, and why kept. Raises Refused where what it
    was drawn from is gone, which no confirmation ends."""
    now = sketch_looks.confirmed(held, data)
    left = sketch_looks.reasons(held, now)
    if left:
        said = "; ".join(each.look.said() for each in left)
        raise Refused(f"the {ids.spoken(kind)} `{data['id']}` cannot be confirmed: {said}")
    return shaping_writes.with_entry(ctx, now, sketches.CONFIRMATIONS, {sketches.BECAUSE: because})


def marked_broken(ctx: Context, kind: str, data: Mapping[str, Any], why: str) -> dict[str, Any]:
    """The drawing `data`, of the kind `kind`, marked as broken by a change. Raises Refused for a
    sketch set aside and a retired view, which are never said to need a look."""
    done = no_look_needed(data)
    if done is not None:
        raise Refused(f"the {ids.spoken(kind)} `{data['id']}` is {done}, so it needs no look")
    number = max((int(m[requests.NUMBER]) for m in sketches.marks_of_a_break(data)), default=0) + 1
    return shaping_writes.with_entry(
        ctx, data, sketches.BROKEN, {requests.NUMBER: number, shaping.WHY: why}
    )


def no_look_needed(data: Mapping[str, Any]) -> str | None:
    """Why the drawing `data` is never said to need a look, `set aside` or `retired`, or None."""
    if sketches.is_set_aside(data):
        return "set aside"
    return kept_views.RETIRED if kept_views.is_retired(data) else None
