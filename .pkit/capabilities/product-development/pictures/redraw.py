#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "pillow==13.0.0",
# ]
# ///
"""One picture from the web made anew from its pixels alone (DEC-010 point 3), in a process of its
own, which the capability's `_lib/redrawing.py` starts: a file that breaks the imaging library
breaks no more than this. A picture kept so is given to it again for the copy an agent looks at,
which it sets in the middle of a plain grey square (DEC-013 point 1).

The pin above is raised with each security fix of the library for JPEG, PNG, WebP or GIF.

It writes a line, `ready`, once the library is there. It then reads the file from standard input to
its end, and writes one line of JSON and, after it, the new file's bytes. The line holds either
`refused`, a code, and `words`, or the new file's `kind`, `width` and `height`, and what the fields
of the file that came named, `owner`, `licence` and `notice`, each null where none did.

Arguments: the most pixels the picture may hold, the longer side in pixels and the bytes the new
file may have at most; and, where the new file is to be the square, `squared`."""

from __future__ import annotations

import contextlib
import io
import json
import re
import sys
import warnings
from collections.abc import Iterable, Iterator
from typing import NoReturn
from xml.etree import ElementTree

from PIL import Image, IptcImagePlugin
from PIL.Image import Transpose

READY = b"ready\n"

#: The kinds of file a picture is taken from, each by how it begins.
KINDS = ("JPEG", "PNG", "WEBP", "GIF")
_BEGINS = re.compile(rb"\xff\xd8\xff|\x89PNG\r\n\x1a\n|RIFF....WEBP|GIF8[79]a", re.DOTALL)

#: The kinds that keep each pixel as it was drawn, as a diagram's file does.
_EXACT = ("PNG", "GIF")

#: How well a JPEG is written, the best first, until one is light enough.
_QUALITIES = (90, 80, 70, 60)

#: How much smaller a picture is made each time none was.
_SMALLER = 0.8

#: The argument that asks for the square, and the grey around the picture in it.
SQUARED = "squared"
_GREY = (128, 128, 128)

#: The most characters kept of what one kind of field says.
_LONGEST = 300

#: How a camera held says its picture is to be turned.
_TURNED = {
    2: Transpose.FLIP_LEFT_RIGHT,
    3: Transpose.ROTATE_180,
    4: Transpose.FLIP_TOP_BOTTOM,
    5: Transpose.TRANSPOSE,
    6: Transpose.ROTATE_270,
    7: Transpose.TRANSVERSE,
    8: Transpose.ROTATE_90,
}
_ORIENTATION, _ARTIST, _COPYRIGHT = 0x0112, 0x013B, 0x8298


class Refused(Exception):
    """Why no picture is made of the file: a code, and words."""

    def __init__(self, code: str, words: str) -> None:
        super().__init__(words)
        self.code = code


def main(arguments: list[str]) -> int:
    most_pixels, longer_side, most_bytes = map(int, arguments[:3])
    squared = arguments[3:] == [SQUARED]
    out = sys.stdout.buffer
    out.write(READY)
    out.flush()
    try:
        file = sys.stdin.buffer.read()
        said, image = redrawn(file, most_pixels, longer_side, most_bytes, squared=squared)
    except Refused as exc:
        said, image = {"refused": exc.code, "words": str(exc)}, b""
    out.write(json.dumps(said).encode() + b"\n" + image)
    return 0


def redrawn(
    data: bytes, most_pixels: int, longer_side: int, most_bytes: int, *, squared: bool = False
) -> tuple[dict[str, object], bytes]:
    """What is said of the new picture, set in its square where it is to be `squared`, and its
    file."""
    picture = _opened(data, most_pixels)
    try:
        picture.load()
    except Exception as exc:
        _broken(exc)
    named = _named(picture)
    pixels = _pixels(picture, longer_side)
    if squared:
        pixels = _in_square(pixels)
    kind, pixels, image = _written(pixels, picture.format in _EXACT, most_bytes)
    return {"kind": kind, "width": pixels.width, "height": pixels.height, **named}, image


def _opened(data: bytes, most_pixels: int) -> Image.Image:
    """The picture `data` holds, its first where it holds several, not unpacked yet."""
    if not _BEGINS.match(data):
        raise Refused("no-picture", "the file is no JPEG, PNG, WebP or GIF")
    Image.MAX_IMAGE_PIXELS = most_pixels
    warnings.simplefilter("error", Image.DecompressionBombWarning)
    try:
        return Image.open(io.BytesIO(data), formats=KINDS)
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        most = most_pixels / 1_000_000
        raise Refused(
            "too-many-pixels", f"the picture holds more than {most:g} million pixels"
        ) from exc
    except Exception as exc:
        _broken(exc)


def _broken(exc: Exception) -> NoReturn:
    raise Refused("broken", "the picture's file is cut short or broken") from exc


# --- its pixels -------------------------------------------------------------------------------


def _pixels(picture: Image.Image, longer_side: int) -> Image.Image:
    """The pixels of `picture` in a new one that holds nothing else, as they are seen: turned as its
    camera said, on white where they let something through, and no larger than is kept."""
    turned = _TURNED.get(_orientation(picture))
    seen = _in_colours(picture)
    seen.thumbnail((longer_side, longer_side))
    if turned is not None:
        seen = seen.transpose(turned)
    new = Image.new("RGB", seen.size, "white")
    new.paste(seen, mask=seen.getchannel("A") if seen.mode == "RGBA" else None)
    return new


