"""A title's letters, as a 3D scene that draws it is handed them (visual-communication DEC-099
point 3): each letter's outline, where the engine laid it, and its line.

The letters are those the engine shapes and places (`letter_shapes`), so the picture draws the
words where the page would. Each outline keeps its curves, in px, y up from its line's baseline,
its outer rings turning clockwise whatever its font's kind, so a program fills it alike.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from _lib.letter_shapes import Step, letters
from _lib.reading import canonical_bytes, sha256
from _lib.text import MEASURED, Faces

#: How many decimals of a px a letter's place and outline keep.
PLACES = 3


@dataclass(frozen=True)
class Letter:
    """A letter of a title: the characters it draws, its line, from 0, where its origin stands on
    that line's baseline, in px from its picture's frame, and its outline's steps."""

    said: str
    line: int
    x: float
    y: float
    outline: tuple[Step, ...]


@dataclass(frozen=True)
class Title:
    """A title a 3D scene draws: its words, how many lines they take, and its letters."""

    words: str
    lines: int
    letters: tuple[Letter, ...]

    def handed(self) -> dict[str, Any]:
        """The title as the 3D scene is handed it."""
        return {
            "text": self.words,
            "lines": self.lines,
            "letters": [
                {
                    "said": each.said,
                    "line": each.line,
                    "x": each.x,
                    "y": each.y,
                    "outline": [[step, *points] for step, points in each.outline],
                }
                for each in self.letters
            ],
        }

    @property
    def hash(self) -> str:
        """The hash of all of it, by which a picture made for other letters is stale."""
        return sha256(canonical_bytes(self.handed()))


def title_of(
    text: Mapping[str, Any], starts: Sequence[float], frame: tuple[float, float], faces: Faces
) -> tuple[Title, list[str]]:
    """The title the scene's text `text` holds, each line starting `starts` px right of its left
    edge, its letters placed from the corner `frame` of its picture's frame, which lies where the
    text does; and why each letter with no outline to hand over has none."""
    found: list[Letter] = []
    otherwise: list[str] = []
    paragraphs = text.get("paragraphs") or [[{}]]
    lines = text.get("lines") or []
    for index, (line, start) in enumerate(zip(lines, starts, strict=True)):
        runs = paragraphs[line.get("paragraph", 0)] or [{}]
        pen = float(text["x"]) + start - frame[0]
        baseline = float(text["y"]) + index * float(text["line-height"]) + float(line["baseline"])
        for span in line.get("spans") or []:
            run = runs[int(span.get("run", 0))]
            if run.get("measured", MEASURED) != MEASURED:
                otherwise.append(f"its style `{run.get('style')}` is measured from no font file")
                continue
            said, size = str(span.get("text", "")), float(run.get("font-size", 0))
            for shape in letters(said, run, faces, pen, size, otherwise):
                found.append(
                    Letter(
                        shape.said,
                        index,
                        round(shape.x, PLACES),
                        round(baseline - frame[1] - shape.y, PLACES),
                        _clockwise(shape.curves(PLACES)),
                    )
                )
            pen += float(span.get("width", 0))
    return Title(str(text.get("text", "")), len(lines), tuple(found)), otherwise


def _clockwise(steps: Sequence[Step]) -> tuple[Step, ...]:
    """An outline with its outer rings clockwise: as it is, or with every ring turned round."""
    rings: list[list[Step]] = []
    for step in steps:
        if step[0] == "M":
            rings.append([])
        rings[-1].append(step)
    if sum(_turned(ring) for ring in rings) <= 0:
        return tuple(steps)
    return tuple(step for ring in rings for step in _reversed(ring))


def _turned(ring: Sequence[Step]) -> float:
    """Twice the area a ring's ends bound, more than 0 where it turns against the clock."""
    ends = [points[-2:] for _, points in ring]
    return sum(
        x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ends, [*ends[1:], ends[0]], strict=True)
    )


def _reversed(ring: Sequence[Step]) -> list[Step]:
    """A ring walked the other way, each curve between the same ends."""
    ends = [points[-2:] for _, points in ring]
    found: list[Step] = [("M", ends[-1])]
    for place in range(len(ring) - 1, 0, -1):
        step, points = ring[place]
        controls = points[:-2]
        pairs = [controls[at : at + 2] for at in range(0, len(controls), 2)]
        turned = tuple(number for pair in reversed(pairs) for number in pair)
        found.append((step, (*turned, *ends[place - 1])))
    return found
