"""What lies under a mark, a text's letters or a sign, for the check of contrast as drawn
(visual-communication DEC-004 point 8, DEC-095 point 6): the fills drawn before it, and the
colour they show at a point.

- **A fill** (`Fill`) is a box, an ellipse or a path with a fill, the ground of a run, or a
  picture, where it stands on the page. A box and an ellipse take their colour's gradient, and
  every other its plain colour (DEC-095 point 3).
- **The fills that meet a mark** (`meeting`) are gathered once, from the last drawn down to
  the first that covers the mark and is opaque in every combination, since nothing below it
  shows.
- **The points** (`points_on`) are placed once, along the mark's outlines: no further apart
  than half its size, with one wherever a gradient's stop falls between two, and one inside
  each fill that meets the outlines.
- **The colours** (`shown`) are worked out in each combination: at each point every fill
  there laid over each other, down to the first opaque one.

It knows no text, no finding and no level: `contrast` reads a scene through it.
"""

from __future__ import annotations

import itertools
import math
from bisect import bisect_left, bisect_right
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from _lib import gradient_laying, gradients, outlines
from _lib.gradient_laying import FILLED, Laid
from _lib.letter_shapes import Shape

#: What a mark lies on where no colour can be told: a picture, which a reviewer judges;
#: nothing at all; or a see-through fill with nothing opaque under it.
PICTURE = "picture"
NOTHING = "nothing"
CLEAR = "clear"

#: A fill thinner than this share of a mark's size, such as a rule under a title, does not
#: count under its outlines.
THIN = 1 / 8

#: How far apart two points on a mark's outlines may lie, as a share of its size.
APART = 1 / 2

#: Two points placed for a gradient's stops nearer than this share of the mark's size are one.
NEAR = 1 / 16

#: A point on the page, across and down; and an area, its left, top, right and bottom.
Point = tuple[float, float]
Area = tuple[float, float, float, float]

#: A colour a fill shows: its components and its alpha.
Shown = tuple[tuple[float, float, float], float]


@dataclass(frozen=True, eq=False)
class Fill:
    """A fill, or a picture, where it stands on the page: the element that draws it, how far its
    parent moves it, its area, and the name of its paint, None for a picture."""

    element: Mapping[str, Any]
    moved: Point
    area: Area
    paint: str | None

    @classmethod
    def of(cls, element: Mapping[str, Any], x: float, y: float) -> Fill | None:
        """The fill of an element drawn in a parent whose origin lies at `x y`; None where it
        paints none."""
        picture = element.get("type") == "image"
        if not picture and element.get("fill") is None:
            return None
        left, top, width, height = gradient_laying.frame_of(element)
        area = (x + left, y + top, x + left + width, y + top + height)
        return cls(element, (x, y), area, None if picture else str(element["fill"]))

    @classmethod
    def behind_a_run(cls, paint: str, top: float, bottom: float) -> Fill:
        """The ground behind a run on its line, from `top` to `bottom`. It runs past the run's
        ends, where the run's next span lies on it too."""
        area = (-math.inf, top, math.inf, bottom)
        return cls({"type": "ground", "fill": paint}, (0.0, 0.0), area, paint)

    @property
    def lit(self) -> bool:
        """Whether it takes its colour's gradient."""
        return self.element.get("type") in FILLED

    @property
    def thickness(self) -> float:
        left, top, right, bottom = self.area
        return min(right - left, bottom - top)

    def meets(self, area: Area) -> bool:
        left, top, right, bottom = self.area
        return left <= area[2] and right >= area[0] and top <= area[3] and bottom >= area[1]

    def holds(self, x: float, y: float) -> bool:
        """Whether it covers a point: a box or a picture by its frame, an ellipse by the ellipse
        its frame bounds, and a path by its outline and the rule that fills it, whose numbers
        lie in its parent's frame."""
        kind = self.element.get("type")
        if kind == "path":
            rule = str(self.element.get("fill-rule") or "nonzero")
            at = (x - self.moved[0], y - self.moved[1])
            return outlines.fills(str(self.element["d"]), rule, at)
        left, top, right, bottom = self.area
        if not (left <= x <= right and top <= y <= bottom):
            return False
        if kind == "ellipse":
            width, height = right - left, bottom - top
            if width <= 0 or height <= 0:
                return False
            dx = (x - left - width / 2) / (width / 2)
            dy = (y - top - height / 2) / (height / 2)
            return dx * dx + dy * dy <= 1
        return True

    def covers(self, area: Area) -> bool:
        """Whether it covers the whole of `area`. A path is never said to."""
        if self.element.get("type") == "path":
            return False
        corners = itertools.product((area[0], area[2]), (area[1], area[3]))
        return all(self.holds(x, y) for x, y in corners)


