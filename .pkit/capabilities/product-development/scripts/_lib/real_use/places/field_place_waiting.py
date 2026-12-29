"""Which reports a field place waits with before it is committed (product-development DEC-012 point
3; DEC-010 point 6): those whose pictures wait for the person's second yes, and of which the place
names a picture or cites a source. The commands that write a place say so."""

from __future__ import annotations

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.pictures import project_picture_lines, project_pictures
from _lib.real_use.places.field_places import FieldPlace
from _lib.research import notes


def lines(held: Holdings, product: str, place: FieldPlace) -> list[str]:
    """What to say of each report of `product` that `place`, one of its field places, waits
    with."""
    cited = {source.slug for each in place.cites for source in each.sources}
    named = {
        read.report
        for thing in place.used_things
        for shown in thing.pictures.holds
        if (read := ids.read_picture(shown.picture)) is not None
    }
    return [
        f"Not to commit yet: {project_picture_lines.waits(report)}, nor `{place.rel}`, which "
        f"names what it found."
        for exploration in held.of_product(product, ids.EXPLORATION_NAMESPACE)
        for report in project_pictures.waiting(held, exploration)
        if report in named or cited & set(notes.cited(held.notes[report].data))
    ]
