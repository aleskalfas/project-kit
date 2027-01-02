"""The viewing step's tool: a renderer's drawn page as an image, and what the tool dropped
(visual-communication DEC-015 points 2 and 3).

This module alone calls the tool, resvg, through the pinned `resvg-py` wheel, as a library
in the command's own process. It reads the SVG renderer's pages. Reading them is how the
step works today, not what the step is, so nothing else of the step reads an SVG page.

- **The faces.** The tool ignores `@font-face`, so each face is taken out of the page's
  rules and handed over as a file, at the weight its rule names, in `folder`. The tool
  reads no font of the machine (DEC-004 point 9).
- **Family names.** Each family takes a name made here, in the faces and in the
  `font-family` the tool reads. The tool's parser keeps a CSS string's escapes in the name
  it looks up, so a brand's `&` or `"` would otherwise match no face, and its text would
  drop in silence. A rule and a text write one family as the same CSS string, so the
  names are joined on that string, undecoded.
- **Spans.** The tool shapes a chunk of text whole in each span's font, and keeps that
  span's part. Where the font lacks a character of the chunk, in any span, it turns to a
  face that holds it, and a face that holds the whole chunk replaces all of it. A page's
  faces hold only what they draw, so a strong span would mostly take the weight of the plain
  span beside it, or the reverse, and nothing says so. Each span is made a chunk of its own,
  so the tool shapes it alone, as the engine measured it (DEC-012 point 4).
- **What it dropped.** The tool returns only the image. It logs a family it could not
  match to the process's output, which names no run, and a text over a picture defeats a
  look for its ink in the image. So each span is drawn again alone: its line as the page
  sets it, the line's other spans unpainted, so nothing moves, on a swath of the page around
  its baseline. A span whose swath comes back as the same swath empty left no ink. That
  holds whatever the cause: a font the tool could not match, no paint, a colour with no
  opacity. A span whose ink lies wholly past an edge is off the page, its strong ink where
  it holds any, and any other is dropped for no ink, one cause to an entry (DEC-045 point 2).
  Over the page's other elements this draw asks nothing: a text in the colour of what lies
  beneath it was drawn.
- **What the page shows of a span.** Each span that drew ink is drawn alone, its letters
  opaque black, on a swath with room past the page, and read for its ink: what lies past the
  page's edge is cut. The page is then drawn whole twice, the span's letters opaque, black and
  then white, cropped to the span's ink: what the two draws show alike is covered. A cause is
  named where it hides at least the threshold of the span's strong ink, or takes an island of
  its ink, such as a dot: it hides some of the island wholly and leaves none of it showing at
  the island's level. Else it names nothing (DEC-045 point 1). The measure of islands is
  `islands`', which a browser's read takes too (DEC-054 point 2). The reads follow a group's
  move alone, so a page whose group does more fails (`_move_of`).
- **A title a picture draws** (`drawn_titles`, DEC-099 point 3) paints no letter of its own, so no
  read asks for its ink, and the caller's report names it.
- **Strokes that meet.** Where a span's hidden ink lies where its characters drawn to join and
  the next line's both draw, and the next line's shows, it counts as shown for the threshold
  and the share, and as hidden for islands (`meets`, DEC-081). The strokes of each line are
  drawn alone, every other cluster unpainted where its line sets it (`_strokes_alone`).
- **Regions.** The caller hands it the bands of a page too tall for one image, each a top
  and a height in the page's px, and it draws each as an image as wide as the page, at the
  one scale the caller gives (DEC-022 point 7). Handed none, it draws the page whole. What
  it dropped it reads on the whole page, once.
- **The first screen.** The caller may hand it too the regions of a page's first screen, and
  it draws each as it draws a band, at the same scale, apart from the page's own images
  (DEC-080 point 4).
- **What it is not asked.** A page with no size, or an image past `MOST_PIXELS`, fails here.
  The tool's own failure at such a size takes the process down, which no caller can catch.
"""

from __future__ import annotations

import base64
import copy
import io
import math
import re
import struct
import xml.etree.ElementTree as ET
from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

import resvg_py
from fontTools.ttLib import TTFont

from _lib import drawn_titles, meets, png
from _lib.islands import FAINT, STRONG, Pixel, takes_an_island
from _lib.viewing_browser import COVERED, CUT, NO_INK, OFF_THE_PAGE

#: The tool and what it reaches the capability through, as a report names them.
TOOL = {"name": "resvg", "version": resvg_py.__resvg_version__, "wheel": resvg_py.__version__}

#: The ground of every image: a page that draws none of its own lies on it (DEC-015 point 5).
GROUND = "#ffffff"

#: How far from a baseline a span's ink is looked for, in its font sizes, either way: the
#: reach of the swath a span is drawn alone on. Ink beyond it is reported dropped, which a
#: reader can see is wrong; it is never missed.
SWATH = 2

