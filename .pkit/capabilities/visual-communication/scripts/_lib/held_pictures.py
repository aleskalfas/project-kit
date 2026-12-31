"""The pictures a file shows, each held once however many places show it (visual-communication
DEC-097 point 5).

A picture lies whole in the file, as its bytes in base64, so a page that shows one on eleven
cards would hold it eleven times. `Pictures` keeps each showing apart while a file's shapes are
written (`placed`), and once every one is known writes them (`written`):

- **A picture shown once** is an `image` in its place, as it always was.
- **One shown more often** lies once, in a `symbol` of its own size, and each showing is a `use`
  of it with the showing's frame. A `use` of the bare `image` would ignore that frame. The
  symbol is named by a hash of the picture's bytes, so two files that show it name it alike.
"""

from __future__ import annotations

import base64
import hashlib
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from _lib import pictures
from _lib.plugins import seam
from _lib.svg_text import attribute_text, number

#: The media type each kind of picture is embedded as.
MEDIA = {seam.PNG: "image/png", seam.JPEG: "image/jpeg"}

#: The start of the id of a picture held once.
ID = "pkit-picture-"

#: What stands for a showing until every one is known: a mark no file's text can hold.
_MARK = re.compile("\0([0-9]+)\0")


@dataclass(frozen=True)
class _Showing:
    """One place that shows a picture: the picture's name in the file, and the attributes of the
    place, with how the picture fits its frame."""

    name: str
    attributes: Sequence[tuple[str, Any]]
    fit: Any


class Pictures:
    """The pictures one file shows, in the order its shapes are written."""

    def __init__(self) -> None:
        self._held: dict[str, tuple[bytes, str]] = {}
        self._showings: list[_Showing] = []

    def placed(self, shown: seam.Shown, attributes: Sequence[tuple[str, Any]], fit: Any) -> str:
        """What stands for a showing of the picture `shown`, at the frame `attributes` give, until
        `written` puts it there; `fit` is how it fits that frame."""
        data = shown.file.read_bytes()
        name = f"{ID}{hashlib.sha256(data).hexdigest()[:16]}"
        self._held[name] = (data, shown.kind)
        self._showings.append(_Showing(name, tuple(attributes), fit))
        return f"\0{len(self._showings) - 1}\0"

    def written(self, text: str) -> tuple[str, str]:
        """The definitions of the pictures `text` shows more than once, and `text` with each
        showing written in its place."""
        shown = [self._showings[int(each)] for each in _MARK.findall(text)]
        often = [name for name, count in Counter(each.name for each in shown).items() if count > 1]
        sizes = {name: size for name in often if (size := self._size(name)) is not None}
        fits = {each.name: each.fit for each in reversed(shown)}
        definitions = "".join(
            f'<symbol id="{name}" viewBox="0 0 {number(width)} {number(height)}" '
            f"{attribute_text([('preserveAspectRatio', fits[name])])}>"
            f"<image {attribute_text([('width', width), ('height', height), self._href(name)])}/>"
            "</symbol>"
            for name, (width, height) in sizes.items()
        )

        def showing(found: re.Match[str]) -> str:
            each = self._showings[int(found.group(1))]
            if each.name in sizes and each.fit == fits[each.name]:
                return f"<use {attribute_text([*each.attributes, ('href', f'#{each.name}')])}/>"
            fit = ("preserveAspectRatio", each.fit)
            return f"<image {attribute_text([*each.attributes, fit, self._href(each.name)])}/>"

        return definitions, _MARK.sub(showing, text)

    def _href(self, name: str) -> tuple[str, str]:
        data, kind = self._held[name]
        return "href", f"data:{MEDIA[kind]};base64,{base64.b64encode(data).decode('ascii')}"

    def _size(self, name: str) -> tuple[int, int] | None:
        """The picture's size in pixels; None for one the picture reader cannot read, which each
        place then holds as it was handed."""
        data, kind = self._held[name]
        try:
            read = pictures.read(data, f"picture.{'png' if kind == seam.PNG else 'jpg'}")
        except pictures.Refused:
            return None
        return read.width, read.height
