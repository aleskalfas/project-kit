"""How a gradient lies on a part (visual-communication DEC-095 points 2, 3 and 7): which paint of
an element takes one, and where it runs, in the part's own coordinates. Every renderer and
the check of contrast as drawn read it, so they agree.

- **A fill** (`fill_of`). A box or an ellipse takes its colour's `gradient`, across its own
  frame: a straight one along a line through the frame's middle, as long as CSS's
  `linear-gradient` makes it, or a round one, a circle whose position 1 falls on the frame's
  farthest corner from its centre.
- **An edge** (`edge_of`) takes the fill's gradient, over the same frame, where the two share
  one colour and one `gradient`. Any other edge is plain.
- **A line** (`stroke_of`) takes its colour's `line-gradient`, straight from its start to its
  end, whatever way it bends, and an arrowhead the colour at its end (`head_colour`).
- **A line that cannot carry one** draws plain. The engine marks it in the scene, under
  `PLAIN`, by its geometry alone (`plain_word`), so one mark serves every mode. `loss_of` says
  that loss in the words a renderer and the check share.

Every other paint, such as a text's, a sign's or a run's ground's, is plain, and never asks
here. Knows no renderer, no brand and no role: it reads an element and its colours.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from _lib import gradients
from _lib.gradients import ANGLE, FILL, LINE, Colour, Gradient
from _lib.scene_walk import route

#: The property of a line in a scene that can carry no gradient, and why, one word of
#: `PLAIN_SAID`.
PLAIN = "no-gradient"
SHARES_TRUNK = "shares-trunk"
RUNS_BACK = "runs-back"
ENDS_MEET = "ends-meet"

#: Each word of `PLAIN` in the words of the loss it causes.
PLAIN_SAID = {
    SHARES_TRUNK: "the line shares a trunk with others",
    RUNS_BACK: "a stretch of the line runs back against it",
    ENDS_MEET: "the line's two ends meet",
}

#: The elements whose fill takes a gradient.
FILLED = ("box", "ellipse")

#: The least length told from none, the scene's resolution: 1/100 px.
LEAST = 0.01

#: A point, across and down; and a frame, its left, its top, its width and its height.
Point = tuple[float, float]
Frame = tuple[float, float, float, float]

#: The colours of one combination, by the name a paint takes.
Colours = Mapping[str, Colour | None]


@dataclass(frozen=True)
class Laid:
    """A gradient laid on a part: position 0 at `start`, position 1 at `end`, or, where it is
    round, position 0 at `start`, its centre, and position 1 at `radius` px from it."""

    gradient: Gradient
    start: Point
    end: Point
    radius: float | None = None

    def position(self, x: float, y: float) -> float:
        """The gradient's position at a point, below 0 or past 1 beyond its ends."""
        dx, dy = x - self.start[0], y - self.start[1]
        if self.radius is not None:
            return math.hypot(dx, dy) / self.radius
        ux, uy = self.end[0] - self.start[0], self.end[1] - self.start[1]
        return (dx * ux + dy * uy) / (ux * ux + uy * uy)


def on_frame(gradient: Gradient, frame: Frame) -> Laid | None:
    """A fill's gradient across `frame`; None on a frame of no size, which draws nothing."""
    x, y, width, height = frame
    if width <= 0 or height <= 0:
        return None
    if ANGLE in gradient:
        turn = math.radians(float(gradient[ANGLE]))
        across, down = math.sin(turn), -math.cos(turn)
        half = (abs(width * across) + abs(height * down)) / 2
        cx, cy = x + width / 2, y + height / 2
        start = (cx - across * half, cy - down * half)
        return Laid(gradient, start, (cx + across * half, cy + down * half))
    share_x, share_y = gradient[gradients.CENTER]
    cx, cy = x + share_x * width, y + share_y * height
    farthest = max(math.hypot(cx - a, cy - b) for a in (x, x + width) for b in (y, y + height))
    return Laid(gradient, (cx, cy), (cx, cy), farthest)


def frame_of(element: Mapping[str, Any]) -> Frame:
    """An element's frame, in its parent's coordinates."""
    return (
        float(element.get("x", 0)),
        float(element.get("y", 0)),
        float(element.get("width", 0)),
        float(element.get("height", 0)),
    )


def fill_of(element: Mapping[str, Any], colours: Colours) -> Laid | None:
    """The gradient of an element's fill as it lies on it; None where the fill is plain."""
    if element.get("type") not in FILLED:
        return None
    held = gradients.of(colours.get(element.get("fill") or ""), FILL)
    return None if held is None else on_frame(held, frame_of(element))


def edge_of(element: Mapping[str, Any], colours: Colours) -> Laid | None:
    """The gradient of an element's edge as it lies on it, its fill's; None where the edge is
    plain."""
    fill = colours.get(element.get("fill") or "")
    if not gradients.alike(fill, colours.get(element.get("stroke") or "")):
        return None
    return fill_of(element, colours)


def stroke_of(line: Mapping[str, Any], colours: Colours) -> Laid | None:
    """The gradient of a line as it runs along it; None where the line is plain."""
    held = gradients.of(colours.get(line.get("stroke") or ""), LINE)
    if held is None or PLAIN in line:
        return None
    points = route(line)
    return Laid(held, points[0], points[-1])


def head_colour(line: Mapping[str, Any], colours: Colours, end: str) -> Colour | None:
    """The colour of the arrowhead at `end`, `start` or `end`, of a line that carries a
    gradient: the gradient's there; None where the line is plain."""
    laid = stroke_of(line, colours)
    return None if laid is None else gradients.end_colour(laid.gradient, start=end == "start")


# --- a line that cannot carry one ---------------------------------------------------------------


def plain_word(through: Sequence[Point], *, shares_trunk: bool) -> str | None:
    """Why a line through the points `through` can carry no gradient, a word of `PLAIN_SAID`;
    None where it can (DEC-095 point 3). `shares_trunk` says whether it is of a group drawn on
    a shared trunk."""
    if shares_trunk:
        return SHARES_TRUNK
    (ax, ay), (bx, by) = through[0], through[-1]
    ux, uy = bx - ax, by - ay
    length = math.hypot(ux, uy)
    if length < LEAST:
        return ENDS_MEET
    for (px, py), (qx, qy) in itertools.pairwise(through):
        if ((qx - px) * ux + (qy - py) * uy) / length < -LEAST:
            return RUNS_BACK
    return None


def loss_of(line: Mapping[str, Any], colours: Colours) -> str | None:
    """What is lost where the engine marked `line` as one that can carry no gradient and its
    colour gives one, in words; None where nothing is."""
    word = line.get(PLAIN)
    if word is None or gradients.of(colours.get(line.get("stroke") or ""), LINE) is None:
        return None
    return (
        f"the brand gives the role `{line['stroke']}` of its stroke a gradient for lines, and "
        f"{PLAIN_SAID.get(word, word)}, so it is drawn in the plain colour"
    )