#: The most pixels an image takes, 512 MiB as the tool holds it. It draws so many in some two
#: seconds. Far past it the tool runs for minutes, then ends the process (`draw`).
MOST_PIXELS = 2**27

#: Where a PNG file's header gives the image's width and height.
PNG_SIZE = slice(16, 24)

SVG_NAMESPACE = "http://www.w3.org/2000/svg"
GROUP = f"{{{SVG_NAMESPACE}}}g"
STYLE = f"{{{SVG_NAMESPACE}}}style"
TEXT = f"{{{SVG_NAMESPACE}}}text"
SPAN = f"{{{SVG_NAMESPACE}}}tspan"

#: The colours a span's letters take where its strong ink is measured, and between which they
#: change where the page drawn whole is read (DEC-045 point 1).
INKS = ("#000000", "#ffffff")

#: The attributes that make a span's letters less than opaque.
OPACITIES = ("opacity", "fill-opacity")

#: The threshold's share of a span's em²: the least a cut or a cover must lose of the span's
#: strong ink to be named, both in image pixels, counted in the whole pixels it holds (DEC-045
#: point 1, `_least`). A smaller loss is a sliver. It is DEC-037's number, but whole image
#: pixels, not an area of device pixels: a box's edge hides whole rows here.
THRESHOLD = 0.01

#: The fewest pixels a cause must hide to be named, whatever the em: one, so a cause that hides
#: nothing names nothing where the threshold holds no whole pixel, below an em of 10
#: (DEC-045 point 1).
FEWEST = 1

#: A group's attributes that leave a text where its moves put it: the renderer's own marks,
#: and its move (DEC-045 point 1).
GROUP_MARKS = "data-"

#: The attributes the page's root may carry: its size and view, and its marks. None is a
#: presentation attribute a text inherits, so a swath drawn of one text inherits nothing it lacks
#: (DEC-045 point 1).
ROOT_ATTRIBUTES = ("width", "height", "viewBox")

#: A CSS string as the canvas (`canvas.py`) writes one.
CSS_STRING = r'"(?:[^"\\]|\\.)*"'

#: An `@font-face` rule of the SVG renderer's.
FACE = re.compile(
    rf"@font-face\{{font-family:(?P<family>{CSS_STRING});font-weight:(?P<weight>\d+);"
    r"src:url\(data:font/\w+;base64,(?P<data>[A-Za-z0-9+/=]+)\)[^}]*\}"
)

#: A group's move, the only transform the SVG renderer writes.
MOVE = re.compile(r"translate\(([^,]+),([^)]+)\)")

#: The name records of a font that could name it otherwise than the family given it.
FONT_NAMES = (1, 2, 3, 4, 6, 16, 17, 21, 22)

#: How much of a line's width lies before the place an anchor holds it at.
ANCHORED = {"middle": 0.5, "end": 1.0}

ET.register_namespace("", SVG_NAMESPACE)


class ToolFailed(Exception):
    """The tool could not draw a page."""


@dataclass(frozen=True)
class Dropped:
    """What the tool drew nothing of in one text: its trace id, the characters, whether
    they are the whole text or one span of it, the part of a run on one line, and why:
    `NO_INK` or `OFF_THE_PAGE` (DEC-045 point 2)."""

    element: str
    text: str
    whole: bool
    why: str


@dataclass(frozen=True)
class Lost:
    """A span the page shows in part: its trace id, its characters, its cause, `CUT` or
    `COVERED`, the share of its ink the cause loses, and whether the cause takes an island of
    its ink (DEC-045 points 1 and 2). The share is of its strong ink where it holds any,
    and else of its ink at `FAINT`."""

    element: str
    text: str
    why: str
    share: float
    island: bool = False


@dataclass(frozen=True)
class _Strong:
    """A span's strong ink on its swath: how many pixels of it, how many lie past the page's
    edge, where on the page those on it lie, the page's width in columns, the swath's place and
    rows, its pixels' samples, whether its ink comes near the swath's sides, and the span's em
    in image pixels. And its ink at `FAINT`, strong ink among it, each pixel's darkest sample
    by where it lies, and which of those pixels lie past the page's edge."""

    found: int
    past: int
    on_page: list[Pixel]
    columns: int
    top: float
    reach: float
    rows: int
    step: int
    spills: bool = False
    em: float = 0.0
    ink: Mapping[Pixel, int] = field(default_factory=dict[Pixel, int])
    beyond: frozenset[Pixel] = frozenset()

    @property
    def wholly_past(self) -> bool:
        """Whether the span's ink lies wholly past the page's edge: its strong ink where it
        holds any, and else its ink at `FAINT` (DEC-045 point 2)."""
        if self.found:
            return not self.on_page
        return bool(self.ink) and len(self.beyond) == len(self.ink)


