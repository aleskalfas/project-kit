"""What a sketcher hands a command for a request (product-development DEC-007 point 8), read alike
by the check and the save: the request, which must be open and one a page can still be saved for;
the latest start of a sketcher on it; what it asks, as the element tree now stands; the version it
redraws, where it draws a sketch again; the pages of the product's kept views; the product's field
pictures, by their files' digests; and the sketcher's folder. The request is the person's word, and
the folder and the earlier version's page are data."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import (
    ids,
    kept_views,
    project_pictures,
    recording,
    sketch_asked,
    sketch_before,
    sketch_drawable,
    sketch_folder,
    sketch_versions,
)
from _lib import sketch_requests as requests
from _lib.kept_pages import KeptPages
from _lib.model import Holdings, Record
from _lib.sketch_asked import Asked
from _lib.sketch_before import Before
from _lib.sketch_folder import Folder
from _lib.writes import Refused


@dataclass(frozen=True)
class Request:
    """An open request a sketcher drew for: its id, its product and its record."""

    id: str
    product: str
    record: Record

    @property
    def data(self) -> Mapping[str, Any]:
        return self.record.data


@dataclass(frozen=True)
class Handed:
    """A sketcher's `folder`, drawn for `request`, which `asked` for it, from what the latest
    `start` on the request kept, from the views `kept` and, where it draws a sketch again, from the
    version `before`. No page holds one of `pictures`, the product's field pictures, each id by the
    digest of its file."""

    request: Request
    start: Mapping[str, Any]
    asked: Asked
    folder: Folder
    kept: KeptPages
    pictures: Mapping[str, str]
    before: Before | None = None


def request(held: Holdings, given: str) -> Request:
    """The request whose id is `given`. Raises Refused where the location holds none, or it is no
    longer open."""
    record = recording.found(held, given, [ids.SKETCH_REQUEST_NAMESPACE]).record
    request_id = str(record.data["id"])
    named = ids.named(request_id)
    assert named is not None and named.product is not None
    sketch_drawable.still_open(request_id, record.data)
    return Request(request_id, named.product, record)


def read(root: Path, held: Holdings, drawn_for: Request, source: Path) -> Handed:
    """What the sketcher left in `source` for the request `drawn_for`. Raises Refused where its page
    could no longer be saved, where no sketcher was started on it, and for a folder that is none of
    a sketcher's or holds no page."""
    data = drawn_for.data
    sketch_drawable.still_drawable(held, drawn_for.product, drawn_for.id, data)
    starts = requests.starts(data)
    if not starts:
        raise Refused(
            f"no start of a sketcher is recorded on `{drawn_for.id}`, and the page shows its "
            f"elements' words as they stood then: `pkit product sketch request record-start`"
        )
    folder = sketch_folder.read(root, source)
    asked = sketch_asked.read(held, drawn_for.product, data)
    sketch = sketch_versions.redrawn(held, data)
    before = sketch_before.read(root, sketch) if sketch is not None else None
    kept = KeptPages(root, kept_views.of_product(held, drawn_for.product))
    pictures = project_pictures.by_digest(held, drawn_for.product)
    return Handed(drawn_for, starts[-1], asked, folder, kept, pictures, before)
