"""What a renderer does with a picture of a 3D scene that runs past its frame, and with a title that
picture draws (visual-communication DEC-099 points 3 and 4).

- **The picture** covers its image's frame and the overhang at each side (`spread`), at the frame's
  own scale. A page ends at its edge, so a renderer clips it there, save a page shown in a window
  wider than itself.
- **The title** stays real text, and is painted only where its picture is not shown, so no reader
  sees it twice (`picture_of`, `unpainted`). It holds no sign and no ground of a run, which
  the component's reading refuses (`layout`).
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Iterator, Mapping
from typing import Any

from _lib.plugins import seam

#: The mark of a text a file leaves to a picture to draw, which names the picture's image.
MARK = "data-drawn-by"


def spread(element: Mapping[str, Any]) -> dict[str, Any]:
    """The image `element` with the frame its picture covers: its own, and its overhang at each
    side."""
    overhang = float(element.get("overhang") or 0)
    if not overhang:
        return dict(element)
    return {
        **element,
        "x": float(element["x"]) - overhang,
        "width": float(element["width"]) + 2 * overhang,
    }


def runs_past(element: Mapping[str, Any]) -> bool:
    """Whether the image `element` has a picture wider than its frame."""
    return bool(element.get("overhang"))


def title_images(elements: Iterable[Mapping[str, Any]]) -> set[str]:
    """The trace id of each image among `elements`, and in the groups among them, whose picture
    draws a title."""
    return {str(each["drawn-by"]) for each in _every(elements) if "drawn-by" in each}


def _every(elements: Iterable[Mapping[str, Any]]) -> Iterator[Mapping[str, Any]]:
    for element in elements:
        yield element
        yield from _every(element.get("children", []))


def picture_of(
    text: Mapping[str, Any], pictures: Collection[Mapping[str, seam.Shown]]
) -> str | None:
    """The trace id of the image whose picture draws the text `text` in every combination a file
    holds, `pictures` what each image shows in each. None where one shows none, or where none
    draws it: the text is painted."""
    image = text.get("drawn-by")
    if image is None:
        return None
    held = all(image in shown and shown[image].file.is_file() for shown in pictures)
    return str(image) if held else None


def unpainted(text: Mapping[str, Any]) -> dict[str, Any]:
    """The text `text` with no paint on its letters."""
    paragraphs = text.get("paragraphs") or [[{}]]
    plain = [
        [{name: value for name, value in run.items() if name != "fill"} for run in runs]
        for runs in paragraphs
    ]
    return {**text, "paragraphs": plain}