@dataclass(frozen=True)
class _View:
    """A box of a span's swath that holds its ink on the page, in the swath's pixels: its first
    row and column, its height and width, and how its pixels lie on the page: the page's px
    to a column, where the swath's first row lies down the page and its px to a row, and the
    samples of a pixel."""

    top: int
    left: int
    height: int
    width: int
    to_page: float
    origin: float
    to_swath: float
    step: int

    @classmethod
    def of(cls, strong: _Strong, page_width: float) -> _View:
        """The box of `strong`'s ink on its page, on a page `page_width` px wide."""
        rows, columns = zip(
            *(pixel for pixel in strong.ink if pixel not in strong.beyond), strict=True
        )
        top, left = min(rows), min(columns)
        return cls(
            top,
            left,
            max(rows) - top + 1,
            max(columns) - left + 1,
            page_width / strong.columns,
            strong.top,
            2 * strong.reach / strong.rows,
            strong.step,
        )

    def page(self) -> dict[str, str]:
        """The page's root's size and view that draw this box, a pixel to each of its own."""
        return self.local((0.0, 0.0))

    def local(self, at: tuple[float, float]) -> dict[str, str]:
        """The size and view of a swath of a text alone that draw this box, the text standing
        `at` across and down the page."""
        return {
            "width": str(self.width),
            "height": str(self.height),
            "preserveAspectRatio": "none",
            "viewBox": (
                f"{self.left * self.to_page - at[0]} "
                f"{self.origin + self.top * self.to_swath - at[1]} "
                f"{self.width * self.to_page} {self.height * self.to_swath}"
            ),
        }


@dataclass(frozen=True)
class Image:
    """A page drawn whole, or one of its bands: the PNG file's bytes, and its size in pixels."""

    image: bytes
    width: int
    height: int


@dataclass(frozen=True)
class Drawing:
    """A page drawn: an image of the whole page, or of each region handed, in order, and what
    the tool dropped on the page, and each span it drew in part; and an image of each region
    of its first screen handed, in order, none where none is."""

    images: tuple[Image, ...]
    dropped: tuple[Dropped, ...]
    lost: tuple[Lost, ...] = ()
    screen: tuple[Image, ...] = ()


def draw(
    svg: str,
    scale: float,
    folder: Path,
    widths: Mapping[str, Sequence[float]],
    *,
    regions: Sequence[tuple[float, float]] = (),
    screen: Sequence[tuple[float, float]] = (),
) -> Drawing:
    """The SVG page `svg` at `scale` image pixels to a px, on the ground: an image of each of
    `regions`, each a top and a height in the page's px, as wide as the page, or one image of
    the whole page where it holds none; and an image of each of `screen`, the regions of its
    first screen, drawn as `regions` are (DEC-080 point 4). `widths` gives the width the engine
    measured of each line of each text, by its trace id. Writes the page's faces in `folder`,
    which the caller removes. Raises ToolFailed."""
    page = _Page(svg, folder, widths)
    if regions:
        images = tuple(
            page.region(top, height, scale, number)
            for number, (top, height) in enumerate(regions, 1)
        )
    else:
        images = (page.image(scale),)
    shown = tuple(
        page.region(top, height, scale, number) for number, (top, height) in enumerate(screen, 1)
    )
    dropped, lost = page.read(images[0].width / page.width)
    return Drawing(images, tuple(dropped), tuple(lost), shown)


def _pixels(length: float, scale: float) -> int:
    """How many pixels of an image `length` px take at `scale`, whole."""
    return math.ceil(round(length * scale, 6))


def _least(em: float) -> int:
    """The fewest pixels of a span's strong ink a cause must hide to be named, at the span's em
    in image pixels, the threshold: the whole pixels its share of the em squared holds, and
    never fewer than `FEWEST` (DEC-045 point 1). Ink is counted in whole pixels, and a háček's
    few come to fewer than their share of the em squared at some ems, so the threshold is cut
    to the whole pixels it holds. The product is rounded to six places before it is cut, so an
    em whose threshold falls on a whole pixel, such as 20 or 40, takes that pixel."""
    return max(math.floor(round(THRESHOLD * em**2, 6)), FEWEST)


def _share(strong: _Strong, lost: Collection[Pixel]) -> float:
    """The share of a span's ink that a cause's `lost` pixels are: of its strong ink where it
    holds any, and else of its ink at `FAINT`, so a faint mark lost whole reads all of it
    (DEC-045 point 2)."""
    if strong.found:
        return sum(strong.ink[pixel] <= STRONG for pixel in lost) / strong.found
    return len(lost) / len(strong.ink) if strong.ink else 0.0


