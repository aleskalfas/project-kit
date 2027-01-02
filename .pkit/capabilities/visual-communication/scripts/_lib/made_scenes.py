"""The 3D scenes a piece shows, as its components' files name them, and what each picture needs
(visual-communication DEC-099 points 1, 3 and 4).

A piece's own component names one in an image part, `image: {file: harbour.js}`, a file of the
piece's `pictures/`, with the brand's roles and the models it reads, and how far its picture runs
past each side of its frame. A text part of the same component may say that the picture draws it.
This module holds:

- **The words** of the component's file (`KEYS`, `DRAWN_BY`), and the shape of the file's name.
- **The output its picture is kept as** (`output_of`), a drawing's, and the language after an `@`
  where it draws a title, as `piece.home.view@en`, since each language then has its own.
- **What a scene of the piece shows** (`Shown`): one 3D scene, at one size and in one language.
- **What its pictures need** (`Needed`): every size's frame, overhang and title, from which the
  pixels follow, two to a px. The findings record keeps it (`entries`, `stored`), the title by its
  hash alone, so the check judges the pictures without computing a scene.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from _lib import component_drawings
from _lib.title_letters import Title

#: What a 3D scene's file ends in, and the shape of its bare name.
EXTENSION = "js"
_BARE_NAME = re.compile(r"[a-z][a-z0-9-]*\.js")

#: What an image part that names one may give beside it, and what says a text is drawn by one.
ROLES, MODELS, OVERHANG = "roles", "models", "overhang"
KEYS = (ROLES, MODELS, OVERHANG)
DRAWN_BY = "drawn-by"

#: How many pixels a picture holds for each px of its frame, and its longest side.
PIXELS_A_PX = 2
LONGEST = 5632

#: The label of the finding on a frame and an overhang no picture can fill, or no page may take.
TOO_WIDE = "scene-overhang"


@dataclass(frozen=True)
class At:
    """What a 3D scene's picture is made for at one size: its frame, the overhang at each side,
    both in px, and the title it draws, if any, by its words and by the hash of its letters; with
    the letters themselves where the scene was computed in this run."""

    frame: tuple[float, float]
    overhang: float = 0.0
    words: str | None = None
    letters: str | None = None
    title: Title | None = field(default=None, compare=False)

    @property
    def pixels(self) -> tuple[int, int]:
        """The pixels of the whole picture: its frame and its overhang together."""
        width, height = self.frame
        across = round((width + 2 * self.overhang) * PIXELS_A_PX)
        return max(across, 1), max(round(height * PIXELS_A_PX), 1)

    @property
    def problem(self) -> tuple[str, str] | None:
        """Why no picture can fill it, and what mends it; None where one can."""
        width, height = self.pixels
        if height > LONGEST:
            return f"it is {height} pixels tall, more than {LONGEST}", "make its frame less tall"
        if width <= LONGEST:
            return None
        room = (LONGEST / PIXELS_A_PX - self.frame[0]) / 2
        fix = f"give it at most {int(room)} px" if room >= 0 else "make its frame narrower"
        return f"it is {width} pixels wide, more than {LONGEST}", fix


@dataclass(frozen=True)
class Shown:
    """A 3D scene an image of a scene shows: the output its picture is kept as, its file's bare
    name, the roles and the models its part names, and what its picture is made for there."""

    output: str
    file: str
    roles: tuple[str, ...]
    models: tuple[str, ...]
    at: At


@dataclass(frozen=True)
class Needed:
    """A 3D scene a piece shows in one language, or in each alike, with what its picture is made
    for at each key over the size axes."""

    output: str
    file: str
    roles: tuple[str, ...]
    models: tuple[str, ...]
    sizes: Mapping[str, At]


def names_scene(file: object) -> bool:
    """Whether an image part's `file` names a 3D scene, by its extension."""
    return isinstance(file, str) and file.endswith(f".{EXTENSION}")


def is_bare_name(name: object) -> bool:
    """Whether `name` is the bare name of a 3D scene's file."""
    return isinstance(name, str) and _BARE_NAME.fullmatch(name) is not None


def output_of(use: str, part: str, layout: str | None, language: str | None) -> str:
    """The output the picture of the 3D scene that `part` of the component `use` shows is kept
    as, in `language` where it draws a title."""
    output = component_drawings.output_of(use, part, layout)
    return output if language is None else f"{output}{component_drawings.IN_LANGUAGE}{language}"


def needed(shown: Iterable[tuple[str, Shown]]) -> dict[str, Needed]:
    """Each 3D scene among `shown`, each with the size's key of the scene that shows it, by its
    output. A component drawn twice at one size takes the larger frame."""
    found: dict[str, Needed] = {}
    for size, each in shown:
        held = found.setdefault(
            each.output, Needed(each.output, each.file, each.roles, each.models, {})
        )
        sizes = dict(held.sizes)
        if size not in sizes or sizes[size].pixels < each.at.pixels:
            sizes[size] = each.at
        found[each.output] = Needed(each.output, each.file, each.roles, each.models, sizes)
    return dict(sorted(found.items()))


def entries(held: Mapping[str, Needed]) -> dict[str, Any]:
    """The 3D scenes `held` as the findings record keeps them, by their outputs."""
    return {
        output: {
            "file": each.file,
            ROLES: list(each.roles),
            MODELS: list(each.models),
            "sizes": {size: _entry(at) for size, at in sorted(each.sizes.items())},
        }
        for output, each in sorted(held.items())
    }


def _entry(at: At) -> dict[str, Any]:
    width, height = at.frame
    title = {} if at.letters is None else {"title": {"words": at.words, "letters": at.letters}}
    return {"frame": {"width": width, "height": height}, OVERHANG: at.overhang, **title}


def stored(kept: Mapping[str, Any]) -> dict[str, Needed]:
    """The 3D scenes a findings record keeps, read back. Raises KeyError or TypeError for one of
    another shape."""
    return {
        output: Needed(
            output,
            entry["file"],
            tuple(entry[ROLES]),
            tuple(entry[MODELS]),
            {size: _at(at) for size, at in entry["sizes"].items()},
        )
        for output, entry in kept.items()
    }


def _at(entry: Mapping[str, Any]) -> At:
    frame, title = entry["frame"], entry.get("title") or {}
    size = (frame["width"], frame["height"])
    return At(size, entry[OVERHANG], title.get("words"), title.get("letters"))