class Paints:
    """The colours of one scene as its fills show them, read once for each fill's paint."""

    def __init__(
        self, colours: Mapping[str, Mapping[str, Mapping[str, Any] | None]], keys: Sequence[str]
    ) -> None:
        self.colours = colours
        self.keys = keys
        self._ramps: dict[tuple[str, str], gradients.Ramp] = {}
        self._soft: dict[tuple[str | None, bool], bool] = {}

    def knows(self, paint: str) -> bool:
        return paint in self.colours

    def colour(self, paint: str, key: str) -> Mapping[str, Any] | None:
        return self.colours[paint].get(key)

    def gradient(self, fill: Fill, key: str) -> gradients.Gradient | None:
        """The gradient `fill` shows in the combination `key`; None where it shows none."""
        if fill.paint is None or not fill.lit or not self.knows(fill.paint):
            return None
        return gradients.of(self.colour(fill.paint, key))

    def ramp(self, paint: str, key: str, gradient: gradients.Gradient) -> gradients.Ramp:
        if (paint, key) not in self._ramps:
            self._ramps[paint, key] = gradients.Ramp(gradient)
        return self._ramps[paint, key]

    def opaque(self, fill: Fill, key: str) -> bool:
        """Whether `fill` hides what lies under it in `key`: a picture does, as nothing under it
        can be measured, and a fill with no colour there draws nothing."""
        if fill.paint is None:
            return True
        colour = self.colour(fill.paint, key)
        if colour is None:
            return False
        return gradients.opaque(colour if fill.lit else gradients.plain(colour))

    def flat(self, fill: Fill, key: str) -> bool:
        """Whether `fill` shows one opaque colour in `key`, or a picture, or nothing."""
        if fill.paint is None or self.colour(fill.paint, key) is None:
            return True
        return self.gradient(fill, key) is None and self.opaque(fill, key)

    def soft(self, fill: Fill) -> bool:
        """Whether `fill` shows a gradient, or what lies under it, in some combination."""
        mark = (fill.paint, fill.lit)
        if mark not in self._soft:
            known = fill.paint is not None and self.knows(fill.paint)
            self._soft[mark] = known and not all(self.flat(fill, key) for key in self.keys)
        return self._soft[mark]


def counts(fill: Fill, size: float) -> bool:
    """Whether `fill` counts under the outlines of a mark of `size` px (`THIN`)."""
    return fill.thickness >= THIN * size


def meeting(
    area: Area, painted: Iterable[Fill], paints: Paints, among: Sequence[str] | None = None
) -> list[Fill]:
    """The fills of `painted`, which gives the last drawn first, that meet `area`, down to the
    first that covers it and is opaque in each combination of `among`, all by default."""
    keys = paints.keys if among is None else among
    found = []
    for fill in painted:
        if not fill.meets(area):
            continue
        found.append(fill)
        if (fill.paint is None or paints.knows(fill.paint)) and (
            fill.covers(area) and all(paints.opaque(fill, key) for key in keys)
        ):
            break
    return found


def holding(point: Point, painted: Iterable[Fill], paints: Paints) -> list[Fill]:
    """The fills of `painted`, which gives the last drawn first, that hold `point`, down to the
    first that is opaque there in every combination."""
    found = []
    for fill in painted:
        if fill.holds(*point):
            found.append(fill)
            known = fill.paint is None or paints.knows(fill.paint)
            if known and all(paints.opaque(fill, key) for key in paints.keys):
                break
    return found


def flat_under(point: Point, fills: Sequence[Fill], paints: Paints, key: str) -> Fill | str | None:
    """The fill that shows at `point` in `key`, of `fills`, the last drawn first, where every one
    that counts is flat and opaque: `PICTURE`, or `NOTHING`, where none does, and None where a
    colour the brand lacks lies there. Any other fill is one that does not count, as a thin
    one, or meets none of the mark's ink."""
    for fill in fills:
        if not fill.holds(*point):
            continue
        if fill.paint is None:
            return PICTURE
        if not paints.knows(fill.paint):
            return None
        if paints.colour(fill.paint, key) is not None and paints.flat(fill, key):
            return fill
    return NOTHING


# --- the points of a mark -----------------------------------------------------------------------


