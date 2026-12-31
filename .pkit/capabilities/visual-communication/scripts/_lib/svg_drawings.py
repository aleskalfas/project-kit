"""A drawing: one SVG file of a library or of a piece, its colours named (visual-communication
DEC-097 points 1 to 3).

`read` reads a file's bytes: its proportions, from its `viewBox`; its colours, by their names
(`drawing_styles`); and what it holds that breaks point 2 or 3, each a `Problem` in words with
its fix. `recoloured` gives the same drawing in other colours, its file unchanged.

- **Listed, not guessed.** A file may hold the elements of `ELEMENTS` and the properties of
  `drawing_styles.PROPERTIES`, and nothing else, so what a browser comes to run or to fetch
  tomorrow is refused today.
- **What cannot be read at all** (`Unreadable`): a file that is no XML, or one with a document
  type, since a document type may name files and grow without bound; one whose root is no
  `svg`, or gives no `viewBox`; and one over `MOST_BYTES`. No program is handed such a file.

Every byte is untrusted: the reader opens no address, and stops at a document type. Standard
library only, beside the names' shape.
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any
from xml.parsers import expat

from _lib import drawing_styles

#: The extension of a drawing's file, and a drawing's bare name.
EXTENSION = "svg"
_BARE_NAME = re.compile(r"^[a-z][a-z0-9-]*\.svg$")

#: The most a drawing's file weighs, in bytes: 1 MB (DEC-097 point 3).
MOST_BYTES = 1_000_000

#: The labels of a drawing's findings (DEC-097 point 6): a file that cannot be read as one, a
#: colour that breaks point 2, and what point 3 refuses.
UNREADABLE = "svg-drawing-unreadable"
COLOUR = "svg-drawing-colour"
HOLDS = "svg-drawing-holds"
CODES = (UNREADABLE, COLOUR, HOLDS)

#: The elements a drawing's file may hold.
ELEMENTS = frozenset(
    {
        *("svg", "g", "defs", "symbol", "use", "title", "desc", "style"),
        *("path", "rect", "circle", "ellipse", "line", "polyline", "polygon"),
        *("linearGradient", "radialGradient", "stop", "pattern", "clipPath", "mask", "marker"),
        *("filter", "feBlend", "feColorMatrix", "feComponentTransfer", "feComposite"),
        *("feConvolveMatrix", "feDiffuseLighting", "feDisplacementMap", "feDistantLight"),
        *("feDropShadow", "feFlood", "feFuncA", "feFuncB", "feFuncG", "feFuncR"),
        *("feGaussianBlur", "feMerge", "feMergeNode", "feMorphology", "feOffset"),
        *("fePointLight", "feSpecularLighting", "feSpotLight", "feTile", "feTurbulence"),
    }
)

#: What each element a file may not hold is, in words, where it has a name of its own.
_REFUSED = {
    "script": "a script",
    "a": "a link",
    "foreignObject": "foreign content",
    **dict.fromkeys(("image", "feImage"), "an embedded picture"),
    **dict.fromkeys(("text", "tspan", "textPath", "tref"), "a text"),
    **dict.fromkeys(("font", "font-face", "glyph"), "a font"),
    **dict.fromkeys(
        ("animate", "animateColor", "animateMotion", "animateTransform", "set", "discard"),
        "an animation",
    ),
}

#: What mends a file that holds what point 3 refuses.
_FIX = "take it out of the file: a drawing holds shapes, gradients, masks and filters alone"

_SVG = "http://www.w3.org/2000/svg"
_XLINK = "http://www.w3.org/1999/xlink"
_XML = "http://www.w3.org/XML/1998/namespace"


def is_bare_name(name: object) -> bool:
    """Whether `name` is a drawing's bare name (DEC-025 point 2, DEC-097 point 1)."""
    return isinstance(name, str) and _BARE_NAME.match(name) is not None


@dataclass(frozen=True)
class Problem:
    """What breaks a point of DEC-097 in a drawing's file: its finding's label, what is wrong in
    words, which follow the file's name, and the fix."""

    code: str
    message: str
    fix: str


class Unreadable(Exception):
    """A file that cannot be read as a drawing; `problem` says why."""

    def __init__(self, message: str, fix: str) -> None:
        super().__init__(message)
        self.problem = Problem(UNREADABLE, message, fix)


@dataclass(frozen=True)
class Drawing:
    """A drawing read: the width and the height of its `viewBox`, which give its proportions;
    each colour it names, with its value, `#rrggbb` or `#rrggbbaa`; the names its paints use;
    what breaks point 2 or 3; and where its root closes, in the file's bytes."""

    width: float
    height: float
    colours: Mapping[str, str]
    used: tuple[str, ...]
    problems: tuple[Problem, ...]
    end: int

    def token_values(self) -> dict[str, dict[str, Any]]:
        """Each colour the file names, by its name, as a colour token's value."""
        return {name: token_value(colour) for name, colour in self.colours.items()}


def token_value(colour: str) -> dict[str, Any]:
    """A colour of the file as a DTCG colour's value."""
    channels = [int(colour[at : at + 2], 16) / 255 for at in range(1, len(colour), 2)]
    alpha = channels[3] if len(channels) > 3 else 1
    return {"colorSpace": "srgb", "components": channels[:3], "alpha": alpha}


