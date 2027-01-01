"""The review of a field place that is kept already (product-development DEC-017 points 1, 3 and 7):
written beside it as soon as the place was judged as it stands, since what an agent found is no
judgement of the person's; and, later, the person's whys for what of it they keep all the same."""

from __future__ import annotations

from _lib.common import ids, numbering, writes
from _lib.common.model import Record
from _lib.common.writes import Files, Refused
from _lib.real_use.places import field_place_reviews, field_places
from _lib.real_use.places.review import (
    place_scope,
    place_state,
    place_waiting,
    place_whys,
    place_whys_kept,
    place_yes,
)
from _lib.real_use.places.review.place_taken import Given
from _lib.real_use.places.review.place_waiting import Which
from _lib.records import acting, recording
from _lib.records.acting import Context

#: What the write of a review is, for a location that nothing records yet.
_SAVES = "a review of a field place"


def keep(ctx: Context, which: Which) -> None:
    """Write what waits as `which`, a place judged as it stands, beside the place, for each subject
    that says what it said then, and say so."""
    with numbering.locked(ctx.root):
        files = Files(ctx.root, writes.recorded_alone(ctx.root, _SAVES))
        held = recording.held(files)
        record = recording.found(held, which.place, [ids.FIELD_PLACE_NAMESPACE]).record
        product = field_places.product_of(record)
        place = field_places.read(ctx.root, held, record)
        waiting = place_waiting.read(ctx.root, which)
        scope = place_scope.of_these(
            place_scope.of(ctx.root, held, product, place), frozenset(waiting.tried)
        )
        if not scope.subjects:
            raise Refused(
                f"`{which.place}` changed while it was judged, so nothing of its review is kept: "
                f"have it judged again"
            )
        state = place_state.of(held, scope, waiting)
        rel = field_place_reviews.put(files, place.rel, state.whole.review)
        files.take_away(which.rel)
        acting.content(ctx, files, f"Kept the review of `{which.place}`: `{rel}`.")
    place_yes.end(ctx, product, which)


def answer(ctx: Context, place_id: str, given: Given, *, decided: bool) -> None:
    """Write the person's whys, `given`, for what the kept review of the place `place_id` goes
    against, into the place. Raises Refused where it keeps no review, or for a finding that asks for
    no why."""
    with numbering.locked(ctx.root):
        files = Files(ctx.root, writes.for_writing(ctx.root))
        held = recording.held(files)
        record = recording.found(held, place_id, [ids.FIELD_PLACE_NAMESPACE]).record
        place = field_places.read(ctx.root, held, record)
        if place.set_aside is not None:
            raise Refused(f"the field place `{place_id}` is set aside, so nothing more is written")
        scope = place_scope.of(ctx.root, held, field_places.product_of(record), place)
        state = place_state.as_kept(held, scope)
        if state is None:
            raise Refused(f"`{place_id}` keeps no review, so no finding of one asks for a why")
        whys = place_whys.given(state.findings, given.despite, given.left_out)
        data = place_whys_kept.kept(ctx, record.data, place, place, state, whys)
        files.put(record.rel, Record(record.rel, data).data)
        told = "\n".join(place_whys.asked(state.findings, whys))
        acting.act(
            ctx,
            files,
            f"Wrote your whys into the field place `{place_id}`: `{record.rel}`.",
            question=f"{told}\n\nWrite this?",
            decided=decided,
        )
