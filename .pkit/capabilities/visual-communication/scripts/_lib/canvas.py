"""The canvas: a scene projected onto a page, and written as SVG (visual-communication DEC-005
points 4, 5, 9 and 10).

The SVG renderer (`plugins/svg.py`) draws through it. A second renderer, or a second form of
the SVG renderer's file, subclasses it, and replaces only what differs, each in a method of
its own:

- **How a paint is written:** `_paint_attributes`. Which colour a role takes, and the loss of
  a role with none, stay here, in `_paint`.
- **How a gradient is written:** `_lit`, which gives the paint of a part whose colour gives it
  one, laid by `gradient_laying`, and None where the part takes its plain colour. `_defined`
  names a gradient the page defines once, and `_gradient_definitions` writes them.
- **The arrow markers:** `_markers`, which keys them on the colour a stroke is written in, so
  a subclass that writes a paint otherwise replaces it too. `_arrow_markers` defines what it
  recorded, each through `_marker`, which draws the triangle in the paint it is handed.
- **A rule of the page:** `_rules`, which writes nothing here. A subclass that repaints the
  page by a rule writes it after the page's style, once its elements are drawn.
- **A picture:** `_image`, which draws the picture of the combination drawn through
  `_picture`. A subclass that shows another picture in another combination draws each
  through `_picture` too.
- **The font faces:** `_font_faces`, which writes those of a page. A text records what it
  draws in each, whichever writes them.
- **A span's placing:** `_span_place`, handed where the engine's widths start each span
  (`placed`). Here it places a span only on a line that holds a sign or a ground.
- **A text as a whole:** `_text`, for a renderer that writes no SVG text. It reads a text
  through `_text_lines`, which keeps its baselines, the run of each span, and what each face
  draws, whichever writes them.

The rest is how a scene is projected, whatever writes it: a stroke's inset, a text's
anchoring, its baselines and the placing of its lines. What a subclass in another module
writes with lies here too: `font_families`, `css_string`, and `find`, which finds a page in the
tree; `number` and `attribute_text` are `svg_text`'s.

The canvas is no plugin. It lies outside `plugins/`, so the seam never reads it as one, and a
renderer hands it its declaration, which names the renderer in each page and each loss and
says what it draws.

- **Colours** stay roles in the scene. The canvas takes each from the brand's resolved values
  in the combination it draws (`colours`), as `#rrggbb` with an opacity where the colour is
  translucent. A role with no colour there is left out, and reported.
- **A gradient** (DEC-095 points 3 and 7) paints the fill of a box or an ellipse, the edge that
  shares its colour, and a line, from the plain sRGB stops its colour holds: a
  `linearGradient` or a `radialGradient` in the part's own coordinates, defined once for each
  place it lies. An arrowhead takes the gradient's colour at its end. A line the engine marks
  as one that can carry none draws plain, and is reported.
- **A box's shadow** (DEC-098 points 4 and 5) is drawn just before its box, from the layers the
  brand gives its role in the combination drawn (`svg_shadows`). A box that names one and has
  neither fill nor stroke draws its shadow alone. Under a reader's forced colours a rule hides
  it.
- **A box of glass** (DEC-100 point 3) is drawn in its plain colour, and reported, by a renderer
  whose declaration does not say its medium draws glass.
- **Fonts** are embedded as `@font-face` from the brand's committed files, never the
  machine's: each family's file subset to the characters the page draws in it. A family's
  name is written as a CSS string (`css_string`), so no name a brand gives can end the
  style element, start another element, or leave the file malformed XML. A file the engine
  could measure from may still fail to subset, which raises `UnreadableFont`.
- **Text** is drawn as the engine measured it: each of its lines as given, at its own
  baseline, anchored at the start, the middle or the end of the text's width. The
  `<text>` takes the font and the paint of the text's first run; each span of a run that
  looks otherwise is a `<tspan>` with its own (DEC-012). A text of one run is drawn as
  format 1 drew it.
- **A run's sign and ground** (DEC-036 point 3). On a line that holds either, each span
  starts where the engine's widths place it, after the room the engine gave a ground's
  start and a sign (`placed`). Before the text, so behind it, each piece of a ground is a
  `<path>` in its role, its corners rounded where the ground starts and ends and square
  where a line breaks it (`ground_path`), and each sign is a `<path>` of its outline,
  moved to its square, filled by its rule in its run's paint. They name their text as
  `data-ground` and `data-sign`. A line of neither is drawn as before.
- **A line** whose route turns, a tie's connector, is a `<polyline>` through its points,
  or a `<path>` whose turns are arcs where it holds a radius, `rx` (`course_path`), and
  names the elements its ends meet (`data-start`, `data-end`). An arrowhead is a marker
  the page defines once for each colour a line draws one in, placed by its base, where the
  line stops (`course`). A line that holds neither its ends nor its points is refused, and
  left out. The PDF renderer draws a line's course from `course` too, so the two agree.
- **A path**, such as a concept's sign, is a `<path>` of the outline the engine mapped into
  its frame, `d` as the scene holds it, filled by its rule, `fill-rule`, written only where
  it is `evenodd`, since SVG's default is the other. Its stroke lies on its outline, as
  SVG strokes a path. A path that holds no outline is refused, and left out.
- **A picture** is embedded whole, as the picture its image shows in the combination drawn
  (`seam.Shown`), whatever its source: PNG data for a PNG and JPEG data for a JPEG, its bytes
  as they are, so a colour profile it carries stays with it (DEC-025 points 5 and 7). One the
  file shows in several places lies in it once (`held_pictures`, DEC-097 point 5). An
  image handed no picture there is left out, and reported (`unshown`).
- **Every element carries its trace id** (`data-id`), and a group the component that drew
  it (`data-component`) with its library's version (`data-version`), the page's own group
  included, so a reader of the file finds where each element came from.

Lengths are written to 1/100 px and attributes in one order, so the same scene and values
give the same bytes. A change here that could give another output raises the version of each
renderer that draws through the canvas (DEC-005 point 9).
"""

from __future__ import annotations

import base64
import io
import itertools
import logging
import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Any

from fontTools import subset
from fontTools.ttLib import TTFont