class _Page:
    """A page as the tool is given it: its faces in files, its fonts named for them, and each
    span of a line an element and a chunk of its own."""

    def __init__(self, svg: str, folder: Path, widths: Mapping[str, Sequence[float]]) -> None:
        self.root = ET.fromstring(svg)
        self.width = float(self.root.attrib["width"])
        self.height = float(self.root.attrib["height"])
        for name in self.root.attrib:
            if name not in ROOT_ATTRIBUTES and not name.startswith(GROUP_MARKS):
                raise ToolFailed(
                    f"the page's root carries `{name}`, which a swath drawn of one text does not "
                    f"inherit: the swaths carry the page's rules and no root attribute"
                )
        self.fonts: list[str] = []
        self.style = ""
        self.widths = widths
        self._blanks: dict[tuple[int, int], bytes] = {}
        self._hand_over_faces(folder)
        self._set_spans_apart(widths)

    def _hand_over_faces(self, folder: Path) -> None:
        """Write each face of the page's rules as a file, and name the page's fonts for
        them. A text whose family no rule names keeps its name, which matches no face."""
        style = next(self.root.iter(STYLE))
        names: dict[str, str] = {}
        for number, face in enumerate(FACE.finditer(style.text or "")):
            name = names.setdefault(face["family"], f"pkit-face-{len(names)}")
            path = folder / f"{name}-{number}.font"
            _save_as(base64.b64decode(face["data"]), name, int(face["weight"]), path)
            self.fonts.append(str(path))
        style.text = FACE.sub("", style.text or "")
        self.style = style.text
        for element in self.root.iter():
            family = element.get("font-family")
            if family:
                named = re.sub(CSS_STRING, lambda found: names.get(found[0], found[0]), family)
                element.set("font-family", named)

    def _set_spans_apart(self, widths: Mapping[str, Sequence[float]]) -> None:
        """Make each span of a line a chunk of its own. An absolute `y` starts one, and leaves
        the pen where the span before it stopped. The tool anchors each chunk alone, so a line
        of spans anchored at its middle or its end starts where its width puts it."""
        for text in self.root.iter(TEXT):
            before = ANCHORED.get(text.get("text-anchor", ""), 0.0)
            for place, line in enumerate(text.findall(SPAN)):
                spans = _spans(line)
                for span in spans[1:]:
                    span.set("y", line.attrib["y"])
                if before and len(spans) > 1:
                    width = widths[text.attrib["data-id"]][place]
                    line.set("x", str(float(line.attrib["x"]) - before * width))
                    line.set("text-anchor", "start")

    def image(self, scale: float) -> Image:
        """The whole page at `scale`, its long edge set whole."""
        self._sized()
        longest = max(self.width, self.height)
        long_edge = _pixels(longest, scale)
        if self.width * self.height * (long_edge / longest) ** 2 > MOST_PIXELS:
            raise ToolFailed(
                f"at {long_edge} pixels on its long edge the page takes more than {MOST_PIXELS}"
            )
        side = "width" if self.width >= self.height else "height"
        svg = ET.tostring(self.root, encoding="unicode")
        return _image(self._tool(svg, background=GROUND, **{side: long_edge}))

    def region(self, top: float, height: float, scale: float, number: int) -> Image:
        """Band `number` of the page, from `top` down `height` px, as wide as the page, at
        `scale`: the page's own view of it, stretched to whole pixels."""
        self._sized()
        size = (_pixels(self.width, scale), _pixels(height, scale))
        if size[0] * size[1] > MOST_PIXELS:
            raise ToolFailed(
                f"at {scale:g} pixels to a px band {number} of the page takes more than "
                f"{MOST_PIXELS}"
            )
        svg = self._svg_of(
            {
                "width": str(size[0]),
                "height": str(size[1]),
                "viewBox": f"0 {top!r} {self.width!r} {height!r}",
                "preserveAspectRatio": "none",
            }
        )
        return _image(self._tool(svg, background=GROUND))

    def _sized(self) -> None:
        if min(self.width, self.height) <= 0:
            raise ToolFailed(f"the page measures {self.width:g} by {self.height:g} px")

    def _svg_of(self, view: Mapping[str, str]) -> str:
        """The page as text, its root's size and view set to `view` and set back after."""
        held = {name: self.root.get(name) for name in view}
        self.root.attrib.update(view)
        try:
            return ET.tostring(self.root, encoding="unicode")
        finally:
            for name, value in held.items():
                if value is None:
                    self.root.attrib.pop(name, None)
                else:
                    self.root.set(name, value)

    def read(self, scale: float) -> tuple[list[Dropped], list[Lost]]:
        """What the tool drew nothing of on this page, and each span it drew in part, at
        `scale` image pixels to a px."""
        dropped: list[Dropped] = []
        lost: list[Lost] = []
        for text, x, y in self._texts(self.root, 0.0, 0.0):
            element = text.get("data-id", "")
            nothing: list[tuple[str, str]] = []
            shown = False
            lines = text.findall(SPAN)
            for place, line in enumerate(lines):
                after = lines[place + 1] if place + 1 < len(lines) else None
                for index, span in enumerate(line):
                    if not (span.text or "").strip():
                        continue
                    strong = self._strong(text, line, index, (x, y), scale)
                    if strong.wholly_past:
                        nothing.append((span.text or "", OFF_THE_PAGE))
                    elif not self._drew(text, line, index, (x, y), scale):
                        far = not strong.ink and self._beyond(text, line, place, x)
                        nothing.append((span.text or "", OFF_THE_PAGE if far else NO_INK))
                    else:
                        shown = True
                        lost.extend(self._partly(text, line, index, after, strong, (x, y)))
            if nothing and not shown and len({why for _, why in nothing}) == 1:
                whole = " ".join("".join(each.itertext()) for each in lines)
                dropped.append(Dropped(element, whole, True, nothing[0][1]))
            else:
                dropped.extend(Dropped(element, part, False, why) for part, why in nothing)
        return dropped, lost

    def _texts(
        self, node: ET.Element, x: float, y: float
    ) -> Iterator[tuple[ET.Element, float, float]]:
        """Each text under `node`, with where it stands in the page: the sum of its groups'
        moves. A group that does more than move its texts and name itself raises ToolFailed:
        the reads of cover and cut draw a text alone at its place, so a clip, a mask, an
        opacity or another transform on a group would read as a cover (DEC-045 point 1)."""
        for child in node:
            if child.tag == TEXT:
                if drawn_titles.MARK not in child.attrib:  # a picture draws it, whatever it holds
                    yield child, x, y
            elif child.tag == GROUP:
                dx, dy = self._move_of(child)
                yield from self._texts(child, x + dx, y + dy)

    def _move_of(self, group: ET.Element) -> tuple[float, float]:
        """How far `group` moves what it holds. Raises ToolFailed for a group that does
        anything else to it."""
        for name in group.attrib:
            if name != "transform" and not name.startswith(GROUP_MARKS):
                raise ToolFailed(
                    f"the group `{group.get('data-id', '')}` carries `{name}`, which the read of "
                    f"cover and cut does not follow: it follows a group's move alone"
                )
        if "transform" not in group.attrib:
            return 0.0, 0.0
        moved = MOVE.fullmatch(group.attrib["transform"])
        if moved is None:
            raise ToolFailed(
                f"the group `{group.get('data-id', '')}` carries the transform "
                f"`{group.attrib['transform']}`, which the read of cover and cut does not "
                f"follow: it follows a move alone"
            )
        return float(moved[1]), float(moved[2])

    def _drew(
        self,
        text: ET.Element,
        line: ET.Element,
        index: int,
        at: tuple[float, float],
        scale: float,
    ) -> bool:
        """Whether span `index` of `line` leaves any ink on the page in its own paint: drawn
        alone, its line kept whole and every other span unpainted, on the swath of the page
        around the line."""
        sizes = [float(each.get("font-size", "0")) for each in (text, *line)]
        reach = SWATH * max(sizes)
        baseline = at[1] + float(line.get("y", "0"))
        top = max(baseline - reach, 0.0)
        height = min(baseline + reach, self.height) - top
        if height <= 0:
            return False
        size = (math.ceil(self.width * scale), math.ceil(height * scale))
        swath = ET.Element(
            f"{{{SVG_NAMESPACE}}}svg",
            {
                "width": str(size[0]),
                "height": str(size[1]),
                "viewBox": f"{-at[0]} {top - at[1]} {self.width} {height}",
            },
        )
        self._carry_style(swath)
        alone = ET.SubElement(swath, TEXT, text.attrib)
        drawn = copy.deepcopy(line)
        for place, span in enumerate(drawn):
            if place != index:
                span.set("fill", "none")
                span.attrib.pop("fill-opacity", None)
        alone.append(drawn)
        return self._tool(ET.tostring(swath, encoding="unicode")) != self._blank(size)

    def _strong(
        self,
        text: ET.Element,
        line: ET.Element,
        index: int,
        at: tuple[float, float],
        scale: float,
    ) -> _Strong:
        """The strong ink of span `index` of `line`, and its ink at `FAINT` (DEC-045 point 1):
        the span drawn alone, its letters opaque black, on a swath that reaches a page's width
        past each side of the page, and two of the span's largest font sizes either way of its
        baseline, past the page's top and foot too. The swath is first drawn with room for two
        of the span's largest font sizes past each side, and drawn again with a page's width
        where it shows no ink, or the ink comes within one such size of the swath's side, since
        the draw is the more costly the wider the swath."""
        em = float(
            line[index].get("font-size") or line.get("font-size") or text.get("font-size") or 0
        )
        size = max(float(each.get("font-size", "0")) for each in (text, *line))
        columns, rows = math.ceil(self.width * scale), math.ceil(2 * SWATH * size * scale)
        if em <= 0 or rows <= 0:
            return _Strong(0, 0, [], columns, 0.0, 0.0, 0, 0)
        tight = min(math.ceil(SWATH * size * scale), columns)
        found = self._swath(text, line, index, at, scale, tight, size)
        if tight < columns and (found.spills or not found.ink):
            found = self._swath(text, line, index, at, scale, columns, size)
        return replace(found, em=em * scale)

    def _swath(
        self,
        text: ET.Element,
        line: ET.Element,
        index: int,
        at: tuple[float, float],
        scale: float,
        lead: int,
        size: float,
    ) -> _Strong:
        """The strong ink of the span, and its ink at `FAINT`, on a swath with `lead` pixels of
        room past each side of the page."""
        reach = SWATH * size
        top = at[1] + float(line.get("y", "0")) - reach
        columns, rows = math.ceil(self.width * scale), math.ceil(2 * reach * scale)
        to_page = self.width / columns
        swath = ET.Element(
            f"{{{SVG_NAMESPACE}}}svg",
            {
                "width": str(columns + 2 * lead),
                "height": str(rows),
                "preserveAspectRatio": "none",
                "viewBox": (
                    f"{-at[0] - lead * to_page} {top - at[1]} "
                    f"{(columns + 2 * lead) * to_page} {2 * reach}"
                ),
            },
        )
        attributes = {name: value for name, value in text.attrib.items() if name not in OPACITIES}
        self._carry_style(swath)
        alone = ET.SubElement(swath, TEXT, attributes)
        drawn = copy.deepcopy(line)
        for place, each in enumerate(drawn):
            for name in OPACITIES:
                each.attrib.pop(name, None)
            each.set("fill", INKS[0] if place == index else "none")
        alone.append(drawn)
        picture = png.read(self._tool(ET.tostring(swath, encoding="unicode"), background=GROUND))
        samples = png.samples(picture)
        step = picture.channels
        near = math.ceil(size * scale)
        found = past = 0
        spills = False
        on_page: list[Pixel] = []
        ink: dict[Pixel, int] = {}
        beyond: set[Pixel] = set()
        for row in range(rows):
            y = top + (row + 0.5) * 2 * reach / rows
            outside = not 0 <= y < self.height
            start = row * picture.width * step
            stretch = samples[start : start + picture.width * step]
            first = (len(stretch) - len(stretch.lstrip(b"\xff"))) // step
            last = len(stretch.rstrip(b"\xff")) // step
            for column in range(first, last + 1):
                at_pixel = column * step
                dark = min(stretch[at_pixel : at_pixel + 3])
                if dark > FAINT:
                    continue
                pixel = (row, column - lead)
                ink[pixel] = dark
                spills = spills or column < near or column >= picture.width - near
                gone = outside or not lead <= column < lead + columns
                if gone:
                    beyond.add(pixel)
                if dark > STRONG:
                    continue
                found += 1
                if gone:
                    past += 1
                else:
                    on_page.append(pixel)
        return _Strong(
            found,
            past,
            on_page,
            columns,
            top,
            reach,
            rows,
            step,
            spills,
            ink=ink,
            beyond=frozenset(beyond),
        )

    def _partly(
        self,
        text: ET.Element,
        line: ET.Element,
        index: int,
        after: ET.Element | None,
        strong: _Strong,
        at: tuple[float, float],
    ) -> Iterator[Lost]:
        """Each cause, `CUT` then `COVERED`, that hides at least the threshold of span `index`
        of `line`'s strong ink, or takes an island of its ink, with its share (DEC-045 points 1
        and 2). Each cause is judged alone. The page is drawn whole on the span's ink, its
        letters black and then white (`_shown`): a pixel it shows alike in both is hidden. A
        hidden pixel where its strokes meet those of the line `after` counts as shown for the
        threshold and the share, and as hidden for the island (`_meets`, DEC-081 point 1)."""
        span = line[index]
        element = text.get("data-id", "")
        if not strong.ink:
            return
        least = _least(strong.em)
        cut = takes_an_island(strong.ink, strong.beyond)
        if strong.past >= least or cut:
            yield Lost(element, span.text or "", CUT, _share(strong, strong.beyond), cut)
        if len(strong.beyond) == len(strong.ink):
            return
        shows = self._shown(span, strong)
        hidden = [pixel for pixel, shown in shows.items() if not shown]
        met = self._meets(text, line, index, after, _View.of(strong, self.width), hidden, at)
        kept = [pixel for pixel in hidden if pixel not in met]
        lost = sum(strong.ink[pixel] <= STRONG for pixel in kept)
        covered = takes_an_island(strong.ink, hidden, shows)
        if lost >= least or covered:
            yield Lost(element, span.text or "", COVERED, _share(strong, kept), covered)

    def _meets(
        self,
        text: ET.Element,
        line: ET.Element,
        index: int,
        after: ET.Element | None,
        view: _View,
        hidden: Collection[Pixel],
        at: tuple[float, float],
    ) -> frozenset[Pixel]:
        """The pixels of `hidden` where span `index` of `line`'s strokes meet those of the line
        `after` (`meets.met`, DEC-081 point 2). The span's characters drawn to join, and the
        line after's, are each drawn alone, as are both lines' letters, in the counting draw on
        `view`; and the page is drawn whole with the line after's letters black and then
        white, which says where its ink is hidden wholly. None are drawn where nothing is
        hidden, where the span holds no character drawn to join, or where the line after holds
        none."""
        if (
            not hidden
            or after is None
            or not meets.holds_one(line[index].text or "")
            or not any(meets.holds_one(each.text or "") for each in after)
        ):
            return frozenset()
        everything = range(len(after))
        return meets.met(
            hidden,
            own=self._counted(text, line, [index], view, at, joining=True),
            own_letters=self._counted(text, line, [index], view, at, joining=False),
            after=self._counted(text, after, everything, view, at, joining=True),
            after_letters=self._counted(text, after, everything, view, at, joining=False),
            after_shows=self._shown_on(list(after), view),
        )

    def _counted(
        self,
        text: ET.Element,
        line: ET.Element,
        indices: Iterable[int],
        view: _View,
        at: tuple[float, float],
        *,
        joining: bool,
    ) -> dict[Pixel, int]:
        """The counted ink on `view` of the spans `indices` of `line`, drawn alone in the
        counting draw, each pixel's darkest sample by where it lies: their letters, or, where
        `joining`, their clusters drawn to join alone, every other cluster unpainted where the
        line sets it (DEC-081 point 2)."""
        painted = set(indices)
        swath = ET.Element(f"{{{SVG_NAMESPACE}}}svg", view.local(at))
        attributes = {name: value for name, value in text.attrib.items() if name not in OPACITIES}
        self._carry_style(swath)
        alone = ET.SubElement(swath, TEXT, attributes)
        drawn = copy.deepcopy(line)
        for place, each in enumerate(drawn):
            for name in OPACITIES:
                each.attrib.pop(name, None)
            if place not in painted:
                each.set("fill", "none")
            elif joining:
                _strokes_alone(each)
            else:
                each.set("fill", INKS[0])
        alone.append(drawn)
        picture = png.read(self._tool(ET.tostring(swath, encoding="unicode"), background=GROUND))
        samples = png.samples(picture)
        step = picture.channels
        counted: dict[Pixel, int] = {}
        for row in range(view.height):
            for column in range(view.width):
                at_pixel = (row * view.width + column) * step
                dark = min(samples[at_pixel : at_pixel + 3])
                if dark <= FAINT:
                    counted[view.top + row, view.left + column] = dark
        return counted

    def _shown(self, span: ET.Element, strong: _Strong) -> dict[Pixel, int]:
        """How much of each pixel of `span`'s ink on the page the page drawn whole shows, each
        pixel as a row of the swath and a column of the page (`_shown_on`)."""
        shows = self._shown_on([span], _View.of(strong, self.width))
        return {
            pixel: shown
            for pixel, shown in shows.items()
            if pixel in strong.ink and pixel not in strong.beyond
        }

    def _shown_on(self, spans: Sequence[ET.Element], view: _View) -> dict[Pixel, int]:
        """How much of the ink of `spans` the page drawn whole shows at each pixel of `view`, each
        as a row of the swath and a column of the page: drawn on `view`, their letters black and
        then white, the greatest difference of the pixel's samples between the two, from 0,
        hidden, to `islands.ALL`."""
        black, white = (self._with_ink(spans, ink, view.page()) for ink in INKS)
        shows: dict[Pixel, int] = {}
        for row in range(view.height):
            for column in range(view.width):
                each = (row * view.width + column) * view.step
                dark, light = black[each : each + 3], white[each : each + 3]
                shows[view.top + row, view.left + column] = (
                    0
                    if dark == light
                    else max(
                        abs(dark[0] - light[0]), abs(dark[1] - light[1]), abs(dark[2] - light[2])
                    )
                )
        return shows

    def _with_ink(self, spans: Sequence[ET.Element], ink: str, view: Mapping[str, str]) -> bytes:
        """The samples of the page drawn whole as `view` gives it, the letters of `spans` opaque
        in `ink` and all else as it stands. The spans' opacities are set to 1, not taken off: a
        span in the look of its text's first run carries no paint of its own, and inherits the
        `fill-opacity` the canvas writes on the text for a translucent colour. So a pixel the
        page shows whole changes by `islands.ALL`, whatever the alpha of the span's paint
        (DEC-045 point 1)."""
        held = [{name: span.get(name) for name in ("fill", *OPACITIES)} for span in spans]
        for span in spans:
            for name in OPACITIES:
                span.set(name, "1")
            span.set("fill", ink)
        try:
            return png.samples(png.read(self._tool(self._svg_of(view), background=GROUND)))
        finally:
            for span, kept in zip(spans, held, strict=True):
                for name, value in kept.items():
                    if value is None:
                        span.attrib.pop(name, None)
                    else:
                        span.set(name, value)

    def _carry_style(self, swath: ET.Element) -> None:
        """Give a swath the page's own rules, `text{white-space:pre}` among them, so a text on
        it keeps the advance and the spaces it has on the page (DEC-045 point 1). resvg 0.48
        reads that rule in neither the page nor a swath, so this changes no pixel today; it
        holds the swaths to the page's if resvg comes to read it. The page's root carries no
        presentation attribute for a swath to inherit: `_Page.__init__` fails a root that does."""
        if self.style:
            ET.SubElement(ET.SubElement(swath, f"{{{SVG_NAMESPACE}}}defs"), STYLE).text = self.style

    def _beyond(self, text: ET.Element, line: ET.Element, place: int, at: float) -> bool:
        """Whether the engine's own geometry puts the whole of `line` past a side of the page:
        where the read of ink finds none because the line starts further past a side than the
        room the draw holds (DEC-045 point 2)."""
        measured = self.widths.get(text.get("data-id", ""), ())
        width = measured[place] if place < len(measured) else 0.0
        anchor = line.get("text-anchor") or text.get("text-anchor") or "start"
        start = at + float(line.get("x", "0")) - ANCHORED.get(anchor, 0.0) * width
        return start >= self.width or start + width <= 0

    def _blank(self, size: tuple[int, int]) -> bytes:
        """The swath of `size` pixels with nothing drawn on it."""
        if size not in self._blanks:
            empty = ET.Element(
                f"{{{SVG_NAMESPACE}}}svg", {"width": str(size[0]), "height": str(size[1])}
            )
            self._blanks[size] = self._tool(ET.tostring(empty, encoding="unicode"))
        return self._blanks[size]

    def _tool(self, svg: str, **options: Any) -> bytes:
        """The one call of the tool. It reads the page's faces, and none of the machine's."""
        try:
            return bytes(
                resvg_py.svg_to_bytes(
                    svg_string=svg, font_files=self.fonts, skip_system_fonts=True, **options
                )
            )
        except ValueError as exc:
            raise ToolFailed(str(exc)) from exc


