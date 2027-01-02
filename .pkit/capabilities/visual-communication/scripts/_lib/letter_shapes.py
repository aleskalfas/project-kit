"""The shapes a line of text draws: each letter's outline from its face, and a run's sign, where
the engine places it (visual-communication DEC-053 point 1). The check of letters across lines
and the check of contrast as drawn read them.

- **A letter** (`letters`) is each glyph the engine shapes for a span's text, from the face of
  its run's role that measures the character, a later family where the first lacks it, at its
  run's size (`text.Face.glyphs`). A glyph with no outline, such as a space's, draws nothing.
  One its face draws from a bitmap or an SVG of its own has no outline to read.
- **A run's sign** (`sign_shape`) is read from its drawing as the scene maps it into its square.
- **An outline** (`Outline`) is held as the segments that bound it, each curve flattened into
  chords none further than `TOLERANCE` of its letter's size from the curve.

Reads no file but the faces' fonts.
"""

from __future__ import annotations

import functools
import io
import math
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from fontTools.pens.basePen import BasePen
from fontTools.ttLib import TTFont

from _lib.outlines import segments_of
from _lib.text import Face, Faces

#: How far a flattened curve may lie from the curve, as a share of its letter's size (DEC-053
#: point 1).
TOLERANCE = 0.001

#: What a run's sign is, in a message that names a letter by its characters.
A_SIGN = "a run's sign"

#: How many stretches of its width a shape's segments are kept by, so that few are read at
#: one point along it.
_STRETCHES = 64


#: A step of an outline: `M` or `L` to a point, `Q` or `C` by its controls to a point.
Step = tuple[str, tuple[float, ...]]


# --- what a line draws --------------------------------------------------------------------------


def letters(
    said: str,
    run: Mapping[str, Any],
    faces: Faces,
    at: float,
    size: float,
    otherwise: list[str],
    leaves_out: Callable[[str], bool] | None = None,
) -> Iterator[Shape]:
    """Each letter of a span's text `said`, which starts `at` px from the text's left edge, in
    its run's faces at `size`: shaped in pieces of one face each, each character by the first
    family of the run's role that has it, as the engine shapes it. A letter its face draws
    from a bitmap or an SVG of its own goes into `otherwise`, why it is not measured. One
    whose characters `leaves_out` names is passed over."""
    families = [str(family) for family in run.get("font-family") or []]
    if not families or not said:
        return
    held = [faces.face(family) for family in families]
    pen = 0.0
    for face, piece in _pieces(held, said):
        font = _font(face.path, face.sha256)
        glyphs = face.glyphs(piece)
        starts = sorted({glyph.cluster for glyph in glyphs})
        ends = dict(zip(starts, [*starts[1:], len(piece)], strict=True))
        for glyph in glyphs:
            characters = piece[glyph.cluster : ends[glyph.cluster]]
            if leaves_out is not None and leaves_out(characters):
                continue
            if font.drawn_otherwise(glyph.id):
                otherwise.append(
                    f"the face of `{face.family}` draws `{characters}` from a bitmap or an SVG of "
                    "its own"
                )
                continue
            outline = font.outline(glyph.id)
            if outline is not None:
                x, y = at + (pen + glyph.x) * size, glyph.y * size
                yield Shape(characters, outline, x, y, size, (font, glyph.id))
        pen += face.advance(piece)


def _pieces(held: Sequence[Face], said: str) -> list[tuple[Face, str]]:
    """`said` in pieces of one face each: each character measured by the first face that has
    it, else the first, as `text.Style` cuts a run's text."""
    pieces: list[tuple[Face, str]] = []
    for character in said:
        face = next((each for each in held if each.has(character)), held[0])
        if pieces and pieces[-1][0] is face:
            pieces[-1] = (face, pieces[-1][1] + character)
        else:
            pieces.append((face, character))
    return pieces


