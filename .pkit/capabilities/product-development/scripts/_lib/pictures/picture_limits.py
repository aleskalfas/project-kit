"""The limits a picture taken from a page is held to, and those of the look at it and of its smaller
copies, read from `limits.yaml`, their one place (DEC-010 points 3 to 5 and 10)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from _lib.common.reading import as_mapping, read_yaml

LIMITS = Path(__file__).with_name("limits.yaml")

_MILLION = 1_000_000


@dataclass(frozen=True)
class Limits:
    """What `limits.yaml` holds, in seconds, bytes and pixels: how long one call has; what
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


@dataclass(frozen=True)
class CopySize:
    """How large a smaller copy of a picture is at most, by its longer side in pixels, and how well
    WebP keeps it, from 0 to 100."""

    longer_side: int
    quality: int


@dataclass(frozen=True)
class CopySizes:
    """The sizes a page's copies are made in: of a picture among many, and of an opened photograph
    and an opened drawing."""

    overview: CopySize
    photograph: CopySize
    drawing: CopySize


def read_copies() -> CopySizes:
    """The sizes of the copies as the capability ships them."""
    copies = as_mapping(as_mapping(read_yaml(LIMITS))["copies"])
    return CopySizes(
        **{
            name: CopySize(int(size["longer-side"]), int(size["quality"]))
            for name, size in copies.items()
        }
    )


def read_page() -> int:
    """How many bytes the page of all of a product's pictures may have before smaller ones are
    offered, as the capability ships it."""
    return round(as_mapping(read_yaml(LIMITS))["page"]["megabytes"] * _MILLION)


@dataclass(frozen=True)
class LookLimits:
    """How many looks and pages a part has for each picture it may keep; how many pictures one call
    asks for, how many a listing of a page holds, and with how many characters of each one's words;
    how long a look has, in seconds, the least it is started with, how much of the call's time is
    kept for its ending, and how long past the call's time it is still waited for; what one costs at
    most, in US cents; the longer side, in pixels, up to which a picture is `small`; the longer side
    and the number of pixels up to which a picture is shown to the viewer as it is; and the most
    characters of each text of a description, by its key, the most words of its short name, the most
    things it names, and the most points each is given."""

    looks: int
    pages: int
    in_a_call: int
    listed: int
    words_listed: int
    seconds: int
    least_seconds: int
    ending: int
    late: int
    cents: float
    small: int
    shown_side: int
    shown_pixels: int
    texts: Mapping[str, int]
    short_name_words: int
    things: int
    points: int


def read_looks() -> LookLimits:
    """The limits of a look as the capability ships them."""
    data = as_mapping(read_yaml(LIMITS))
    counted, look, shown, described = (
        as_mapping(data[key]) for key in ("counted", "look", "shown", "description")
    )
    counts = {key: int(described[key]) for key in ("short-name-words", "things", "points")}
    return LookLimits(
        looks=int(counted["looks-for-each-kept"]),
        pages=int(counted["pages-for-each-kept"]),
        in_a_call=int(counted["pictures-in-a-call"]),
        listed=int(counted["pictures-listed"]),
        words_listed=int(counted["words-listed"]),
        seconds=int(look["seconds"]),
        least_seconds=int(look["least-seconds"]),
        ending=int(look["ending-seconds"]),
        late=int(look["late-seconds"]),
        cents=float(look["cents"]),
        small=int(look["small-side"]),
        shown_side=int(shown["longer-side"]),
        shown_pixels=round(shown["megapixels"] * _MILLION),
        texts={key: int(most) for key, most in described.items() if key not in counts},
        short_name_words=counts["short-name-words"],
        things=counts["things"],
        points=counts["points"],
    )
