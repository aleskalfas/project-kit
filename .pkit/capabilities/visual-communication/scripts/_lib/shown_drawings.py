"""What a piece's scenes show of drawings, and the size each picture needs (visual-communication
DEC-097 points 4 and 6).

- **What is shown** (`needed`): each output a drawing's picture is kept as, with the drawing's
  file and the pixels its picture needs, over every scene of the piece.
- **The size.** The width is twice the widest frame the piece shows the drawing in, whichever
  components show it, so where the brand gives them the same colours their pictures are one, and
  a page that shows the drawing large and on ten cards holds it once (point 5). Where the
  piece exports a PDF and its top has a physical size, it is 300 pixels for each inch the frame
  prints at, if that is more. It is rounded up to a multiple of 256 pixels, so a small move of
  the layout leaves the picture fresh, and no side passes 5632. The height follows from the
  drawing's proportions.
- **As the findings record keeps it** (`entries`, `stored`), so the check judges the pictures
  without computing a scene.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from _lib import component_drawings, made_scenes
from _lib.scene import SceneResult

#: The format of a document that prints, whose pages a top's physical size sets.
PRINTED = "pdf"

#: How many pixels a picture holds for each px of its widest frame, and for each inch it
#: prints at (DEC-097 point 4).
PIXELS_A_PX = 2
PIXELS_AN_INCH = 300

#: What a picture's width is rounded up to, and the longest side it takes: about 170 pixels an
#: inch on an A1 poster (DEC-097 point 4).
STEP = 256
LONGEST = 5632

MM_AN_INCH = 25.4


@dataclass(frozen=True)
class Needed:
    """A drawing a piece shows: the output its picture is kept as, its file's bare name, and the
    pixels its picture needs."""

    output: str
    file: str
    width: int
    height: int

    @property
    def holder(self) -> str:
        """What holds the drawing: `piece`, or its library's name."""
        return component_drawings.holder_of(self.output)


#: What a component shows whose picture is made for it: a drawing, or a 3D scene.
Pictured = Needed | made_scenes.Needed


def needed(
    results: Sequence[tuple[str, SceneResult]], exports: Sequence[str]
) -> dict[str, Pictured]:
    """Each drawing and each 3D scene the scenes `results` show, by its output, for a piece that
    exports the formats `exports`."""
    made = made_scenes.needed(
        (result.scene.size_key, each) for _, result in results for each in result.made_scenes
    )
    return {**_drawings(results, exports), **made}


def _drawings(
    results: Iterable[tuple[str, SceneResult]], exports: Sequence[str]
) -> dict[str, Needed]:
    """Each drawing the scenes show, with the pixels its picture needs."""
    widest: dict[tuple[str, str], float] = {}
    shown: dict[str, tuple[str, tuple[float, float]]] = {}
    for _, result in results:
        inches = _inches_a_px(result) if PRINTED in exports else 0.0
        for each in result.drawings:
            asked = each.frame * max(PIXELS_A_PX, inches * PIXELS_AN_INCH)
            drawing = component_drawings.holder_of(each.output), each.file
            widest[drawing] = max(widest.get(drawing, 0.0), asked)
            shown[each.output] = (each.file, each.proportions)
    return {
        output: Needed(
            output, file, *_size(widest[component_drawings.holder_of(output), file], proportions)
        )
        for output, (file, proportions) in sorted(shown.items())
    }


def _inches_a_px(result: SceneResult) -> float:
    """How many inches a px of the scene's pages prints at; 0 where its top has no physical
    size. Every page is as wide as the top (DEC-034 point 3)."""
    physical, top = result.scene.physical_size, result.scene.children
    width = float(top[0].properties["width"]) if top else 0.0
    return physical[0] / MM_AN_INCH / width if physical is not None and width > 0 else 0.0


def _size(asked: float, proportions: tuple[float, float]) -> tuple[int, int]:
    """The pixels of a picture asked to be `asked` pixels wide, of a drawing of `proportions`."""
    across, down = proportions
    width = max(math.ceil(round(asked, 6) / STEP), 1) * STEP
    width = min(width, LONGEST, max(math.floor(LONGEST * across / down), 1))
    return width, min(max(round(width * down / across), 1), LONGEST)


#: The fields of a findings record that keep the drawings and the 3D scenes a piece shows, each
#: left out where it shows none.
DRAWINGS, MADE_SCENES = "drawings", "made-scenes"


def entries(shown: Mapping[str, Pictured]) -> dict[str, Any]:
    """What is `shown` as the fields of the findings record that keep it, by their outputs."""
    drawings = {
        output: {"file": each.file, "pixels": {"width": each.width, "height": each.height}}
        for output, each in sorted(shown.items())
        if isinstance(each, Needed)
    }
    made = made_scenes.entries(
        {output: each for output, each in shown.items() if isinstance(each, made_scenes.Needed)}
    )
    return {
        **({DRAWINGS: drawings} if drawings else {}),
        **({MADE_SCENES: made} if made else {}),
    }


def stored(record: Mapping[str, Any]) -> dict[str, Pictured]:
    """What the findings record `record` keeps of them, read back. Raises KeyError or TypeError
    for an entry of another shape."""
    drawings = {
        output: Needed(output, entry["file"], entry["pixels"]["width"], entry["pixels"]["height"])
        for output, entry in (record.get(DRAWINGS) or {}).items()
    }
    return {**drawings, **made_scenes.stored(record.get(MADE_SCENES) or {})}
