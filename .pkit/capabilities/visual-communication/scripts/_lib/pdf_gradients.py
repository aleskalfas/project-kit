"""A colour's gradients as a PDF draws them (visual-communication DEC-095 point 7): each a
shading pattern, a vector, with its see-through stops in a soft mask. The PDF renderer
(`plugins/pdf.py`) paints with them. A box's shadow is drawn through the same soft masks
(`pdf_shadows`).

- **A gradient** is a pattern of an axial shading, or, where it is round, a radial one, in
  DeviceRGB, carried on past both its ends. A pattern lies in the page's own coordinates,
  whatever the groups around a part move by, so its matrix holds the page's scale and where
  the part's parent stands (`Standing`).
- **Its see-through stops** lie in a soft mask by luminosity: a form that holds the same
  shading in DeviceGray, its grey the alpha. The form is written in the page's own units, its
  matrix undoing what the page's content is drawn under, since macOS's reader cuts a form's
  box to the page's box measured in the form's units, whatever its matrix is.
- **Its stops** are the plain sRGB ones the renderer is handed, joined by straight functions,
  so it mixes them as every renderer does.

Each pattern and each mask lies once in the file, however many parts draw it.
"""

from __future__ import annotations

import itertools
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from _lib.gradient_laying import Laid
from _lib.pdf_syntax import number, stream, xy

#: Writes an object of the file, and gives its number.
Add = Callable[[str | bytes], int]

#: The decimal places a position is written to.
PLACES = 5


@dataclass(frozen=True)
class Standing:
    """Where a part's parent stands on a page of the file: how many pt each px of the scene is,
    `scale`; how far above the page's foot the scene's top lies, in pt, `top`; the page's size
    in pt, `box`; and how far the groups around the part move it, in px, `moved`."""

    scale: float
    top: float
    box: tuple[float, float]
    moved: tuple[float, float] = (0.0, 0.0)

    def within(self, x: float, y: float) -> Standing:
        """Where what a group at `x y` in this parent holds stands."""
        return Standing(self.scale, self.top, self.box, (self.moved[0] + x, self.moved[1] + y))

    def onto_page(self) -> str:
        """The matrix from the parent's px onto the page's pt, down the page as a scene runs."""
        dx, dy = self.moved
        scale = self.scale
        return _matrix(scale, -scale, scale * dx, self.top - scale * dy)

    def off_page(self) -> str:
        """The matrix from the page's pt back to the parent's px."""
        dx, dy = self.moved
        scale = self.scale
        return _matrix(1 / scale, -1 / scale, -dx, self.top / scale - dy)


@dataclass(frozen=True)
class Mask:
    """A soft mask by luminosity: where the parent of what it masks stands, what it draws there,
    `content`, whose grey is the alpha, the shadings that names, each by its name, and an
    opacity over the whole of it."""

    standing: Standing
    content: str
    shadings: tuple[tuple[str, str], ...]
    opacity: str = ""

    def state(self, add: Add) -> str:
        """The mask as a graphics state, its form written by `add`."""
        box = " ".join(number(side) for side in self.standing.box)
        shadings = " ".join(f"/{name} {shading}" for name, shading in self.shadings)
        entries = (
            f" /Type /XObject /Subtype /Form /FormType 1 /BBox [0 0 {box}] "
            f"/Matrix [{self.standing.off_page()}] "
            f"/Group << /S /Transparency /CS /DeviceGray >> "
            f"/Resources << /Shading << {shadings} >> >>"
        )
        content = f"{self.standing.onto_page()} cm {self.content}"
        form = add(stream(content.encode("latin-1"), entries))
        opacity = f"/ca {self.opacity} " if self.opacity else ""
        return (
            f"<< /Type /ExtGState {opacity}/SMask << /Type /Mask /S /Luminosity /G {form} 0 R >> >>"
        )


class Gradients:
    """The gradients one file draws: each pattern, by what it holds, and each soft mask, each
    with the name of its resource."""

    def __init__(self) -> None:
        self._patterns: dict[str, str] = {}
        self._masks: dict[Mask, str] = {}

    def paint(self, laid: Laid, standing: Standing, *, stroke: bool = False) -> str:
        """The operators that set a gradient, laid on a part whose parent stands at `standing`,
        as the colour of a fill, or of a stroke; its soft mask first where it lets what lies
        under it through."""
        stops = laid.gradient["stops"]
        colours = function([(stop["position"], stop["components"]) for stop in stops])
        body = (
            f"<< /Type /Pattern /PatternType 2 /Matrix [{standing.onto_page()}] "
            f"/Shading {shading(laid, '/DeviceRGB', colours)} >>"
        )
        pattern = self._patterns.setdefault(body, f"P{len(self._patterns)}")
        space, colour = ("CS", "SCN") if stroke else ("cs", "scn")
        painted = f"/Pattern {space} /{pattern} {colour}"
        if all(float(stop["alpha"]) >= 1 for stop in stops):
            return painted
        alphas = function([(stop["position"], [stop["alpha"]]) for stop in stops])
        mask = Mask(standing, "/S sh", (("S", shading(laid, "/DeviceGray", alphas)),))
        name = self._masks.setdefault(mask, f"M{len(self._masks)}")
        return f"/{name} gs {painted}"

    def states(self, add: Add) -> str:
        """Each soft mask as an entry of the file's graphics states, its form written by `add`."""
        return "".join(f" /{name} {mask.state(add)}" for mask, name in self._masks.items())

    def patterns(self, add: Add) -> str:
        """The entry of the file's resources that names each pattern, each written by `add`;
        nothing where the file draws no gradient, so its resources are as before."""
        if not self._patterns:
            return ""
        named = " ".join(f"/{name} {add(body)} 0 R" for body, name in self._patterns.items())
        return f" /Pattern << {named} >>"


def _matrix(across: float, down: float, right: float, up: float) -> str:
    return f"{number(across, 6)} 0 0 {number(down, 6)} {number(right, 6)} {number(up, 6)}"


def shading(laid: Laid, space: str, function: str) -> str:
    """A gradient laid on a part as a shading in the colour space `space`, its colours by
    `function`, carried on past both its ends."""
    if laid.radius is None:
        kind, place = 2, f"{xy(*laid.start)} {xy(*laid.end)}"
    else:
        kind, place = 3, f"{xy(*laid.start)} 0 {xy(*laid.start)} {number(laid.radius)}"
    return (
        f"<< /ShadingType {kind} /ColorSpace {space} /Coords [{place}] "
        f"/Function {function} /Extend [true true] >>"
    )


def function(stops: Sequence[tuple[float, Sequence[Any]]]) -> str:
    """The function from 0 to 1 that runs straight between `stops`, each a position and its
    values, and keeps the first's before it and the last's after it. Two stops at one position
    are the run's end before it and its start after it, so they join no stretch."""
    held = [(0.0, stops[0][1]), *stops, (1.0, stops[-1][1])]
    written = [(number(position, PLACES), values) for position, values in held]
    parts, bounds = [], []
    for (start, first), (end, last) in itertools.pairwise(written):
        if start == end:
            continue
        parts.append(
            f"<< /FunctionType 2 /Domain [0 1] /C0 {_values(first)} /C1 {_values(last)} /N 1 >>"
        )
        bounds.append(end)
    return (
        f"<< /FunctionType 3 /Domain [0 1] /Functions [{' '.join(parts)}] "
        f"/Bounds [{' '.join(bounds[:-1])}] /Encode [{' '.join(['0 1'] * len(parts))}] >>"
    )


def _values(values: Sequence[Any]) -> str:
    return f"[{' '.join(number(value, 4) for value in values)}]"
