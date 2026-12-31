"""Which field picture a label such as `pic-1-2-14` names (product-development DEC-010 point 10). No
file holds a label, so it is looked for among all the pictures the location's records hold, one the
person removed among them, since its number is never given again."""

from __future__ import annotations

from _lib.common import ids
from _lib.common.ids import PictureLabel
from _lib.common.model import Holdings
from _lib.common.phrasing import line
from _lib.common.reading import as_text
from _lib.common.writes import Refused
from _lib.pictures import field_pictures, project_pictures
from _lib.research import notes


def lines(held: Holdings, label: PictureLabel) -> list[str]:
    """What `show` says of the picture `label` names: its id and its report, with the report's
    question. Raises Refused where no picture has the label, or several do, naming each."""
    picture_id = _only(held, label)
    read = project_pictures.read_id(picture_id)
    note = held.notes.get(read.report)
    question = line(as_text(note.data.get("question")) or "") if note is not None else ""
    removed = project_pictures.removal(project_pictures.found(held, picture_id))
    return [
        f"{label}  a field picture of the product {read.product}",
        f"  id: {picture_id}",
        f"  report: {read.report}  {question}".rstrip(),
        *([f"  {removed}"] if removed else []),
        f"  all that is said of it: `pkit product show {read.report}`, under {read.code}",
        f"  file: {held.pictures[read.report].rel}",
    ]


def _only(held: Holdings, label: PictureLabel) -> str:
    """The id of the one picture `label` names."""
    named = [
        str(picture[field_pictures.ID])
        for _, record in sorted(held.pictures.items())
        for picture in notes.picture_entries(record.data)
        if ids.label_of(picture.get(field_pictures.ID)) == label
    ]
    if not named:
        raise Refused(f"`{held.location}/` holds no field picture `{label}`")
    if len(named) > 1:
        each = ", ".join(f"`{picture_id}`" for picture_id in named)
        raise Refused(
            f"`{label}` names {len(named)} pictures, {each}: a label holds numbers alone, so name "
            f"the one you mean by its id"
        )
    return named[0]