from _lib import drawn_titles, glass_losses, gradient_laying, shadow_laying
from _lib.env import UnreadableFont
from _lib.gradient_laying import Laid
from _lib.held_pictures import Pictures
from _lib.plugins import seam
from _lib.scene_walk import route
from _lib.shadow_laying import Cut
from _lib.shadows import Layers
from _lib.svg_shadows import HIDDEN, Shade, Shadows
from _lib.svg_text import attribute_text, number

#: A line's two ends, each of which may carry an arrowhead.
ENDS = ("start", "end")

#: Where a line's two ends lie, as a scene holds them.
ENDS_OF_LINE = ("x1", "y1", "x2", "y2")

#: The weight a text without one is drawn in.
NORMAL = 400

#: How much of a width lies before the place an anchor holds it at.
ANCHORED = {"middle": 0.5, "end": 1.0}

#: Where the control points of a quarter circle lie, drawn as one cubic Bézier curve, as a
#: share of its radius.
KAPPA = 0.5522847498307936

#: How long an arrowhead is, from its base to its tip, in widths of its line's stroke, and
#: how wide its base is.
HEAD = 5.0

#: The start of the id of a clip at the page's edge, which its number ends: a page defines one
#: where a picture runs past it.
PAGE_CLIP = "pkit-page-"

#: The scene's own resolution, 1/100 px: the least length a line keeps of a leg its
#: arrowhead is longer than, so the head still points along the leg, and the least radius
#: a turn is drawn round at.
LEAST = 0.01

#: A turn whose direction changes by less than this, in radians, or by more than half a
#: turn less this, is drawn as no arc: it goes straight on, or back on itself.
STRAIGHT = 1e-9

#: A point of a line, across and down.
Point = tuple[float, float]

#: What lays the gradient of an element's paint on it, from the colours of one combination
#: (`gradient_laying`).
Lay = Callable[[Mapping[str, Any], Mapping[str, Any]], Laid | None]

#: The start of the id of each gradient a page defines, which its number ends.
GRADIENT_ID = "pkit-gradient-"

#: The spans of a line, each with the run it is part of.
Spans = list[tuple[Mapping[str, Any], Mapping[str, Any]]]

logging.getLogger("fontTools.subset").setLevel(logging.ERROR)


def colour_text(value: Mapping[str, Any]) -> tuple[str, float]:
    """A colour in canonical form as `#rrggbb`, each component rounded to 8 bits half up,
    and its alpha."""
    channels = "".join(f"{int(float(c) * 255 + 0.5):02x}" for c in value["components"])
    return f"#{channels}", float(value.get("alpha", 1))


def gradient_text(name: str, laid: Laid) -> str:
    """A gradient laid on a part, as the page defines it under the id `name`: its place in the
    part's own coordinates, and each of its stops, a plain sRGB colour at its position."""
    (x1, y1), (x2, y2) = laid.start, laid.end
    if laid.radius is None:
        kind, place = "linearGradient", zip(ENDS_OF_LINE, (x1, y1, x2, y2), strict=True)
    else:
        kind, place = "radialGradient", zip(("cx", "cy", "r"), (x1, y1, laid.radius), strict=True)
    stops = []
    for stop in laid.gradient["stops"]:
        text, alpha = colour_text(stop)
        written = attribute_text(
            [
                ("offset", number(stop["position"], 5)),
                ("stop-color", text),
                ("stop-opacity", number(alpha, 4) if alpha < 1 else None),
            ]
        )
        stops.append(f"<stop {written}/>")
    held = [(at, number(length)) for at, length in place]
    head = attribute_text([("id", name), ("gradientUnits", "userSpaceOnUse"), *held])
    return f"<{kind} {head}>{''.join(stops)}</{kind}>"


def css_string(name: str) -> str:
    """A name as a CSS string between double quotes: `"` and `\\` escaped, and as the
    escape of its code point each character that could end the style element or start
    another (`<`, `>`, `&`), each control character, and each character XML 1.0 does not
    allow. So any name reaches the file as one name, and the file stays well-formed XML."""
    # The CSS code writer's `_quoted` (`plugins/css.py`) writes a family name the same way,
    # escaping less. It is kept apart so that the CSS writer's output and version do not
    # move: a change to how either writes a CSS string is weighed for the other too.
    out = []
    for char in name:
        if char in ('"', "\\"):
            out.append("\\" + char)
        elif char in "<>&" or not _plain(char):
            out.append(f"\\{ord(char):x} ")
        else:
            out.append(char)
    return '"' + "".join(out) + '"'


def _plain(char: str) -> bool:
    """Whether a character is neither a control character (U+0000 to U+001F, U+007F to
    U+009F) nor one XML 1.0 does not allow (a surrogate, U+FFFE, U+FFFF)."""
    code = ord(char)
    return not (
        code < 0x20 or 0x7F <= code <= 0x9F or 0xD800 <= code <= 0xDFFF or code in (0xFFFE, 0xFFFF)
    )


def font_families(run: Mapping[str, Any]) -> str:
    """A run's font families, as the value of `font-family`."""
    return ", ".join(css_string(family) for family in run.get("font-family", []))


def shows(element: Mapping[str, Any]) -> str:
    """What an image shows, in words, by its source: a produced output, a picture file and
    where it lies, or a picture role."""
    if "output" in element:
        return f"the produced output `{element['output']}`"
    if "file" in element:
        return f"the picture file `{element['file']}` of `{element.get('library')}`"
    return f"the picture role `{element.get('role')}`"


def unshown(element: Mapping[str, Any], key: str, piece: Any) -> str:
    """Why an image is handed no picture to draw in the combination `key`, by its source,
    with what mends it: a produced output with no variant for it, a picture file not found, a
    picture role the brand gives no file there."""
    if "output" in element:
        output = element["output"]
        return (
            f"the produced output `{output}` has no variant for `{key}`: run "
            f"`pkit visual produce {piece} {output}`"
        )
    if "file" in element:
        return (
            f"{shows(element)} is not found to draw in `{key}`: `pkit visual check {piece}` "
            f"names why"
        )
    return f"the brand gives {shows(element)} no file in `{key}`"