def _in_square(pixels: Image.Image) -> Image.Image:
    """`pixels` in the middle of a grey square as wide as their longer side."""
    side = max(pixels.size)
    square = Image.new("RGB", (side, side), _GREY)
    square.paste(pixels, ((side - pixels.width) // 2, (side - pixels.height) // 2))
    return square


def _in_colours(picture: Image.Image) -> Image.Image:
    if picture.mode.startswith("I"):  # 16 bits for each pixel, which a plain conversion cuts off
        return picture.convert("I").point(lambda level: level / 256).convert("L").convert("RGB")
    return picture.convert("RGBA" if picture.has_transparency_data else "RGB")


def _orientation(picture: Image.Image) -> int:
    try:
        return int(picture.getexif().get(_ORIENTATION, 1))
    except Exception:  # a broken field turns nothing
        return 1


def _written(pixels: Image.Image, exact: bool, most_bytes: int) -> tuple[str, Image.Image, bytes]:
    """The kind, the picture and the file it is kept as, light enough: exact where its own file was
    and that is, else the best JPEG, made smaller where none is."""
    if exact and len(image := _file(pixels, "PNG")) <= most_bytes:
        return "png", pixels, image
    while True:
        for quality in _QUALITIES:
            image = _file(pixels, "JPEG", quality=quality)
            if len(image) <= most_bytes:
                return "jpeg", pixels, image
        if max(pixels.size) == 1:
            raise Refused("too-heavy", "no copy of the picture is light enough to be kept")
        pixels = pixels.resize([max(1, int(side * _SMALLER)) for side in pixels.size])


def _file(pixels: Image.Image, kind: str, **how: int) -> bytes:
    out = io.BytesIO()
    pixels.save(out, kind, **how)
    return out.getvalue()


# --- what its fields name ---------------------------------------------------------------------

_DC = "{http://purl.org/dc/elements/1.1/}"
_RIGHTS = "{http://ns.adobe.com/xap/1.0/rights/}"
_CC = "{http://creativecommons.org/ns#}"
_RDF = "{http://www.w3.org/1999/02/22-rdf-syntax-ns#}"

#: What each field of XMP names.
_XMP = {
    f"{_DC}creator": "owner",
    f"{_RIGHTS}Owner": "owner",
    f"{_CC}attributionName": "owner",
    f"{_CC}license": "licence",
    f"{_RIGHTS}UsageTerms": "licence",
    f"{_RIGHTS}WebStatement": "licence",
    f"{_DC}rights": "notice",
}
#: A document type, whose entities could make the reader write without end.
_DECLARES = re.compile(r"<!(?:DOCTYPE|ENTITY)")

_EXIF = {_ARTIST: "owner", _COPYRIGHT: "notice"}
_IPTC = {(2, 80): "owner", (2, 116): "notice"}
_PNG = {"author": "owner", "artist": "owner", "license": "licence", "copyright": "notice"}


def _named(picture: Image.Image) -> dict[str, object]:
    """Who the file's fields name as its owner or maker, the licence they name, and their notice of
    copyright, which may name either and is sorted into neither."""
    said: dict[str, list[str]] = {"owner": [], "licence": [], "notice": []}
    for read in (_from_exif, _from_xmp, _from_iptc, _from_png):
        try:
            for name, value in read(picture):
                words = _plain(value)
                if words and words not in said[name]:
                    said[name].append(words)
        except Exception:  # a broken field names nobody, and the picture stands
            continue
    return {name: "; ".join(each)[:_LONGEST] or None for name, each in said.items()}


def _from_exif(picture: Image.Image) -> Iterator[tuple[str, object]]:
    held = picture.getexif()
    for tag, name in _EXIF.items():
        yield name, held.get(tag)


def _from_xmp(picture: Image.Image) -> Iterator[tuple[str, object]]:
    raw = picture.info.get("xmp") or picture.info.get("XML:com.adobe.xmp") or b""
    text = raw.decode("utf-8") if isinstance(raw, bytes) else raw
    if not text or _DECLARES.search(text):
        return
    for each in ElementTree.fromstring(text.strip("\0﻿ \r\n")).iter():
        for field, value in each.attrib.items():
            if field in _XMP:
                yield _XMP[field], value
        if each.tag in _XMP:
            yield _XMP[each.tag], each.get(f"{_RDF}resource")
            for words in each.itertext():
                yield _XMP[each.tag], words


def _from_iptc(picture: Image.Image) -> Iterator[tuple[str, object]]:
    held = IptcImagePlugin.getiptcinfo(picture) or {}
    for field, name in _IPTC.items():
        values = held.get(field)
        for each in values if isinstance(values, list) else [values]:
            yield name, each


def _from_png(picture: Image.Image) -> Iterable[tuple[str, object]]:
    held = getattr(picture, "text", {})
    return [(_PNG[key.lower()], value) for key, value in held.items() if key.lower() in _PNG]


def _plain(value: object) -> str:
    """`value` as words on one line, or none where it is no text."""
    if isinstance(value, str):
        with contextlib.suppress(UnicodeError):
            # The library reads as Latin-1 what most programs write as UTF-8.
            value = value.encode("latin-1").decode("utf-8")
    elif isinstance(value, bytes):
        try:
            value = value.decode("utf-8")
        except UnicodeError:
            value = value.decode("latin-1")
    else:
        return ""
    return " ".join("".join(each if each.isprintable() else " " for each in value).split())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
