"""A canvas whose file holds several combinations of modes, and shows the one the reader's signals
name (visual-communication DEC-018 point 1, DEC-023 points 1, 4 and 8, DEC-097 point 5).

What both renderers of such a file share, the SVG renderer's switching files (`plugins.svg`) and
the HTML renderer's page files (`plugins.html`): the keys the file holds, the first naming it;
the signals that part each other key from the first; a loss in one of them; and the pictures.
A shadow lies alike in every key, so the file draws the first key's, in each key's colours
(DEC-098 point 2).

**A picture** every key shows alike is drawn once in its place. Any other is drawn once for each
picture the keys show there, each marked `data-shown-in` with the keys it shows in, and hidden
where the first key does not show it. A rule of each other key hides every such picture, then
shows those of its key (`_picture_rules`).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from _lib.canvas import Canvas, css_string, unshown
from _lib.plugins import seam
from _lib.shadows import Layers

#: The mark of a picture a file shows in some keys alone: those keys, a space apart.
SHOWN_IN = "data-shown-in"


class ModeCanvas(Canvas):
    """A canvas that draws the first key of a file, and knows every other it holds."""

    def __init__(
        self,
        declaration: Mapping[str, Any],
        scene: Mapping[str, Any],
        form: str,
        keys: Mapping[str, Mapping[str, str]],
        colours: Mapping[str, Mapping[str, Mapping[str, Any]]],
        font_file: Callable[[str], Path],
        pictures: Mapping[str, Mapping[str, seam.Shown]],
        shadows: Mapping[str, Mapping[str, Layers]] | None = None,
    ) -> None:
        if form not in declaration.get("holds-modes", {}):
            raise ValueError(f"the {declaration['name']} renderer writes no format `{form}`")
        if not keys:
            raise ValueError(f"a file of the format `{form}` holds at least one key")
        first = next(iter(keys))
        shadows = shadows or {key: {} for key in keys}
        super().__init__(
            declaration, scene, first, colours[first], font_file, pictures[first], shadows[first]
        )
        self.shadows_of = shadows
        self.pairs: Mapping[str, Mapping[str, Any]] = declaration["holds-modes"][form]
        self.keys = dict(keys)
        self.colours_of = colours
        self.every_colours = [colours[key] for key in self.keys]
        self.pictures_of = pictures
        self._parted = {key: self._parting(key) for key in self.keys if key != first}
        # Whether the file draws a picture that some key shows otherwise.
        self._apart = False

    def _shown_in_each(self) -> Sequence[Mapping[str, seam.Shown]]:
        return [self.pictures_of[key] for key in self.keys]

    def _parting(self, key: str) -> dict[str, str]:
        """The signals that part `key` from the first key, each with its value: one for each
        axis whose mode differs. Raises ValueError where that mode pairs with no signal."""
        first = self.keys[self.key]
        found = {}
        for axis, mode in self.keys[key].items():
            if mode == first.get(axis):
                continue
            pair = self.pairs.get(axis, {})
            if mode not in pair.get("pairs", {}):
                raise ValueError(
                    f"`{key}` and `{self.key}` differ in `{axis}`, whose mode `{mode}` pairs "
                    f"with no signal, so no file holds both"
                )
            found[pair["signal"]] = pair["pairs"][mode]
        return found

    def _lose_in(self, key: str, what: str, did: str, why: str) -> None:
        """A loss in the one combination `key`, which names it where the file holds several."""
        loss = seam.Loss(
            self.declaration["name"], what, did, why, key if len(self.keys) > 1 else None
        )
        if loss not in self.losses:
            self.losses.append(loss)

    def _image(self, element: Mapping[str, Any]) -> str:
        """An image as each key shows it. A picture every key shows alike is drawn once. Any
        other is drawn once for each picture the keys show, marked with the keys it shows in,
        and hidden where the first key does not show it. Each key that shows none reports the
        loss."""
        trace = str(element["id"])
        shown: dict[str, seam.Shown] = {}
        for key in self.keys:
            each = self.pictures_of[key].get(trace)
            if each is None or not each.file.is_file():
                self._lose_in(
                    key, trace, seam.LEFT_OUT, unshown(element, key, self.scene.get("piece"))
                )
            else:
                shown[key] = each
        held: dict[bytes, tuple[seam.Shown, list[str]]] = {}
        for key, each in shown.items():
            held.setdefault(each.file.read_bytes(), (each, []))[1].append(key)
        if len(held) == 1 and len(shown) == len(self.keys):
            return self._picture(element, shown[self.key])
        self._apart = self._apart or bool(held)
        return "".join(
            self._picture(
                element,
                each,
                (SHOWN_IN, " ".join(served)),
                ("display", None if self.key in served else "none"),
            )
            for each, served in held.values()
        )

    def _picture_rules(self, key: str) -> str:
        """The rules that show the pictures of `key` in place of the first key's; nothing where
        every key shows the same."""
        if not self._apart:
            return ""
        return f"[{SHOWN_IN}]{{display:none}}[{SHOWN_IN}~={css_string(key)}]{{display:inline}}"