@dataclass(frozen=True)
class Inked:
    """A shape a mark draws, its letter or its sign, on the page: the baseline of the line it
    lies on, from the page's top, from which the shape's own heights rise."""

    shape: Shape
    baseline: float

    @property
    def area(self) -> Area:
        shape = self.shape
        return (shape.left, self.baseline - shape.top, shape.right, self.baseline - shape.bottom)

    def on_page(self, x: float, y: float) -> Point:
        """A point of the shape's outline, in its units, on the page."""
        shape = self.shape
        return shape.x + x * shape.scale, self.baseline - shape.y - y * shape.scale

    def segments(self) -> Iterable[tuple[Point, Point]]:
        for x0, y0, x1, y1 in self.shape.outline.segments:
            yield self.on_page(x0, y0), self.on_page(x1, y1)

    def fills(self, x: float, y: float) -> bool:
        shape = self.shape
        return shape.outline.fills(
            (x - shape.x) / shape.scale, (self.baseline - shape.y - y) / shape.scale
        )


@dataclass
class Points:
    """The points a mark is measured at: where each lies, and the place among the mark's shapes
    of the one it lies on; and, for each fill of `fills`, the last drawn first, the places of
    the points it holds."""

    at: list[Point]
    of: list[int]
    fills: list[Fill]
    held: list[list[int]] = field(default_factory=list)


def bounds(inked: Sequence[Inked]) -> Area:
    areas = [each.area for each in inked]
    return (
        min(area[0] for area in areas),
        min(area[1] for area in areas),
        max(area[2] for area in areas),
        max(area[3] for area in areas),
    )


def points_on(inked: Sequence[Inked], fills: Sequence[Fill], paints: Paints, size: float) -> Points:
    """The points on the outlines of `inked`, a mark of `size` px, over `fills`, the last drawn
    first, of which each thinner than `THIN` of the size is left out."""
    counted = [fill for fill in fills if counts(fill, size)]
    points = Points([], [], counted)
    follows: list[tuple[int, int]] = []
    for place, each in enumerate(inked):
        for ring in each.shape.outline.sampled(APART * size / each.shape.scale):
            first = len(points.at)
            for x, y in ring:
                points.at.append(each.on_page(x, y))
                points.of.append(place)
            last = len(points.at) - 1
            follows += zip(range(first, last), range(first + 1, last + 1), strict=True)
            if last > first + 1:
                follows.append((last, first))  # a ring closes back to its first point
    held = _held(counted, points.at, 0)
    more: list[tuple[Point, int]] = []
    for fill, inside in zip(counted, held, strict=True):
        if not inside:
            found = next(
                (
                    (point, place)
                    for place, each in enumerate(inked)
                    if fill.meets(each.area) and (point := _point_in(fill, each)) is not None
                ),
                None,
            )
            if found is not None:
                more.append(found)
    more += _at_stops(points, follows, held, paints, size)
    points.at += [point for point, _ in more]
    points.of += [place for _, place in more]
    first = len(points.at) - len(more)
    further = _held(counted, points.at[first:], first)
    points.held = [[*one, *other] for one, other in zip(held, further, strict=True)]
    return points


def _held(fills: Sequence[Fill], at: Sequence[Point], first: int) -> list[list[int]]:
    """For each fill, the places of the points it holds, counted from `first`."""
    order = sorted(range(len(at)), key=lambda place: at[place][0])
    across = [at[place][0] for place in order]
    found = []
    for fill in fills:
        near = order
        if fill.element.get("type") != "path":
            near = order[bisect_left(across, fill.area[0]) : bisect_right(across, fill.area[2])]
        found.append(sorted(first + place for place in near if fill.holds(*at[place])))
    return found


def _point_in(fill: Fill, inked: Inked) -> Point | None:
    """A point of a shape's ink inside `fill`: on the shape's outline where it passes through
    the fill, or the fill's middle where the shape's ink holds the fill whole. None where the
    two do not meet."""
    left, top, right, bottom = fill.area
    for (ax, ay), (bx, by) in inked.segments():
        low, high = 0.0, 1.0
        for by_, near, far in ((bx - ax, left - ax, right - ax), (by - ay, top - ay, bottom - ay)):
            if by_ == 0:
                if near > 0 or far < 0:
                    low, high = 1.0, 0.0
                continue
            one, other = sorted((near / by_, far / by_))
            low, high = max(low, one), min(high, other)
        if low > high:
            continue
        for share in (low, (low + high) / 2, high):
            point = (ax + (bx - ax) * share, ay + (by - ay) * share)
            if fill.holds(*point):
                return point
    middle = ((left + right) / 2, (top + bottom) / 2)
    return middle if fill.holds(*middle) and inked.fills(*middle) else None


