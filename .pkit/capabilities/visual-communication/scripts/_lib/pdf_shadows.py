"""A box's shadow as a PDF draws it (visual-communication DEC-098 points 4 and 5): each layer its
colour, over the whole of its reach, through a soft mask that holds all its pieces. The PDF
renderer (`plugins/pdf.py`) writes one before its box.

- **In the mask** each piece is a shading in grey, its grey the strength there. The middle comes
  first, then the edges, each `UNDER` px longer at both ends, then the corners over them. So a
  reader that softens a piece's edge shows no line between two.
- **The cut** is a clip of the page's, by the even-odd rule, over every layer of a box.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from _lib import shadow_laying
from _lib.gradient_laying import Frame
from _lib.pdf_gradients import Add, Mask, Standing, function, shading
from _lib.pdf_syntax import colour_text, number, xy
from _lib.shadow_laying import Cast, Piece
from _lib.shadows import Layer

#: How far a straight piece runs under each piece beside it, in px.
UNDER = 1.0


class Shadows:
    """The soft mask of each layer one file draws, with the name of its graphics state."""

    def __init__(self) -> None:
        self._masks: dict[Mask, str] = {}

    def paint(
        self, box: Mapping[str, Any], layers: Sequence[Layer], standing: Standing
    ) -> tuple[shadow_laying.Cut, str] | None:
        """What the shadow `layers` under `box`, whose parent stands at `standing`, is cut to, and
        the operators that draw it, the lowest layer first; None where it has none."""
        casts = shadow_laying.casts(box, layers)
        if not casts:
            return None
        drawn = []
        for cast in casts:
            rgb, alpha = colour_text(layers[cast.place]["color"])
            mask = _mask(cast, standing, number(alpha, 4))
            name = self._masks.setdefault(mask, f"C{len(self._masks)}")
            drawn.append(f"q /{name} gs {rgb} rg {_rectangle(cast.frame)} f Q\n")
        return shadow_laying.cut(box, casts), "".join(drawn)

    def states(self, add: Add) -> str:
        """Each soft mask as an entry of the file's graphics states, its form written by `add`."""
        return "".join(f" /{name} {mask.state(add)}" for mask, name in self._masks.items())


def _mask(cast: Cast, standing: Standing, opacity: str) -> Mask:
    """The soft mask of a layer, whose colour has the opacity `opacity`."""
    strengths = function([(at, [strength]) for at, strength in cast.stops])
    drawn, shadings = [], []
    for piece in cast.pieces:
        frame = _rectangle(_run_under(piece))
        if piece.start is None:
            drawn.append(f"{number(cast.middle, 4)} g {frame} f")
            continue
        name = f"S{len(shadings)}"
        shadings.append((name, shading(piece.laid(), "/DeviceGray", strengths)))
        drawn.append(f"q {frame} W n /{name} sh Q")
    return Mask(standing, "\n".join(drawn), tuple(shadings), opacity)


def _run_under(piece: Piece) -> Frame:
    """The frame of a piece with what it runs under those beside it: the middle on every side, an
    edge at both its ends, a corner nowhere."""
    x, y, width, height = piece.frame
    if piece.start is not None and piece.end is None:
        return piece.frame
    ways = ((0, 0), (0, 0)) if piece.start is None else (piece.start, piece.end or piece.start)
    across, down = (UNDER if ways[0][axis] == ways[1][axis] else 0.0 for axis in (0, 1))
    return x - across, y - down, width + 2 * across, height + 2 * down


def _rectangle(frame: Frame) -> str:
    return f"{xy(*frame[:2])} {xy(*frame[2:])} re"