@dataclass(frozen=True)
class GroundPiece:
    """A piece of a run's ground on one line (DEC-036 point 3): its left and its right, its
    top below the line's top and its height, the radius of its corners, the role it paints,
    and whether the ground starts and ends in it, where its corners are rounded."""

    left: float
    right: float
    top: float
    height: float
    rx: float
    role: str | None
    starts: bool
    ends: bool


@dataclass(frozen=True)
class Placed:
    """A line's spans placed as the engine measured them, from where the line starts
    (DEC-036 point 3): where each span's text starts; each sign the line draws, with the
    left of its square, its span and its run; and each piece of a ground."""

    starts: tuple[float, ...]
    signs: tuple[tuple[float, Mapping[str, Any], Mapping[str, Any]], ...]
    grounds: tuple[GroundPiece, ...]


def marked(line: Mapping[str, Any]) -> bool:
    """Whether a line's spans hold a sign or a ground (DEC-036 point 3)."""
    return any("sign" in span or "ground" in span for span in line.get("spans", []))


def room(span: Mapping[str, Any]) -> float:
    """How far a span's sign and ground move the pen beside its text: its ground's room
    before it and after it, and its sign and the sign's gap (DEC-036 point 3)."""
    ground, sign = span.get("ground") or {}, span.get("sign")
    extra = float(ground.get("start", 0)) + float(ground.get("end", 0))
    return extra + (float(sign["size"]) + float(sign["gap"]) if sign is not None else 0.0)


def placed(spans: Spans, pen: float, widths: Sequence[float] | None = None) -> Placed:
    """The spans of a line placed from `pen`: each span's ground's room before it, its sign
    and the sign's gap, its text, as wide as `widths` gives, else as the span's own width,
    and its ground's room after it (DEC-036 point 3). A ground's piece runs from the room
    before its first span to the room after its last, and a new piece starts where the
    ground starts again, or where the next span takes another or none."""
    starts: list[float] = []
    signs: list[tuple[float, Mapping[str, Any], Mapping[str, Any]]] = []
    grounds: list[GroundPiece] = []
    piece: tuple[float, Mapping[str, Any], str | None, bool] | None = None
    for place, (span, run) in enumerate(spans):
        ground = span.get("ground")
        role = run.get("ground")
        if piece is not None and (ground is None or "start" in ground or role != piece[2]):
            grounds.append(_piece(piece, pen, ends=False))
            piece = None
        if ground is not None and piece is None:
            piece = (pen, ground, role, "start" in ground)
        if ground is not None:
            pen += float(ground.get("start", 0))
        sign = span.get("sign")
        if sign is not None:
            signs.append((pen, span, run))
            pen += float(sign["size"]) + float(sign["gap"])
        starts.append(pen)
        pen += float(widths[place] if widths is not None else span["width"])
        if ground is not None:
            pen += float(ground.get("end", 0))
        if piece is not None and ground is not None and "end" in ground:
            grounds.append(_piece(piece, pen, ends=True))
            piece = None
    if piece is not None:
        grounds.append(_piece(piece, pen, ends=False))
    return Placed(tuple(starts), tuple(signs), tuple(grounds))


def _piece(
    piece: tuple[float, Mapping[str, Any], str | None, bool], right: float, *, ends: bool
) -> GroundPiece:
    left, ground, role, starts = piece
    return GroundPiece(
        left,
        right,
        float(ground["top"]),
        float(ground["height"]),
        float(ground.get("rx", 0)),
        role,
        starts,
        ends,
    )


def ground_path(piece: GroundPiece, top: float) -> str:
    """A ground's piece as SVG path data, on a line whose top lies at `top`: a rectangle
    whose corners are rounded by its radius, at most half its height or its width, where
    the ground starts and where it ends, and square where a line breaks it. Its moves,
    lines, cubic curves and closes are absolute, as an outline the engine maps is."""
    left, right = piece.left, piece.right
    upper, lower = top + piece.top, top + piece.top + piece.height
    radius = max(min(piece.rx, piece.height / 2, (right - left) / 2), 0.0)
    before = radius if piece.starts else 0.0
    after = radius if piece.ends else 0.0
    words = ["M", number(left + before), number(upper), "L", number(right - after), number(upper)]
    if after:
        k = after * KAPPA
        words += ["C", number(right - after + k), number(upper), number(right)]
        words += [number(upper + after - k), number(right), number(upper + after)]
    words += ["L", number(right), number(lower - after)]
    if after:
        k = after * KAPPA
        words += ["C", number(right), number(lower - after + k), number(right - after + k)]
        words += [number(lower), number(right - after), number(lower)]
    words += ["L", number(left + before), number(lower)]
    if before:
        k = before * KAPPA
        words += ["C", number(left + before - k), number(lower), number(left)]
        words += [number(lower - before + k), number(left), number(lower - before)]
    words += ["L", number(left), number(upper + before)]
    if before:
        k = before * KAPPA
        words += ["C", number(left), number(upper + before - k), number(left + before - k)]
        words += [number(upper), number(left + before), number(upper)]
    return " ".join([*words, "Z"])


@dataclass(frozen=True)
class Arc:
    """A turn of a line drawn round: an arc of `radius` from where it leaves the leg before
    the turn, `start`, to where it meets the leg after it, `end`, `clockwise` on the page or
    not, and the two control points of the cubic Bézier curve that draws it."""

    start: Point
    end: Point
    radius: float
    clockwise: bool
    controls: tuple[Point, Point]


@dataclass(frozen=True)
class Head:
    """An arrowhead as a line's course places it: its base, where the line stops, and the
    way its tip lies from there, a unit vector away from the line."""

    base: Point
    towards: Point


@dataclass(frozen=True)
class Course:
    """A line as it is drawn: its points, each end that carries an arrowhead moved back to
    the head's base; the arc of each turn drawn round, by the place of its point; and the
    arrowhead at each end that carries one."""

    points: tuple[Point, ...]
    arcs: Mapping[int, Arc]
    heads: Mapping[str, Head]


def heads(element: Mapping[str, Any]) -> dict[str, float]:
    """How long the arrowhead at each end of a line that carries one is: `HEAD` widths of
    its stroke, which is 1 px wide where the line gives none, as SVG strokes it."""
    width = float(element.get("stroke-width", 1))
    return {which: HEAD * width for which in ENDS if element.get(f"marker-{which}") == "arrow"}


