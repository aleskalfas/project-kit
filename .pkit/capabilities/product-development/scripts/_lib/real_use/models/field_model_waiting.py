"""Which reports a product's list of models waits with before it is committed (product-development
DEC-014 point 5; DEC-010 point 6): those whose pictures wait for the person's second yes, and which
cite a source of one of its ties. The commands that write the list, or name a model of it, say
so."""

from __future__ import annotations

from _lib.common import ids
from _lib.common.model import Holdings
from _lib.pictures import project_picture_lines, project_pictures
from _lib.real_use.models.field_models import FieldModels
from _lib.research import notes


def reports(held: Holdings, product: str, models: FieldModels) -> list[str]:
    """The reports of `product` its list `models` waits with."""
    cited = {source.slug for each in models.models for tie in each.ties for source in tie.sources}
    return [
        report
        for exploration in held.of_product(product, ids.EXPLORATION_NAMESPACE)
        for report in project_pictures.waiting(held, exploration)
        if cited & set(notes.cited(held.notes[report].data))
    ]


def lines(held: Holdings, product: str, models: FieldModels) -> list[str]:
    """What to say of each report the list `models` of `product` waits with."""
    return [
        f"Not to commit yet: {project_picture_lines.waits(report)}, nor `{models.rel}`, which "
        f"names what it found."
        for report in reports(held, product, models)
    ]