def _strokes_alone(span: ET.Element) -> None:
    """Paint `span`'s clusters drawn to join alone, opaque black, each where its line sets it:
    its text split into a span for each run of clusters of one kind, those of letters
    unpainted, so the tool shapes the chunk as before (DEC-081 point 2)."""
    parts: list[tuple[bool, str]] = []
    for cluster in meets.clusters(span.text or ""):
        joining = meets.drawn_to_join(cluster)
        if parts and parts[-1][0] == joining:
            parts[-1] = (joining, parts[-1][1] + cluster)
        else:
            parts.append((joining, cluster))
    span.text = None
    span.set("fill", "none")
    for joining, part in parts:
        ET.SubElement(span, SPAN, {"fill": INKS[0] if joining else "none"}).text = part


def _image(png: bytes) -> Image:
    width, height = struct.unpack(">II", png[PNG_SIZE])
    return Image(png, width, height)


def _spans(line: ET.Element) -> list[ET.Element]:
    """The spans of `line`, in order, each made an element of its own: a span the renderer
    wrote bare, as the text's own, takes a `<tspan>` of no attributes, so it can be set apart
    and unpainted alone."""
    spans: list[ET.Element] = []
    bare = line.text
    line.text = None
    if bare:
        spans.append(_bare(line, 0, bare))
    for child in list(line)[len(spans) :]:
        spans.append(child)
        tail = child.tail
        child.tail = None
        if tail:
            spans.append(_bare(line, list(line).index(child) + 1, tail))
    return spans


def _bare(line: ET.Element, place: int, text: str) -> ET.Element:
    span = ET.Element(SPAN)
    span.text = text
    line.insert(place, span)
    return span


def _save_as(data: bytes, family: str, weight: int, path: Path) -> None:
    """Write the font `data` at `path`, under `family` at `weight` alone."""
    font = TTFont(io.BytesIO(data), recalcTimestamp=False)
    names = font["name"]
    for number in FONT_NAMES:
        names.removeNames(nameID=number)
    for number in (1, 4, 6):
        names.setName(family, number, 3, 1, 0x409)
    font["OS/2"].usWeightClass = weight
    font.save(path)
