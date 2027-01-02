"""How a shadow lies about its box (visual-communication DEC-098 points 4 and 5): the pieces each
layer is drawn in, and what they are cut to. Every renderer draws from these, so all agree.

- **A layer** is a rounded box of its own: its box moved by the offsets and grown by the
  spread. Its blur falls off across the edge as CSS's `box-shadow` does, by a normal
  distribution whose deviation is half the blur. It is drawn `REACH` blurs far. Measured on a
  faint and a strong shadow, every output lay within 8 of a colour's 255 steps of Chrome's own.
- **Nine pieces** draw it: a gradient along each edge, one about each corner, and the plain
  middle, laid edge to edge. All share the stops of one gradient, each a strength from 0 to 1 at
  a position: 0 where a piece meets the middle, 1 at the shadow's outer edge. A renderer
  multiplies a strength by its colour's alpha.
- **A corner** turns about a point as far in from both edges as `_turn` says, which keeps it
  near what a browser blurs.
- **A box small against its blur** casts a weaker shadow, by the blur's own peak over its width
  and its height.
- **The cut** is all of the shadow outside the box's own outline, `UNDER` px of it under the
  box's edge, so no line of the page shows between the two.

Knows no renderer, no brand and no colour. Standard library and `_lib` only.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from _lib.gradient_laying import LEAST, Frame, Laid, frame_of
from _lib.shadows import Layer

#: How far past its edge a shadow is drawn, in blurs.
REACH = 1.25

#: How many stops its gradient takes from the strongest to none.
STOPS = 12

#: The share of a piece past the shadow's reach, where its gradient has come to none. Chrome's
#: reader of PDF takes a gradient in 256 steps, and would carry on what a sharp edge has there.
PAST = 0.01

#: How far under its box's edge a shadow runs, in px.
UNDER = 0.5

#: The least blur drawn, in px: a sharper edge would have no width to lay a gradient on.
SHARPEST = 0.1

#: The share of the blur a corner turns by, beside the shadow's own radius.
_SOFTENED = 0.95


@dataclass(frozen=True)
class Piece:
    """One piece of a layer: its frame, in the box's own coordinates, and the way its gradient
    runs, in shares of its width and its height. A straight one runs from `start` to `end`; a
    round one is a circle about `start` as wide as the piece, and has no `end`; the plain middle
    has neither."""

    frame: Frame
    start: tuple[int, int] | None = None
    end: tuple[int, int] | None = None

    def laid(self) -> Laid:
        """The run of its gradient, in the box's own coordinates."""
        x, y, width, height = self.frame
        assert self.start is not None
        start = (x + self.start[0] * width, y + self.start[1] * height)
        if self.end is None:
            return Laid({}, start, start, width)
        return Laid({}, start, (x + self.end[0] * width, y + self.end[1] * height))


@dataclass(frozen=True)
class Cast:
    """A layer under one box: its place among the layers, its frame as far as it reaches, the
    strength at each position of its gradient, the middle's, and its pieces: the middle, then
    the edges, then the corners."""

    place: int
    frame: Frame
    stops: tuple[tuple[float, float], ...]
    middle: float
    pieces: tuple[Piece, ...]


@dataclass(frozen=True)
class Cut:
    """What a shadow is cut to: all of `around` outside `hole`, whose corners are of `radius`."""

    around: Frame
    hole: Frame
    radius: float


def alone(box: Mapping[str, Any]) -> bool:
    """Whether a box of a scene holds only a shadow, neither a fill nor a stroke."""
    return "shadow" in box and not ("fill" in box or "stroke" in box)


def casts(box: Mapping[str, Any], layers: Sequence[Layer]) -> list[Cast]:
    """Each layer of a shadow as it lies under `box`, the lowest first. A layer whose spread
    leaves it no size is left out, and so is each of a box of no size."""
    frame, radius = _outline(box)
    if frame[2] <= 0 or frame[3] <= 0:
        return []
    laid = [_cast(place, frame, radius, layer) for place, layer in enumerate(layers)]
    return [cast for cast in reversed(laid) if cast is not None]


