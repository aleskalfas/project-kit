"""A field picture placed on a sketch's page (DEC-010 points 7 and 9): what a picture shows may be
drawn, and the picture itself goes on no page. It finds the file a report keeps, held in the page as
data, and never one that was changed or traced, which the sketcher's definition forbids."""

from __future__ import annotations

import base64
import binascii
import re
from collections.abc import Iterator, Mapping

from _lib.common import markup
from _lib.pictures import field_pictures
from _lib.sketches.checks.sketch_faults import FIELD_PICTURE, Fault

_DATA = re.compile(r"data:[^,\"']*;base64,(?P<data>[A-Za-z0-9+/=\s]+)", re.IGNORECASE)


def faults(page: markup.Page, pictures: Mapping[str, str]) -> Iterator[Fault]:
    """Each place where `page` holds one of `pictures`, the product's field pictures, each id by the
    digest of its file."""
    if not pictures:
        return
    for tag in page.root.all():
        code = tag.code if tag.name in ("style", "script") else ""
        for text in (*tag.attributes.values(), code):
            for found in _DATA.finditer(text):
                if (picture_id := pictures.get(_digest(found["data"]))) is not None:
                    yield Fault(
                        tag,
                        f"the page holds the field picture `{picture_id}` itself: draw what it "
                        f"shows, and place no picture",
                        FIELD_PICTURE,
                    )


def _digest(data: str) -> str:
    bare = "".join(data.split()).rstrip("=")
    try:
        return field_pictures.digest(base64.b64decode(bare + "=" * (-len(bare) % 4)))
    except (binascii.Error, ValueError):
        return ""