def course(through: Sequence[Point], radius: float, heads: Mapping[str, float]) -> Course:
    """How a line through the points `through` is drawn, its turns round at `radius` and an
    arrowhead `heads` gives the length of at each end that carries one.

    - **An end that carries an arrowhead** stops at the head's base, as far back along its
      leg as the head is long, so the head's tip lies at the end. A leg the head is longer
      than keeps `LEAST` of its length, so the head still points along it, and its tip
      lies past the end. Two heads on a line of one leg share it.
    - **A turn** is an arc of `radius` that leaves its two legs where they meet it. Its arc
      takes at most half of the shorter of the two, so two turns on one leg never meet. A
      leg that ends in an arrowhead counts to the head's base. A radius of 0 or less draws
      every turn sharp, and so does a turn that goes straight on or back on itself.

    A point that repeats the one before it is no turn. A line of no length draws as it
    stands, and its heads point across, to the right at its end and to the left at its
    start."""
    points = [through[0]]
    for point in through[1:]:
        if point != points[-1]:
            points.append(point)
    if len(points) == 1:
        across = {"start": (-1.0, 0.0), "end": (1.0, 0.0)}
        placed = {which: Head(points[0], across[which]) for which in heads}
        return Course((points[0], points[0]), {}, placed)
    units, lengths = _legs(points)
    shared = len(lengths) == 1 and len(heads) == 2
    # Each end that carries a head, by the place of its point and the way the head points.
    ends = {"start": (0, (-units[0][0], -units[0][1])), "end": (-1, units[-1])}
    placed = {}
    for which, length in heads.items():
        at, away = ends[which]
        room = lengths[at] / 2 if shared else lengths[at]
        points[at] = _along(points[at], away, -min(length, max(room - LEAST, 0.0)))
        placed[which] = Head(points[at], away)
    _, drawn = _legs(points)
    arcs = {}
    for place in range(1, len(lengths)):
        legs = drawn[place - 1 : place + 1]
        arc = _arc(points[place], units[place - 1], units[place], radius, legs)
        if arc is not None:
            arcs[place] = arc
    return Course(tuple(points), arcs, placed)


def _along(point: Point, way: Point, by: float) -> Point:
    """The point `by` along `way`, a unit vector, from `point`; back where `by` is below 0."""
    return point[0] + by * way[0], point[1] + by * way[1]


def _legs(points: Sequence[Point]) -> tuple[list[Point], list[float]]:
    """The way each leg between `points` runs, a unit vector, and its length."""
    units, lengths = [], []
    for (x0, y0), (x1, y1) in itertools.pairwise(points):
        length = math.hypot(x1 - x0, y1 - y0)
        units.append(((x1 - x0) / length, (y1 - y0) / length) if length else (0.0, 0.0))
        lengths.append(length)
    return units, lengths


def _arc(
    corner: Point, before: Point, after: Point, radius: float, legs: Sequence[float]
) -> Arc | None:
    """The arc of the turn at `corner`, from the leg that runs `before` to the one that runs
    `after`, each as long as `legs` gives: of `radius`, or less where that would take more
    than half the shorter leg. None where it is drawn sharp, and where it would be less
    than `LEAST`."""
    cross = before[0] * after[1] - before[1] * after[0]
    turned = math.atan2(abs(cross), before[0] * after[0] + before[1] * after[1])
    if radius <= 0 or turned < STRAIGHT or turned > math.pi - STRAIGHT:
        return None
    # How far from the corner an arc leaves each leg, for each px of its radius: 1 at a
    # right angle.
    reach = math.tan(turned / 2)
    leaves = min(radius * reach, min(legs) / 2)
    fitted = leaves / reach
    if fitted < LEAST:
        return None
    start, end = _along(corner, before, -leaves), _along(corner, after, leaves)
    # A cubic Bézier curve's control points for an arc of this turn, as `KAPPA` is for a
    # quarter of a circle.
    pull = 4 / 3 * math.tan(turned / 4) * fitted
    controls = (_along(start, before, pull), _along(end, after, -pull))
    return Arc(start, end, fitted, cross > 0, controls)


def course_path(drawn: Course) -> str:
    """A course that turns round as SVG path data: absolute moves, lines and arcs, each turn
    drawn round an arc of its radius (`A`), and each other turn a corner."""
    at = [number(drawn.points[0][0]), number(drawn.points[0][1])]
    words = ["M", *at]
    for place, point in enumerate(drawn.points[1:], start=1):
        arc = drawn.arcs.get(place)
        towards = [number(each) for each in (arc.start if arc is not None else point)]
        if towards != at:  # no line to where the path already stands
            words += ["L", *towards]
        if arc is not None:
            radius, sweep = number(arc.radius), "1" if arc.clockwise else "0"
            towards = [number(each) for each in arc.end]
            words += ["A", radius, radius, "0", "0", sweep, *towards]
        at = towards
    return " ".join(words)


def box_frame(element: Mapping[str, Any]) -> tuple[float, float, float, float]:
    """Where a box is drawn: its left, top, width and height. The stroke is drawn inside the
    frame, so the box is inset by half its width."""
    inset = float(element.get("stroke-width", 1)) / 2 if element.get("stroke") else 0.0
    x, y = float(element["x"]) + inset, float(element["y"]) + inset
    width = max(float(element["width"]) - 2 * inset, 0.0)
    height = max(float(element["height"]) - 2 * inset, 0.0)
    return x, y, width, height


def find(elements: list[Mapping[str, Any]], trace: str) -> Mapping[str, Any] | None:
    """The element of the trace id `trace`, in the tree under `elements`."""
    stack = list(reversed(elements))
    while stack:
        element = stack.pop()
        if element.get("id") == trace:
            return element
        stack.extend(reversed(element.get("children", [])))
    return None


def shadow_cut(cut: Cut) -> str:
    """What a box's shadow is cut to as SVG path data, by the even-odd rule: all of its reach but
    the box's own outline."""
    pieces = ((cut.around, 0.0), (cut.hole, cut.radius))
    return " ".join(
        ground_path(GroundPiece(x, x + width, 0.0, height, radius, None, True, True), y)
        for (x, y, width, height), radius in pieces
    )