def cut(box: Mapping[str, Any], drawn: Sequence[Cast]) -> Cut:
    """What the layers `drawn` under `box` are cut to."""
    (x, y, width, height), radius = _outline(box)
    frames = [(x, y, width, height), *(cast.frame for cast in drawn)]
    left, top = (min(frame[side] for frame in frames) for side in (0, 1))
    right, foot = (max(frame[side] + frame[side + 2] for frame in frames) for side in (0, 1))
    hole = (x + UNDER, y + UNDER, max(width - 2 * UNDER, 0.0), max(height - 2 * UNDER, 0.0))
    return Cut((left, top, right - left, foot - top), hole, max(radius - UNDER, 0.0))


def _outline(box: Mapping[str, Any]) -> tuple[Frame, float]:
    """A box's frame, and the radius of its outer corners: its stroke is drawn inside the frame,
    its radius along the stroke's middle."""
    frame = frame_of(box)
    radius = float(box.get("rx") or 0)
    if radius > 0 and box.get("stroke"):
        radius += float(box.get("stroke-width", 1)) / 2
    return frame, min(radius, frame[2] / 2, frame[3] / 2)


def _cast(place: int, box: Frame, radius: float, layer: Layer) -> Cast | None:
    spread, blur = float(layer["spread"]), max(float(layer["blur"]), SHARPEST)
    x, y = box[0] + layer["offsetX"] - spread, box[1] + layer["offsetY"] - spread
    width, height = box[2] + 2 * spread, box[3] + 2 * spread
    if width <= 0 or height <= 0:
        return None
    turn = _turn(max(radius + spread, 0.0) if radius > 0 else 0.0, blur, min(width, height) / 2)
    fades, none = max(0.0, turn - REACH * blur), turn + REACH * blur
    size = _to_place(none / (1 - PAST))
    ramp = [fades + (none - fades) * step / (STOPS - 1) for step in range(STOPS)]
    weaker = math.erf(width / blur / math.sqrt(2)) * math.erf(height / blur / math.sqrt(2))
    stops = tuple(
        (at / size, weaker * _strength(at - turn, blur))
        for at in (*((0.0,) if fades else ()), *ramp, size)
    )
    out = size - turn
    left, top = _to_place(x - out), _to_place(y - out)
    right, foot = _to_place(x + width + out), _to_place(y + height + out)
    frame = (left, top, right - left, foot - top)
    return Cast(place, frame, stops, stops[0][1], _pieces(frame, size))


def _to_place(length: float) -> float:
    """`length` to the places a renderer writes, so two pieces that meet meet as written."""
    return round(length / LEAST) * LEAST


def _turn(radius: float, blur: float, most: float) -> float:
    """How far in from both its edges the point a corner's gradient turns about lies."""
    return min(math.hypot(radius, _SOFTENED * blur), most)


def _strength(distance: float, blur: float) -> float:
    """How strong a shadow is `distance` px outside its edge, 1 deep inside it, none at its
    reach."""
    least = _normal(-2 * REACH)
    return min(1.0, max(0.0, (_normal(-2 * distance / blur) - least) / (1 - 2 * least)))


def _normal(deviations: float) -> float:
    return (1 + math.erf(deviations / math.sqrt(2))) / 2


def _pieces(frame: Frame, size: float) -> tuple[Piece, ...]:
    """The nine pieces of a layer that reaches over `frame`, each corner's side `size` long; one
    of no size is left out."""
    x, y, width, height = frame
    right, foot = x + width - size, y + height - size
    across, down = width - 2 * size, height - 2 * size
    pieces = (
        Piece((x + size, y + size, across, down)),
        Piece((x + size, y, across, size), (0, 1), (0, 0)),
        Piece((x + size, foot, across, size), (0, 0), (0, 1)),
        Piece((x, y + size, size, down), (1, 0), (0, 0)),
        Piece((right, y + size, size, down), (0, 0), (1, 0)),
        Piece((x, y, size, size), (1, 1)),
        Piece((right, y, size, size), (0, 1)),
        Piece((x, foot, size, size), (1, 0)),
        Piece((right, foot, size, size), (0, 0)),
    )
    return tuple(piece for piece in pieces if min(piece.frame[2:]) >= LEAST)
