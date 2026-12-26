"""The limits a picture taken from a page is held to, read from `pictures/limits.yaml`, their one
place (DEC-010 point 3)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from _lib.reading import as_mapping, read_yaml

LIMITS = Path(__file__).resolve().parents[2] / "pictures" / "limits.yaml"

_MILLION = 1_000_000


@dataclass(frozen=True)
class Limits:
    """What `pictures/limits.yaml` holds, in seconds, bytes and pixels: how long one call has; what
    is received, `silent` being how long a site may say nothing and `reading` how long a page's
    markup may take to read; how many pixels are unpacked, and in how long; and the longer side and
    the weight of what is kept."""

    call: float
    picture_bytes: int
    page_bytes: int
    redirects: int
    silent: float
    sizes_tried: int
    reading: float
    pixels: int
    unpacking: float
    longer_side: int
    kept_bytes: int


def read() -> Limits:
    """The limits as the capability ships them."""
    data = as_mapping(read_yaml(LIMITS))
    received, unpacked, kept = (as_mapping(data[key]) for key in ("received", "unpacked", "kept"))
    return Limits(
        call=float(data["call-seconds"]),
        picture_bytes=round(received["picture-megabytes"] * _MILLION),
        page_bytes=round(received["page-megabytes"] * _MILLION),
        redirects=int(received["redirects"]),
        silent=float(received["silent-seconds"]),
        sizes_tried=int(received["sizes-tried"]),
        reading=float(received["reading-seconds"]),
        pixels=round(unpacked["megapixels"] * _MILLION),
        unpacking=float(unpacked["seconds"]),
        longer_side=int(kept["longer-side"]),
        kept_bytes=round(kept["megabytes"] * _MILLION),
    )
