"""The drawings of one page file: one size's pages each, of which a window shows one
(visual-communication DEC-102 points 1 and 2).

- **What a file holds once for them all** is `Shared`: each face, each picture, each arrowhead,
  gradient and shadow, and the count of the shapes it clips. All of it lies outside the
  drawings, so hiding one takes nothing from another.
- **A drawing's own rules** lie under the window widths that show it, its values in each mode
  and its rules under forced colours among them (`Placed.rules`). So two drawings may paint one
  role otherwise, and each other drawing is hidden there, which keeps it out of a search, a
  selection and what a reader's tools read.
- **A file of one size** holds one drawing, in no element of its own, and its rules lie under no
  width.
"""

from __future__ import annotations

import itertools
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

from _lib import window_sizes
from _lib.gradient_laying import Laid
from _lib.held_pictures import Pictures
from _lib.plugins.html_declaration import DECLARATION, MARKS
from _lib.plugins.seam import Loss
from _lib.shared_files import page_width
from _lib.svg_shadows import Shadows
from _lib.svg_text import attribute_text

#: The share of its own width a size shows from, as the renderer declares it.
SHOWS_FROM: float = DECLARATION["pages"]["shows-from"]


@dataclass
class Shared:
    """What the drawings of one file share, gathered as each is written: the characters drawn in
    each face, by its family and weight; each arrowhead, by its id; each gradient, by its text;
    the pictures; what the shadows point at; and the numbers of the shapes the file clips."""

    faces: dict[tuple[str, int], set[str]] = field(default_factory=dict)
    arrows: dict[str, tuple[str, str, str | None]] = field(default_factory=dict)
    gradients: dict[str, tuple[str, Laid]] = field(default_factory=dict)
    pictures: Pictures = field(default_factory=Pictures)
    shadows: Shadows = field(default_factory=Shadows)
    clips: Iterator[int] = field(default_factory=lambda: itertools.count(1))


def by_size(scenes: Mapping[str, Mapping[str, Any]], held: Iterable[str]) -> dict[str, list[str]]:
    """The keys `held` of each size a file holds, in their order, by the scene's key over the
    size axes, `scenes` the scene that serves each key."""
    found: dict[str, list[str]] = {}
    for key in held:
        found.setdefault(str(scenes[key].get("size-key")), []).append(key)
    return found


@dataclass(frozen=True)
class Placed:
    """Where a drawing lies in its file: its name, its key over the size axes, and the windows
    that show it; `alone` where the file holds no other."""

    name: str
    shown: window_sizes.Range
    alone: bool

    def rules(self, rules: str) -> str:
        """`rules` of the drawing alone, under the window widths that show it."""
        return rules if self.alone or not rules else f"@media {self.shown.media()}{{{rules}}}"

    def hiding(self) -> str:
        """The rule that hides each other drawing, which `rules` lays under this one's widths."""
        mark = MARKS["drawing"]
        return "" if self.alone else f'[{mark}]:not([{mark}="{self.name}"]){{display:none}}'

    def held(self, pages: str) -> str:
        """The drawing's `pages` as the file holds them."""
        if self.alone:
            return pages
        return f"<div {attribute_text([(MARKS['drawing'], self.name)])}>{pages}</div>"


def placed(scenes: Mapping[str, Mapping[str, Any]]) -> dict[str, Placed]:
    """Where the drawing of each size lies in the file that holds them all, `scenes` each size's
    scene by its key over the size axes. Raises ValueError where no window tells two apart: one
    has fixed pages, or none, or two are equally wide."""
    shown = windows(scenes)
    return {name: Placed(name, shown[name], alone=len(scenes) == 1) for name in scenes}


def windows(scenes: Mapping[str, Mapping[str, Any]]) -> dict[str, window_sizes.Range]:
    """The windows that show each size of the file that holds `scenes`, each size's scene by its
    key over the size axes: every one where the file holds one alone. Raises ValueError as
    `placed` does."""
    if len(scenes) == 1:
        return dict.fromkeys(scenes, window_sizes.Range())
    widths = {name: page_width(scene) for name, scene in scenes.items()}
    told = {name: width for name, width in widths.items() if width is not None}
    if len({round(width, 2) for width in told.values()}) < len(scenes):
        raise ValueError(
            f"no window's width tells the sizes {', '.join(f'`{name}`' for name in scenes)} "
            f"apart, so no file holds them all"
        )
    return window_sizes.ranges(told, SHOWS_FROM)


def losses(found: Sequence[tuple[Sequence[str], Sequence[Loss]]]) -> list[Loss]:
    """The losses of a file, `found` those of each of its drawings with the drawing's keys. One
    that names no key holds in every mode of the file (DEC-023 point 8). So where not every
    drawing reports it, it is named once for each key of a drawing that does."""
    everywhere = [
        loss for loss in found[0][1] if all(loss in reported for _, reported in found[1:])
    ]
    named: list[Loss] = []
    for drawn_keys, reported in found:
        for loss in reported:
            if loss.key is not None or loss in everywhere:
                named.append(loss)
            else:
                named += [replace(loss, key=key) for key in drawn_keys]
    return list(dict.fromkeys(named))