def _at_stops(
    points: Points,
    follows: Sequence[tuple[int, int]],
    held: Sequence[Sequence[int]],
    paints: Paints,
    size: float,
) -> list[tuple[Point, int]]:
    """A point wherever a stop of a gradient falls between two points that follow each other
    along an outline, in some combination, each with the shape it lies on. Two nearer than
    `NEAR` of the mark's size are one."""
    found: dict[tuple[int, int], tuple[Point, int]] = {}
    for fill, inside in zip(points.fills, held, strict=True):
        ways = {}
        for key in paints.keys:
            gradient = paints.gradient(fill, key)
            if gradient is not None and fill.paint is not None:
                laid = _laid(fill, gradient)
                turns = paints.ramp(fill.paint, key, gradient).turns
                if laid is not None:
                    ways[laid.start, laid.end, laid.radius, turns] = (laid, turns)
        if not ways:
            continue
        within = set(inside)
        for one, other in follows:
            if one not in within and other not in within:
                continue
            for laid, turns in ways.values():
                for point in _crossings(laid, turns, points.at[one], points.at[other]):
                    mark = (round(point[0] / (NEAR * size)), round(point[1] / (NEAR * size)))
                    found.setdefault(mark, (point, points.of[one]))
    return list(found.values())


def _crossings(laid: Laid, turns: Sequence[float], one: Point, other: Point) -> list[Point]:
    """The points between two at which the gradient `laid` takes a position of `turns`."""

    def at(share: float) -> Point:
        return one[0] + (other[0] - one[0]) * share, one[1] + (other[1] - one[1]) * share

    ends = [0.0, 1.0]
    if laid.radius is not None:
        # A round gradient's position falls to the point nearest its centre, then rises.
        ux, uy = other[0] - one[0], other[1] - one[1]
        length = ux * ux + uy * uy
        if length > 0:
            share = ((laid.start[0] - one[0]) * ux + (laid.start[1] - one[1]) * uy) / length
            if 0 < share < 1:
                ends.insert(1, share)
    found = []
    for low, high in itertools.pairwise(ends):
        first, last = laid.position(*at(low)), laid.position(*at(high))
        for turn in turns:
            if not min(first, last) < turn < max(first, last):
                continue
            start, end = low, high
            for _ in range(20):  # halved to a millionth of the way
                middle = (start + end) / 2
                if (laid.position(*at(middle)) < turn) == (first < last):
                    start = middle
                else:
                    end = middle
            found.append(at((start + end) / 2))
    return found


# --- the colours under them ---------------------------------------------------------------------


@dataclass(frozen=True)
class Ground:
    """What a point lies on: its colour, and the name of the paint on top there; or `why` no
    colour can be told, `PICTURE`, `NOTHING` or `CLEAR`."""

    colour: tuple[float, float, float]
    paint: str
    why: str = ""


def shown(points: Points, paints: Paints, key: str) -> list[Ground]:
    """What each of `points` lies on in the combination `key`: every fill there laid over each
    other, the last drawn on top, down to the first opaque one."""
    count = len(points.at)
    red, green, blue = [0.0] * count, [0.0] * count, [0.0] * count
    through = [1.0] * count  # how much of what lies further down still shows
    top: list[str] = [""] * count
    ended: list[str | None] = [None] * count
    for fill, held in zip(points.fills, points.held, strict=True):
        if fill.paint is None:
            for place in held:
                if ended[place] is None:
                    ended[place] = PICTURE
            continue
        colour = paints.colour(fill.paint, key)
        if colour is None:
            continue
        gradient = paints.gradient(fill, key)
        laid = None if gradient is None else _laid(fill, gradient)
        components, alpha = colour["components"], float(colour.get("alpha", 1))
        r, g, b = (float(component) for component in components)
        ramp = None if gradient is None else paints.ramp(fill.paint, key, gradient)
        for place in held:
            if ended[place] is not None:
                continue
            if ramp is not None and laid is not None:
                (r, g, b), alpha = ramp.at(laid.position(*points.at[place]))
            if alpha <= 0:
                top[place] = top[place] or fill.paint
                continue
            share = through[place] * alpha
            red[place] += share * r
            green[place] += share * g
            blue[place] += share * b
            through[place] *= 1 - alpha
            top[place] = top[place] or fill.paint
            if alpha >= 1:
                ended[place] = ""
    found = []
    for place in range(count):
        end = ended[place]
        if end is None:
            end = CLEAR if top[place] else NOTHING
        found.append(Ground((red[place], green[place], blue[place]), top[place], end))
    return found


def _laid(fill: Fill, gradient: gradients.Gradient) -> Laid | None:
    """`gradient` as it lies on `fill`, on the page."""
    left, top, right, bottom = fill.area
    return gradient_laying.on_frame(gradient, (left, top, right - left, bottom - top))
