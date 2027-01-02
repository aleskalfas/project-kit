"""A box's shadow as SVG (visual-communication DEC-098 points 4 and 5): the shapes the canvas
writes before a box, and what they point at, which a page defines once.

- **Each piece** is a `<rect>` of its own, marked `data-shadow` with its box's trace id, cut by a
  `clipPath` to the outside of the box. No group is added, since the viewing step reads a
  group's move alone (DEC-045 point 1). It is drawn with no softened edge, so two pieces that
  meet leave no line between them.
- **A gradient** lies in shares of its piece, so one serves every box whose layer has its stops.
  Its stops are written once, and each of its ways points at them.
- **Which colour** a piece takes is its caller's (`Shade`), so a file that switches modes gives
  each its own.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from typing import Any

from _lib import shadow_laying
from _lib.shadow_laying import Cast, Cut, Piece
from _lib.shadows import Layer
from _lib.svg_text import attribute_text, number

#: The attribute that marks each shape of a shadow, with its box's trace id.
MARK = "data-shadow"

#: The rule that draws no shadow, which a file holds under forced colours.
HIDDEN = f"[{MARK}]{{display:none}}"

#: The starts of the ids a page gives what a shadow points at, each ended by its number.
GRADIENT_ID = "pkit-shadow-"
CUT_ID = "pkit-cast-"

#: The decimal places a strength is written to.
PLACES = 4

#: A piece's paint, the value of its fill and its opacity, from a colour's text and its alpha.
Shade = Callable[[str, float], tuple[str, str]]

#: The attributes that paint a piece of the layer at a place, from its shade.
Paint = Callable[[int, Shade], list[tuple[str, Any]]]


class Shadows:
    """What the shadows of a page, or of a file, point at, each defined once."""

    def __init__(self) -> None:
        # The id of each run of stops, by its text; each way it lies, by its id; and the id of
        # each cut, by its path.
        self._stops: dict[str, str] = {}
        self._ways: dict[str, str] = {}
        self._cuts: dict[str, str] = {}

    @property
    def drawn(self) -> bool:
        """Whether any shadow is drawn."""
        return bool(self._cuts)

    def before(
        self,
        box: Mapping[str, Any],
        layers: Sequence[Layer],
        outline: Callable[[Cut], str],
        paint: Paint,
    ) -> str:
        """The shapes of the shadow `layers` under `box`, the lowest layer first. `outline` gives
        what they are cut to as path data, by the even-odd rule, and `paint` each one's paint."""
        casts = shadow_laying.casts(box, layers)
        if not casts:
            return ""
        path = outline(shadow_laying.cut(box, casts))
        cut = self._cuts.setdefault(path, f"{CUT_ID}{len(self._cuts) + 1}")
        drawn = []
        for cast in casts:
            for piece in cast.pieces:
                x, y, width, height = map(number, piece.frame)
                attributes = [
                    *((MARK, box["id"]), ("x", x), ("y", y), ("width", width), ("height", height)),
                    *(("clip-path", f"url(#{cut})"), ("shape-rendering", "crispEdges")),
                    *paint(cast.place, self._shade(cast, piece)),
                ]
                drawn.append(f"<rect {attribute_text(attributes)}/>")
        return "".join(drawn)

    def _shade(self, cast: Cast, piece: Piece) -> Shade:
        def shade(colour: str, alpha: float) -> tuple[str, str]:
            if piece.start is None:
                return colour, number(alpha * cast.middle, PLACES)
            return f"url(#{self._gradient(cast, piece, colour, alpha)})", "1"

        return shade

    def _gradient(self, cast: Cast, piece: Piece, colour: str, alpha: float) -> str:
        """The id of the gradient of `piece` in `colour`, defined where it is new."""
        stops = "".join(
            f'<stop offset="{number(at, PLACES)}" stop-color="{colour}" '
            f'stop-opacity="{number(alpha * strength, PLACES)}"/>'
            for at, strength in cast.stops
        )
        held = self._stops.setdefault(stops, f"{GRADIENT_ID}{len(self._stops) + 1}")
        way = (*(piece.start or ()), *(piece.end or ()))
        name = f"{held}-{''.join(map(str, way))}"
        if piece.end is None:
            kind, place = "radialGradient", zip(("cx", "cy", "r"), (*way, 1), strict=True)
        else:
            kind, place = "linearGradient", zip(("x1", "y1", "x2", "y2"), way, strict=True)
        at = attribute_text([("id", name), ("href", f"#{held}"), *place])
        self._ways[name] = f"<{kind} {at}/>"
        return name

    def definitions(self) -> str:
        """The gradients and the cuts, each in the order the shapes first point at it."""
        stops = (
            f'<linearGradient id="{name}">{text}</linearGradient>'
            for text, name in self._stops.items()
        )
        cuts = (
            f'<clipPath id="{name}"><path clip-rule="evenodd" d="{path}"/></clipPath>'
            for path, name in self._cuts.items()
        )
        return "".join((*stops, *self._ways.values(), *cuts))