def sign_shape(sign: Mapping[str, Any], at: float, baseline: float, size: float) -> Shape | None:
    """A run's sign, read from its drawing as the scene maps it into its square: the square's
    left edge `at` px from the text's, its top `sign.top` below the line's (DEC-036 point
    3). None where it draws nothing."""
    data = sign.get("d")
    if not isinstance(data, str) or not data.strip():
        return None
    try:
        drawn = segments_of(data)
    except ValueError:
        return None
    tolerance = TOLERANCE * (size if size > 0 else float(sign.get("size", 0)))
    rings: list[list[tuple[float, float]]] = []
    for command, points in drawn:
        if command == "M":
            rings.append([(points[0], -points[1])])
        elif command == "L":
            rings[-1].append((points[0], -points[1]))
        elif command == "C":
            start = rings[-1][-1]
            controls = [(points[n], -points[n + 1]) for n in (0, 2, 4)]
            rings[-1].extend(_flattened(start, *controls, tolerance))
    outline = Outline.of(rings)
    if outline is None:
        return None
    return Shape(A_SIGN, outline, at, baseline - float(sign.get("top", 0)), 1.0)


class Outline:
    """A shape as the segments that bound it, in its own units, y up: its bounds, the x of each
    end of a segment, and its segments kept by the stretches of its width each covers, so that
    few are read at one point along it."""

    def __init__(self, segments: Sequence[tuple[float, float, float, float]]) -> None:
        self.segments = tuple(segments)
        xs = [x for x0, _, x1, _ in self.segments for x in (x0, x1)]
        ys = [y for _, y0, _, y1 in self.segments for y in (y0, y1)]
        self.left, self.right = min(xs), max(xs)
        self.bottom, self.top = min(ys), max(ys)
        self.xs = tuple(sorted(set(xs)))
        self._stretch = (self.right - self.left) / _STRETCHES or 1.0
        self._kept: list[list[tuple[float, float, float, float]]] = [[] for _ in range(_STRETCHES)]
        self._sampled: dict[float, tuple[tuple[tuple[float, float], ...], ...]] = {}
        for segment in self.segments:
            x0, _, x1, _ = segment
            for stretch in range(self._at(min(x0, x1)), self._at(max(x0, x1)) + 1):
                self._kept[stretch].append(segment)

    @classmethod
    def of(cls, rings: Sequence[Sequence[tuple[float, float]]]) -> Outline | None:
        """The outline whose parts are `rings`, each closed back to its first point as a fill
        closes it. None where it bounds nothing."""
        segments = []
        for ring in rings:
            for (x0, y0), (x1, y1) in zip(ring, [*ring[1:], ring[0]], strict=True):
                if (x0, y0) != (x1, y1):
                    segments.append((x0, y0, x1, y1))
        return cls(segments) if segments else None

    def sampled(self, step: float) -> tuple[tuple[tuple[float, float], ...], ...]:
        """Points along the outline, no two that follow each other further apart than `step`, in
        the shape's units: a ring of them for each of its parts, and its four farthest points,
        each on its own, so that a tip counts however short it is."""
        if step not in self._sampled:
            rings: list[tuple[tuple[float, float], ...]] = []
            ring: list[tuple[float, float]] = []
            end: tuple[float, float] | None = None
            walked = 0.0
            for x0, y0, x1, y1 in self.segments:
                if (x0, y0) != end:
                    if ring:
                        rings.append(tuple(ring))
                    ring, walked = [(x0, y0)], 0.0
                length = math.hypot(x1 - x0, y1 - y0)
                while 0 < step < walked + length:
                    share = (step - walked) / length
                    x0, y0 = x0 + (x1 - x0) * share, y0 + (y1 - y0) * share
                    length, walked = math.hypot(x1 - x0, y1 - y0), 0.0
                    ring.append((x0, y0))
                walked += length
                end = (x1, y1)
            rings.append(tuple(ring))
            points = [point for x0, y0, x1, y1 in self.segments for point in ((x0, y0), (x1, y1))]
            tips = {
                least(points, key=lambda point: point[axis])
                for least in (min, max)
                for axis in (0, 1)
            }
            self._sampled[step] = (*rings, *((tip,) for tip in sorted(tips)))
        return self._sampled[step]

    def fills(self, x: float, y: float) -> bool:
        """Whether the shape, filled as a font fills a glyph, by the nonzero rule, holds a
        point."""
        winding = 0
        for x0, y0, x1, y1 in self.segments:
            if (y0 <= y) != (y1 <= y) and x0 + (y - y0) * (x1 - x0) / (y1 - y0) > x:
                winding += 1 if y1 > y0 else -1
        return winding != 0

    def _at(self, x: float) -> int:
        return min(_STRETCHES - 1, max(0, int((x - self.left) / self._stretch)))

    def over(self, x: float) -> tuple[float, float] | None:
        """The lowest and the highest of the shape at `x`, in its units; None where it does not
        reach `x`."""
        near = 1e-9 * max(1.0, abs(x))
        if x < self.left - near or x > self.right + near:
            return None
        found: list[float] = []
        for x0, y0, x1, y1 in self._kept[self._at(x)]:
            first, last = min(x0, x1), max(x0, x1)
            if not first - near <= x <= last + near:
                continue
            if last - first <= near:
                found.extend((y0, y1))
            else:
                held = min(max(x, first), last)
                found.append(y0 + (held - x0) * (y1 - y0) / (x1 - x0))
        return (min(found), max(found)) if found else None


