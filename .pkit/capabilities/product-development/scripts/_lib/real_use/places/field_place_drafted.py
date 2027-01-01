"""The draft of a field place that waits for the person's yes (`field_place_drafts`), read again
over the files as they now stand: what it would write (product-development DEC-012 point 3)."""

from __future__ import annotations

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.common.writes import Files
from _lib.real_use import drafts
from _lib.real_use.drafts import Kept
from _lib.real_use.places import field_place_document, field_place_drafts, field_place_writes
from _lib.real_use.places.field_place_writes import Planned
from _lib.records.acting import Context


def planned(ctx: Context, files: Files, held: Holdings, place_id: str, kept: Kept) -> Planned:
    """What the draft `kept` of the place `place_id` would write, put into `files`. Raises Refused
    where it is another place's or nothing any more. Call under the capability's lock."""
    document = field_place_document.read(kept.document)
    record = held.of_kind(ids.FIELD_PLACE_NAMESPACE).get(place_id)
    if record is not None:
        found = field_place_writes.changed(ctx, files, held, record, document)
    else:
        named, slug = ids.named(place_id), ids.slug_of(place_id)
        assert named is not None and named.product is not None and slug is not None
        found = field_place_writes.new(ctx, files, held, named.product, slug, document)
    if found is None or found.after.id != place_id:
        raise drafts.shown_otherwise(place_id, field_place_drafts.COMMAND)
    return found