class Canvas:
    """Draws the pages of one scene in one combination for the renderer `declaration`
    declares, collecting the losses."""

    def __init__(
        self,
        declaration: Mapping[str, Any],
        scene: Mapping[str, Any],
        key: str,
        colours: Mapping[str, Mapping[str, Any]],
        font_file: Callable[[str], Path],
        pictures: Mapping[str, seam.Shown],
        shadows: Mapping[str, Layers] | None = None,
    ) -> None:
        self.declaration = declaration
        self.scene = scene
        self.key = key
        self.colours = colours
        # The colours of each combination the file holds: one here, and each of a subclass's.
        self.every_colours: Sequence[Mapping[str, Any]] = [colours]
        self.font_file = font_file
        self.pictures = pictures
        # The layers of each shadow role the brand gives in the combination drawn.
        self.shadows = shadows or {}
        self.losses: list[seam.Loss] = []
        self._faces: dict[tuple[str, int], set[str]] = {}
        # Each arrowhead marker the page draws, by its id: which end, its colour, opacity.
        self._arrows: dict[str, tuple[str, str, str | None]] = {}
        # Each gradient the page draws, as it is defined under no name: its id.
        self._gradients: dict[str, tuple[str, Laid]] = {}
        # Each picture the file shows, held once.
        self._shown = Pictures()
        # What the shadows the page draws point at.
        self._cast = Shadows()
        # Where the group drawn now stands on its page; and the clip at the page's edge a picture
        # that runs past its frame takes, by where its group stands (DEC-099 point 4).
        self._origin = (0.0, 0.0)
        self._clips_at: dict[tuple[float, float], str] = {}

    def _shown_in_each(self) -> Sequence[Mapping[str, seam.Shown]]:
        """The picture each image shows in each combination the file holds: one here, and each of
        a subclass's."""
        return [self.pictures]

    def _lose(self, what: str, did: str, why: str) -> None:
        loss = seam.Loss(self.declaration["name"], what, did, why)
        if loss not in self.losses:
            self.losses.append(loss)

    # -- a page

    def page(self, element: Mapping[str, Any]) -> str:
        self._clips_at = {}
        self._origin = (0.0, 0.0)
        self._faces = {}
        self._arrows = {}
        self._gradients = {}
        self._shown = Pictures()
        self._cast = Shadows()
        body = "".join(self._element(child) for child in element.get("children", []))
        width, height = number(element["width"]), number(element["height"])
        renderer = f"{self.declaration['name']} {self.declaration['version']}"
        head = attribute_text(
            [
                ("xmlns", "http://www.w3.org/2000/svg"),
                ("width", width),
                ("height", height),
                ("viewBox", f"0 0 {width} {height}"),
                ("data-piece", self.scene.get("piece")),
                ("data-page", element["id"]),
                ("data-language", self.scene.get("language")),
                ("data-key", self.key),
                ("data-renderer", renderer),
            ]
        )
        group = attribute_text(
            [
                ("data-id", element["id"]),
                ("data-component", element.get("component")),
                ("data-version", element.get("version")),
            ]
        )
        hidden = f"@media (forced-colors:active){{{HIDDEN}}}" if self._cast.drawn else ""
        style = f"<style>{self._font_faces()}text{{white-space:pre}}{hidden}</style>"
        defs = f"{style}{self._rules()}{self._arrow_markers()}{self._gradient_definitions()}"
        defs += self._cast.definitions()
        defs += self._page_clips(width, height)
        often, body = self._shown.written(body)
        defs += often
        return f"<svg {head}><defs>{defs}</defs><g {group}>{body}</g></svg>\n"

    def _clip_at_page(self) -> str | None:
        """The clip at the page's edge, for a picture of the group drawn now."""
        held = self._clips_at.setdefault(self._origin, f"{PAGE_CLIP}{len(self._clips_at) + 1}")
        return f"url(#{held})"

    def _page_clips(self, width: str, height: str) -> str:
        """Each clip at the edge of a page of `width` and `height` its pictures take, a rectangle
        in their own group's coordinates."""
        return "".join(
            f'<clipPath id="{held}"><rect '
            + attribute_text(
                [("x", number(-x)), ("y", number(-y)), ("width", width), ("height", height)]
            )
            + "/></clipPath>"
            for (x, y), held in self._clips_at.items()
        )

    def _rules(self) -> str:
        """What the page's `<defs>` holds after its style, before its arrowheads: nothing here.
        A subclass that repaints the page by a rule of its own writes that rule here, once the
        page's elements are drawn."""
        return ""

    def _element(self, element: Mapping[str, Any]) -> str:
        kind = element.get("type")
        if kind not in self.declaration["draws"]:
            name = self.declaration["name"]
            self._lose(element["id"], seam.REFUSED, f"the {name} renderer draws no `{kind}`")
            return ""
        return getattr(self, f"_{kind}")(element)

    # -- the primitives

    def _group(self, element: Mapping[str, Any]) -> str:
        x, y = float(element.get("x", 0)), float(element.get("y", 0))
        around = self._origin
        self._origin = (around[0] + x, around[1] + y)
        inner = "".join(self._element(child) for child in element.get("children", []))
        self._origin = around
        moved = f"translate({number(x)},{number(y)})" if x or y else None
        attributes = attribute_text(
            [
                ("data-id", element["id"]),
                ("data-component", element.get("component")),
                ("data-version", element.get("version")),
                ("transform", moved),
            ]
        )
        return f"<g {attributes}>{inner}</g>"

    def _paint(self, element: Mapping[str, Any], prop: str) -> list[tuple[str, Any]]:
        """The paint `prop` of `element`, as `_paint_attributes` writes it. A role with no
        colour in this combination is a loss, and draws as no role does."""
        role = element.get(prop)
        if role is not None and self.colours.get(role) is None:
            self._lose(
                element["id"],
                seam.LEFT_OUT,
                f"the brand gives the role `{role}` of its {prop} no colour in `{self.key}`",
            )
            role = None
        return self._paint_attributes(prop, role)

    def _paint_attributes(self, prop: str, role: str | None) -> list[tuple[str, Any]]:
        """How a paint is written: the attributes of `role`'s colour in this combination.
        With no `role`, a fill of none, and nothing for a stroke."""
        if role is None:
            return [(prop, "none")] if prop == "fill" else []
        text, alpha = colour_text(self.colours[role])
        return [(prop, text), (f"{prop}-opacity", number(alpha) if alpha < 1 else None)]

    def _lit(
        self, element: Mapping[str, Any], prop: str, laid_of: Lay
    ) -> list[tuple[str, Any]] | None:
        """The paint `prop` of `element` where its colour gives it a gradient, laid by
        `laid_of`; None where it takes its plain colour."""
        laid = laid_of(element, self.colours)
        return None if laid is None else [(prop, f"url(#{self._defined(laid)})")]

    def _defined(self, laid: Laid) -> str:
        """The id of a gradient laid on a part, which the page defines once however many parts
        of one place draw it, numbered in the order the page first draws one."""
        text = gradient_text("", laid)
        if text not in self._gradients:
            self._gradients[text] = (f"{GRADIENT_ID}{len(self._gradients) + 1}", laid)
        return self._gradients[text][0]

    def _gradient_definitions(self) -> str:
        """The gradients the page draws, in the order it first draws each."""
        return "".join(gradient_text(name, laid) for name, laid in self._gradients.values())

    def _fill(self, element: Mapping[str, Any]) -> list[tuple[str, Any]]:
        """The fill of a box or an ellipse: its colour's gradient, or its plain colour."""
        lit = self._lit(element, "fill", gradient_laying.fill_of)
        return self._paint(element, "fill") if lit is None else lit

    def _stroke(
        self, element: Mapping[str, Any], laid_of: Lay | None = None
    ) -> list[tuple[str, Any]]:
        """The stroke of `element`, with its width: the gradient `laid_of` lays on it, where it
        is given and lays one, else its plain colour."""
        lit = None if laid_of is None else self._lit(element, "stroke", laid_of)
        stroke = self._paint(element, "stroke") if lit is None else lit
        if stroke and "stroke-width" in element:
            stroke.append(("stroke-width", number(element["stroke-width"])))
        return stroke

    def _shadow(self, element: Mapping[str, Any]) -> str:
        """The shadow a box casts; nothing where it names none, or the brand gives it none."""
        role = element.get("shadow")
        layers = self.shadows.get(role) if role is not None else None
        if not layers:
            return ""
        return self._cast.before(
            element, layers, shadow_cut, lambda place, shade: self._shaded(role, place, shade)
        )

    def _shaded(self, role: str, place: int, shade: Shade) -> list[tuple[str, Any]]:
        """The paint of a piece of the layer at `place` of the shadow `role`, as `shade` writes it
        in a colour."""
        fill, opacity = shade(*colour_text(self.shadows[role][place]["color"]))
        return [("fill", fill), ("fill-opacity", opacity if opacity != "1" else None)]

    def _box(self, element: Mapping[str, Any]) -> str:
        shadow = self._shadow(element)
        return shadow if shadow_laying.alone(element) else f"{shadow}{self._rect(element)}"

    def _rect(self, element: Mapping[str, Any], *marks: tuple[str, Any]) -> str:
        """A box without its shadow, its element carrying `marks` beside its own attributes."""
        said = glass_losses.why(element, self.every_colours, self.declaration)
        if said is not None:
            self._lose(element["id"], seam.APPROXIMATED, said)
        x, y, width, height = box_frame(element)
        rx = element.get("rx")
        attributes = attribute_text(
            [
                ("data-id", element["id"]),
                ("x", number(x)),
                ("y", number(y)),
                ("width", number(width)),
                ("height", number(height)),
                ("rx", number(rx) if rx else None),
                *self._fill(element),
                *self._stroke(element, gradient_laying.edge_of),
                *marks,
            ]
        )
        return f"<rect {attributes}/>"

    def _ellipse(self, element: Mapping[str, Any]) -> str:
        width, height = float(element["width"]), float(element["height"])
        attributes = attribute_text(
            [
                ("data-id", element["id"]),
                ("cx", number(float(element["x"]) + width / 2)),
                ("cy", number(float(element["y"]) + height / 2)),
                ("rx", number(width / 2)),
                ("ry", number(height / 2)),
                *self._fill(element),
                *self._stroke(element, gradient_laying.edge_of),
            ]
        )
        return f"<ellipse {attributes}/>"

    def _path(self, element: Mapping[str, Any]) -> str:
        """A path, such as a concept's sign (DEC-036 point 1): the outline the engine mapped
        into its frame, filled by its rule. A path that holds no outline is refused, as an
        element the renderer does not draw is."""
        outline = element.get("d")
        if not isinstance(outline, str) or not outline:
            self._lose(element["id"], seam.REFUSED, "the path holds no outline, `d`")
            return ""
        rule = element.get("fill-rule")
        attributes = attribute_text(
            [
                ("data-id", element["id"]),
                ("d", outline),
                ("fill-rule", rule if rule == "evenodd" else None),
                *self._paint(element, "fill"),
                *self._stroke(element),
            ]
        )
        return f"<path {attributes}/>"

    def _line(self, element: Mapping[str, Any]) -> str:
        """A line, or a tie's connector: a `<polyline>` through its points where its route
        turns, or a `<path>` where it turns round, which names the elements its ends meet
        (`data-start`, `data-end`). An arrowhead is a marker in the line's stroke colour,
        and the line stops at its base (`course`). A line that holds neither its ends nor
        its points is refused, as an element the renderer does not draw is."""
        points = element.get("points")
        if not points and any(end not in element for end in ENDS_OF_LINE):
            self._lose(
                element["id"],
                seam.REFUSED,
                f"the line holds neither its ends, `{' '.join(ENDS_OF_LINE)}`, nor its points",
            )
            return ""
        attached = element.get("attached") or {}
        self._lose_gradient(element)
        stroke = self._stroke(element, gradient_laying.stroke_of)
        drawn = course(route(element), float(element.get("rx", 0)), heads(element))
        if drawn.arcs:
            kind, shape = "path", [("d", course_path(drawn))]
        elif points:
            kind = "polyline"
            shape = [("points", " ".join(f"{number(x)},{number(y)}" for x, y in drawn.points))]
        else:
            (x1, y1), (x2, y2) = drawn.points
            kind, shape = (
                "line",
                list(zip(ENDS_OF_LINE, map(number, (x1, y1, x2, y2)), strict=True)),
            )
        attributes = attribute_text(
            [
                ("data-id", element["id"]),
                *((f"data-{which}", attached[which]["id"]) for which in ENDS if which in attached),
                *shape,
                *(self._paint_attributes("fill", None) if points else []),
                *stroke,
                *self._markers(element, stroke),
            ]
        )
        return f"<{kind} {attributes}/>"

    def _lose_gradient(self, line: Mapping[str, Any]) -> None:
        """Reports a line that can carry no gradient, by the engine's mark, and whose colour
        gives it one in some combination the file holds, once: the mark holds in each."""
        said = (gradient_laying.loss_of(line, colours) for colours in self.every_colours)
        why = next((each for each in said if each is not None), None)
        if why is not None:
            self._lose(line["id"], seam.APPROXIMATED, why)

    def _markers(
        self, element: Mapping[str, Any], stroke: list[tuple[str, Any]]
    ) -> list[tuple[str, Any]]:
        """The arrowheads a line draws, each a marker the page defines once for its colour: the
        stroke's, or, on a gradient, the gradient's at the head's end. A line with no stroke
        draws none."""
        paint = dict(stroke)
        if "stroke" not in paint:
            return []
        found = []
        for which in ENDS:
            if element.get(f"marker-{which}") == "arrow":
                colour, alpha = paint["stroke"], paint.get("stroke-opacity")
                head = gradient_laying.head_colour(element, self.colours, which)
                if head is not None:
                    colour, share = colour_text(head)
                    alpha = number(share) if share < 1 else None
                key = f"{which}-{colour.lstrip('#')}" + (f"-{alpha}" if alpha else "")
                marker = f"pkit-arrow-{key.replace('.', '')}"
                self._arrows[marker] = (which, colour, alpha)
                found.append((f"marker-{which}", f"url(#{marker})"))
        return found

    def _text(self, element: Mapping[str, Any]) -> str:
        """A text, its letters painted unless a picture the page shows draws them (DEC-099 point
        3)."""
        picture = drawn_titles.picture_of(element, self._shown_in_each())
        if picture is not None:
            element = drawn_titles.unpainted(element)
        x, width = float(element["x"]), float(element["width"])
        anchor = element.get("text-anchor", "start")
        before = ANCHORED.get(anchor, 0.0)
        at = x + before * width
        paragraphs = element.get("paragraphs") or [[{}]]
        first = paragraphs[0][0] if paragraphs[0] else {}
        lines, marks = [], []
        for baseline, line, spans in self._text_lines(element, float(element["y"])):
            where = placed(spans, at - before * float(line["width"]))
            if marked(line):
                marks.append(self._marks(element, baseline - float(line["baseline"]), where))
            drawn = []
            for (span, run), pen in zip(spans, where.starts, strict=True):
                shown = escape(span["text"], quote=False)
                look = [*self._span_place(line, pen), *self._look(element, run, first)]
                drawn.append(f"<tspan {attribute_text(look)}>{shown}</tspan>" if look else shown)
            # On a line that holds a sign or a ground each span is placed at its own start,
            # anchored there.
            restart = marked(line) and anchor != "start"
            place = [
                ("x", number(at)),
                ("y", number(baseline)),
                ("text-anchor", "start" if restart else None),
            ]
            lines.append(f"<tspan {attribute_text(place)}>{''.join(drawn)}</tspan>")
        weight = first.get("font-weight")
        attributes = attribute_text(
            [
                ("data-id", element["id"]),
                (drawn_titles.MARK, picture),
                ("xml:space", "preserve"),
                ("font-family", font_families(first)),
                ("font-size", number(first.get("font-size", 0))),
                ("font-weight", weight if weight not in (None, NORMAL) else None),
                ("text-anchor", anchor if anchor != "start" else None),
                *self._paint({"id": element["id"], "fill": first.get("fill")}, "fill"),
            ]
        )
        return f"{''.join(marks)}<text {attributes}>{''.join(lines)}</text>"

    def _marks(self, element: Mapping[str, Any], top: float, where: Placed) -> str:
        """The grounds and the signs of a line whose top lies at `top`, drawn before its
        text, so behind it (DEC-036 point 3). A ground's piece is a path in its role; a sign
        is its outline, moved to its square's place and filled by its rule in its run's
        paint. Each names its text's trace id, as `data-ground` and `data-sign`."""
        drawn = []
        for piece in where.grounds:
            if piece.role is None:
                continue
            attributes = attribute_text(
                [
                    ("data-ground", element["id"]),
                    ("d", ground_path(piece, top)),
                    *self._paint({"id": element["id"], "fill": piece.role}, "fill"),
                ]
            )
            drawn.append(f"<path {attributes}/>")
        for left, span, run in where.signs:
            sign = span["sign"]
            moved = f"translate({number(left)},{number(top + float(sign['top']))})"
            rule = sign.get("fill-rule")
            attributes = attribute_text(
                [
                    ("data-sign", element["id"]),
                    ("d", sign["d"]),
                    ("transform", moved),
                    ("fill-rule", rule if rule == "evenodd" else None),
                    *self._paint({"id": element["id"], "fill": run.get("fill")}, "fill"),
                ]
            )
            drawn.append(f"<path {attributes}/>")
        return "".join(drawn)

    def _text_lines(
        self, element: Mapping[str, Any], top: float
    ) -> list[tuple[float, Mapping[str, Any], Spans]]:
        """Each line of a text whose top lies at `top`: its baseline, the line, and each of
        its spans with its run. Records what each span draws under the faces of its run."""
        step = float(element["line-height"])
        paragraphs = element.get("paragraphs") or [[{}]]
        for runs in paragraphs:
            for run in runs:
                for face in run.get("fonts", []):
                    self._faces.setdefault(self._face(face, run), set())
        lines = []
        for index, line in enumerate(element.get("lines", [])):
            runs = paragraphs[line.get("paragraph", 0)]
            spans = [(span, runs[span["run"]]) for span in line.get("spans", [])]
            for span, run in spans:
                for face in run.get("fonts", []):
                    self._faces[self._face(face, run)].update(span["text"])
            lines.append((top + float(line["baseline"]) + index * step, line, spans))
        return lines

    def _span_place(self, line: Mapping[str, Any], pen: float) -> list[tuple[str, Any]]:
        """The attributes that place a span of `line`, which the engine's widths start at
        `pen`. On a line that holds a sign or a ground, the span starts there, so the room the
        engine gave them lies before it, and its line anchors it at its start (DEC-036 point
        3). None on any other line: a span follows the one before it."""
        return [("x", number(pen))] if marked(line) else []

    def _face(self, face: Mapping[str, Any], run: Mapping[str, Any]) -> tuple[str, int]:
        """The `@font-face` a run draws a font in: its family, at the run's weight."""
        weight = run.get("font-weight")
        return face["family"], int(weight) if isinstance(weight, (int, float)) else NORMAL

    def _look(
        self, element: Mapping[str, Any], run: Mapping[str, Any], first: Mapping[str, Any]
    ) -> list[tuple[str, Any]]:
        """The font and the paint of a run that looks otherwise than the text's first run,
        each written whole; none where it looks the same."""
        keys = ("font-family", "font-size", "font-weight", "fill")
        if all(run.get(key) == first.get(key) for key in keys):
            return []
        weight = run.get("font-weight")
        paint = [
            # the text's own opacity is not the run's
            ("fill-opacity", "1") if name == "fill-opacity" and value is None else (name, value)
            for name, value in self._paint({"id": element["id"], "fill": run.get("fill")}, "fill")
        ]
        return [
            ("font-family", font_families(run)),
            ("font-size", number(run.get("font-size", 0))),
            ("font-weight", weight if weight is not None else NORMAL),
            *paint,
        ]

    def _image(self, element: Mapping[str, Any]) -> str:
        """An image, its picture embedded whole as the data of its kind. One handed no
        picture in this combination is left out, and reported."""
        shown = self.pictures.get(str(element["id"]))
        if shown is None or not shown.file.is_file():
            why = unshown(element, self.key, self.scene.get("piece"))
            self._lose(element["id"], seam.LEFT_OUT, why)
            return ""
        return self._picture(element, shown)

    def _picture(
        self, element: Mapping[str, Any], shown: seam.Shown, *more: tuple[str, Any]
    ) -> str:
        """An image drawn as the picture `shown`, which the file holds whole, once however many
        places show it (`held_pictures`), with `more` attributes after its trace id. One that runs
        past its frame is drawn as wide as it is, and the page clips it (`drawn_titles`)."""
        clip = self._clip_at_page() if drawn_titles.runs_past(element) else None
        element = drawn_titles.spread(element)
        attributes = [
            ("data-id", element["id"]),
            *more,
            ("x", number(element["x"])),
            ("y", number(element["y"])),
            ("width", number(element["width"])),
            ("height", number(element["height"])),
            ("clip-path", clip),
        ]
        return self._shown.placed(shown, attributes, element.get("preserveAspectRatio"))

    # -- arrowheads

    def _arrow_markers(self) -> str:
        """The arrowhead markers the page draws, in the order of their ids: a triangle as
        long as five strokes are wide (`HEAD`), its base where the line stops, pointing away
        from the line."""
        return "".join(
            self._marker(marker, which, [("fill", colour), ("fill-opacity", alpha)])
            for marker, (which, colour, alpha) in sorted(self._arrows.items())
        )

    def _marker(self, marker: str, which: str, paint: list[tuple[str, Any]]) -> str:
        """The arrowhead marker `marker` at the end `which`, its triangle painted by `paint`.
        It is placed by its base, at the point where the line stops."""
        base, shape = ("0", "M0,0L10,5L0,10z") if which == "end" else ("10", "M10,0L0,5L10,10z")
        attributes = attribute_text(
            [
                ("id", marker),
                ("viewBox", "0 0 10 10"),
                ("refX", base),
                ("refY", "5"),
                ("markerWidth", number(HEAD)),
                ("markerHeight", number(HEAD)),
                ("orient", "auto"),
            ]
        )
        return f"<marker {attributes}><path {attribute_text([('d', shape), *paint])}/></marker>"

    # -- fonts

    def _font_faces(self) -> str:
        """The `@font-face` rules of the faces `self._faces` holds, each subset to the
        characters drawn in it."""
        faces = []
        for family, weight in sorted(self._faces):
            characters = "".join(sorted(self._faces[(family, weight)]))
            data, form, mime = _subset(self.font_file(family), characters)
            faces.append(
                f"@font-face{{font-family:{css_string(family)};font-weight:{weight};"
                f"src:url(data:{mime};base64,{data}) format('{form}');}}"
            )
        return "".join(faces)


_SUBSETS: dict[tuple[str, str], tuple[str, str, str]] = {}


def _subset(path: Path, characters: str) -> tuple[str, str, str]:
    """A font file subset to `characters`, base64, with its format and media type. Raises
    `UnreadableFont` where it cannot be read as a font, which measuring, reading only some of
    its tables, may not have found."""
    mark = (str(path), characters)
    if mark not in _SUBSETS:
        out = io.BytesIO()
        try:
            font = TTFont(str(path), recalcTimestamp=False)
            options = subset.Options()
            options.layout_features = ["*"]
            options.name_IDs = ["*"]
            options.notdef_outline = True
            subsetter = subset.Subsetter(options)
            subsetter.populate(text=characters + " ")
            subsetter.subset(font)
            font.save(out)
            font.close()
        except Exception as exc:  # the font library has no one error for a file it cannot read
            raise UnreadableFont(path, exc) from exc
        form, mime = (
            ("opentype", "font/otf") if font.sfntVersion == "OTTO" else ("truetype", "font/ttf")
        )
        _SUBSETS[mark] = (base64.b64encode(out.getvalue()).decode("ascii"), form, mime)
    return _SUBSETS[mark]