@dataclass(frozen=True)
class Shape:
    """A letter or a sign a line draws: what it is, in words; its outline, in its own units;
    and where the outline's origin stands, in px across from the text's left edge and up from
    the line's baseline, at `scale` px to its unit. `drawn` is the font and the glyph a letter
    is, None for a sign."""

    said: str
    outline: Outline
    x: float
    y: float
    scale: float
    drawn: tuple[_Font, int] | None = None

    def curves(self, places: int) -> list[Step]:
        """A letter's outline with its curves kept, in px from its origin, y up, to `places`
        decimals; none for a sign."""
        if self.drawn is None:
            return []
        font, glyph = self.drawn
        return [
            (step, tuple(round(each * self.scale, places) for each in points))
            for step, points in font.curves(glyph)
        ]

    @property
    def left(self) -> float:
        return self.x + self.outline.left * self.scale

    @property
    def right(self) -> float:
        return self.x + self.outline.right * self.scale

    @property
    def bottom(self) -> float:
        return self.y + self.outline.bottom * self.scale

    @property
    def top(self) -> float:
        return self.y + self.outline.top * self.scale

    def xs(self) -> Iterator[float]:
        return (self.x + x * self.scale for x in self.outline.xs)

    def over(self, x: float) -> tuple[float, float] | None:
        """Its lowest and highest at `x` px, in px up from its line's baseline."""
        found = self.outline.over((x - self.x) / self.scale)
        if found is None:
            return None
        return self.y + found[0] * self.scale, self.y + found[1] * self.scale


# --- outlines from a face -----------------------------------------------------------------------


class _Font:
    """The outlines of one committed font file, each glyph's read once, in ems, y up; and the
    glyphs its face draws from a bitmap or an SVG of its own."""

    def __init__(self, path: Path) -> None:
        self._font = TTFont(io.BytesIO(path.read_bytes()), lazy=True)
        self._order = self._font.getGlyphOrder()
        self._set = self._font.getGlyphSet()
        self._upem = float(self._font["head"].unitsPerEm)
        self._otherwise = _drawn_otherwise(self._font)
        self._outlines: dict[int, Outline | None] = {}

    def drawn_otherwise(self, glyph: int) -> bool:
        return glyph in self._otherwise

    def outline(self, glyph: int) -> Outline | None:
        """The glyph's outline in ems, each curve flattened within `TOLERANCE`; None where it
        draws nothing."""
        if glyph not in self._outlines:
            pen = _Flattening(self._set, TOLERANCE * self._upem)
            self._set[self._order[glyph]].draw(pen)
            rings = [[(x / self._upem, y / self._upem) for x, y in ring] for ring in pen.rings]
            self._outlines[glyph] = Outline.of(rings)
        return self._outlines[glyph]

    def curves(self, glyph: int) -> list[Step]:
        """The glyph's outline in ems, with its curves kept."""
        pen = _Stepping(self._set)
        self._set[self._order[glyph]].draw(pen)
        return [(step, tuple(each / self._upem for each in points)) for step, points in pen.steps]


@functools.lru_cache(maxsize=32)
def _font(path: Path, sha256: str) -> _Font:
    """The outlines of the font file at `path`, read once for its bytes, which `sha256` names."""
    del sha256  # it keys the cache: a file changed in place is read again
    return _Font(path)


def _drawn_otherwise(font: TTFont) -> frozenset[int]:
    """The glyphs a face draws from a bitmap or an SVG of its own: each its `SVG ` table holds
    a document for, and each one of its strikes of bitmaps, `sbix`, `CBDT` or `EBDT`, holds an
    image of."""
    found: set[int] = set()
    if "SVG " in font:
        for document in font["SVG "].docList:
            found.update(range(int(document.startGlyphID), int(document.endGlyphID) + 1))
    names: set[str] = set()
    if "sbix" in font:
        for strike in font["sbix"].strikes.values():
            names.update(
                name
                for name, glyph in strike.glyphs.items()
                if getattr(glyph, "imageData", None)
                or getattr(glyph, "graphicType", None) == "dupe"
            )
    for table in ("CBDT", "EBDT"):
        if table in font:
            for strike in font[table].strikeData:
                names.update(strike)
    found.update(font.getGlyphID(name) for name in names)
    return frozenset(found)