def read(data: bytes) -> Drawing:
    """The drawing whose file's bytes are `data`. Raises Unreadable."""
    if len(data) > MOST_BYTES:
        raise Unreadable(
            f"weighs {len(data) / 1e6:.1f} MB, over the {MOST_BYTES // 10**6} MB a drawing takes",
            "draw it with fewer or simpler shapes",
        )
    try:
        data.decode("utf-8")
    except UnicodeDecodeError:
        raise Unreadable("is not written in UTF-8", "save it in UTF-8") from None
    reader = _Reader()
    try:
        reader.parser.Parse(data, True)
    except expat.ExpatError as exc:
        raise Unreadable(f"is no XML that can be read: {exc}", "save it again as SVG") from None
    return reader.drawing()


def recoloured(data: bytes, drawing: Drawing, colours: Mapping[str, str]) -> bytes:
    """The file `data`, read as `drawing`, with each colour `colours` names, by its name, at
    that value, `#rrggbb` or `#rrggbbaa`: a style of its own at the file's end, which wins over
    the file's rule."""
    given = {name: colour for name, colour in colours.items() if name in drawing.colours}
    if not given:
        return data
    style = f'<style xmlns="{_SVG}">{drawing_styles.bound(given)}</style>'.encode()
    return data[: drawing.end] + style + data[drawing.end :]


class _Reader:
    """Reads a file's elements in order, gathering its colours and what it may not hold."""

    def __init__(self) -> None:
        self.colours = drawing_styles.Colours()
        self.box: tuple[float, float] | None = None
        self.end = 0
        self._open: list[str] = []
        self._style: list[str] = []
        self.parser = expat.ParserCreate(namespace_separator=" ")
        self.parser.buffer_text = True
        self.parser.StartElementHandler = self._start
        self.parser.EndElementHandler = self._close
        self.parser.CharacterDataHandler = self._text
        self.parser.StartDoctypeDeclHandler = self._document_type
        self.parser.ProcessingInstructionHandler = self._instruction

    def drawing(self) -> Drawing:
        assert self.box is not None  # a file with no root is no XML, and a root sets it
        self.colours.close()
        problems = [
            *(
                Problem(HOLDS, f"holds {what}, which no drawing's file may", _FIX)
                for what in self.colours.held
            ),
            *(
                Problem(COLOUR, f"breaks the rule on its colours: {what}", "correct that colour")
                for what in self.colours.faults
            ),
        ]
        return Drawing(
            *self.box,
            colours=self.colours.named,
            used=tuple(sorted(name for name in self.colours.used if name in self.colours.named)),
            problems=tuple(problems),
            end=self.end,
        )

    def _document_type(self, *_: Any) -> None:
        raise Unreadable(
            "holds a document type, which may name other files",
            "take the `<!DOCTYPE …>` line out of the file",
        )

    def _instruction(self, target: str, _: str) -> None:
        self.colours.holds(
            "an outside address" if target == "xml-stylesheet" else f"the instruction `{target}`"
        )

    def _start(self, tag: str, attributes: dict[str, str]) -> None:
        space, _, name = tag.rpartition(" ")
        if not self._open:
            self._root(space, name, attributes)
        self._open.append(name)
        if space != _SVG:
            self.colours.holds("foreign content")
            return
        if name not in ELEMENTS:
            self.colours.holds(_REFUSED.get(name, f"the element `{name}`"))
            return
        if name == "style":
            self._style = []
            if attributes.get("media", "all").strip().lower() not in ("", "all"):
                self.colours.holds("a media query")
            return
        for attribute, value in attributes.items():
            self._attribute(attribute, value)

    def _root(self, space: str, name: str, attributes: Mapping[str, str]) -> None:
        if (space, name) != (_SVG, "svg"):
            raise Unreadable(f"is no SVG drawing: its root is `{name}`", "save it as SVG")
        try:
            box = [float(each) for each in re.split(r"[\s,]+", attributes["viewBox"].strip())]
            _, _, width, height = box
        except (KeyError, ValueError):
            width = height = 0.0
        if not (0 < width < math.inf and 0 < height < math.inf):
            raise Unreadable(
                "gives no `viewBox` of a width and a height, which its proportions are read from",
                'give its root a `viewBox`, such as `viewBox="0 0 512 512"`',
            )
        self.box = (width, height)

    def _attribute(self, attribute: str, value: str) -> None:
        space, _, name = attribute.rpartition(" ")
        if name == "href" and space in ("", _XLINK):
            if not value.strip().startswith("#"):
                self.colours.holds("an outside address")
        elif space == _XML and name == "base":
            self.colours.holds("an outside address")
        elif space:
            return  # another vocabulary's mark, which nothing draws
        elif name.lower().startswith("on"):
            self.colours.holds("an event's attribute")
        elif name == "style":
            self.colours.style(value)
        elif name == "systemLanguage":
            self.colours.holds("a part shown by the reader's language")
        elif name in drawing_styles.PROPERTIES or name.startswith("font"):
            self.colours.property(name, value)
        else:
            self.colours.addresses(value)

    def _text(self, text: str) -> None:
        if self._open and self._open[-1] == "style":
            self._style.append(text)

    def _close(self, tag: str) -> None:
        if self._open.pop() == "style" and tag == f"{_SVG} style":
            self.colours.rules("".join(self._style))
        if not self._open:
            self.end = self.parser.CurrentByteIndex