class _Flattening(BasePen):
    """A pen that draws a glyph as rings of points, each curve flattened into chords none
    further than `tolerance` from it, in the glyph's units."""

    def __init__(self, glyph_set: Any, tolerance: float) -> None:
        super().__init__(glyph_set)
        self.tolerance = tolerance
        self.rings: list[list[tuple[float, float]]] = []

    def _moveTo(self, pt: tuple[float, float]) -> None:
        self.rings.append([pt])

    def _lineTo(self, pt: tuple[float, float]) -> None:
        self.rings[-1].append(pt)

    def _curveToOne(
        self, pt1: tuple[float, float], pt2: tuple[float, float], pt3: tuple[float, float]
    ) -> None:
        start = self._getCurrentPoint()
        self.rings[-1].extend(_flattened(start, pt1, pt2, pt3, self.tolerance))

    def _qCurveToOne(self, pt1: tuple[float, float], pt2: tuple[float, float]) -> None:
        (x0, y0), (x1, y1), (x2, y2) = self._getCurrentPoint(), pt1, pt2
        first = (x0 + 2 / 3 * (x1 - x0), y0 + 2 / 3 * (y1 - y0))
        second = (x2 + 2 / 3 * (x1 - x2), y2 + 2 / 3 * (y1 - y2))
        self.rings[-1].extend(_flattened((x0, y0), first, second, (x2, y2), self.tolerance))

    def _closePath(self) -> None:
        pass  # each ring closes back to its first point (`Outline.of`)

    def _endPath(self) -> None:
        pass


class _Stepping(BasePen):
    """Keeps a glyph's outline as steps, its curves kept, each curve of a font of quadratic
    curves one of its own."""

    def __init__(self, glyphs: Any) -> None:
        super().__init__(glyphs)
        self.steps: list[Step] = []

    def _moveTo(self, pt: tuple[float, float]) -> None:
        self.steps.append(("M", pt))

    def _lineTo(self, pt: tuple[float, float]) -> None:
        self.steps.append(("L", pt))

    def _curveToOne(
        self, pt1: tuple[float, float], pt2: tuple[float, float], pt3: tuple[float, float]
    ) -> None:
        self.steps.append(("C", (*pt1, *pt2, *pt3)))

    def _qCurveToOne(self, pt1: tuple[float, float], pt2: tuple[float, float]) -> None:
        self.steps.append(("Q", (*pt1, *pt2)))


def _flattened(
    start: tuple[float, float],
    first: tuple[float, float],
    second: tuple[float, float],
    end: tuple[float, float],
    tolerance: float,
    depth: int = 0,
) -> list[tuple[float, float]]:
    """The points after `start` that draw a cubic curve as chords, each within `tolerance` of
    the curve: it is halved until each control point lies so near the chord, which then holds
    the curve within that distance, as the curve lies within its control points' hull."""
    if depth >= 24 or (
        _off(first, start, end) <= tolerance and _off(second, start, end) <= tolerance
    ):
        return [end]
    a, b, c = _middle(start, first), _middle(first, second), _middle(second, end)
    d, e = _middle(a, b), _middle(b, c)
    middle = _middle(d, e)
    return [
        *_flattened(start, a, d, middle, tolerance, depth + 1),
        *_flattened(middle, e, c, end, tolerance, depth + 1),
    ]


def _middle(one: tuple[float, float], other: tuple[float, float]) -> tuple[float, float]:
    return ((one[0] + other[0]) / 2, (one[1] + other[1]) / 2)


def _off(point: tuple[float, float], start: tuple[float, float], end: tuple[float, float]) -> float:
    """How far `point` lies from the chord between `start` and `end`."""
    (px, py), (ax, ay), (bx, by) = point, start, end
    dx, dy = bx - ax, by - ay
    length = dx * dx + dy * dy
    share = 0.0 if length == 0 else min(1.0, max(0.0, ((px - ax) * dx + (py - ay) * dy) / length))
    return ((px - ax - share * dx) ** 2 + (py - ay - share * dy) ** 2) ** 0.5
