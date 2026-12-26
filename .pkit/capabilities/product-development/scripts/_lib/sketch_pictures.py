"""The pictures the check writes for a sketcher to look at (DEC-007 point 8; DEC-008 point 8), PNGs
in `pictures/` of the sketcher's own folder, in place of those of an earlier run: one of each state,
numbered in the order they were shown, and one of each new view beside those it followed. Their
names are made here, from what the page calls its states."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from _lib.sketch_reading import State
from _lib.writes import Refused

FOLDER = "pictures"

#: How long a name is, short of what a file system takes.
LONGEST = 80

_OTHER = re.compile(r"[^a-z0-9]+")


@dataclass(frozen=True)
class Picture:
    """A picture, and the `name` of its file."""

    name: str
    png: bytes


def of_state(number: int, state: State, png: bytes) -> Picture:
    """The picture of `state`, the `number`th shown, such as `03-spares-drawer--open.png`."""
    if state.name is None:
        named = "as-it-loads"
    else:
        whose = "page" if state.called is None else state.called
        named = f"{_plain(whose)}--{_plain(state.name)}"
    return Picture(f"{number:02d}-{named[:LONGEST]}.png", png)


def of_view(code: str, png: bytes) -> Picture:
    """The picture of the new view whose code is `code`, such as `view-vw-001-el-004-a.png`."""
    return Picture(f"view-{_plain(code)[:LONGEST]}.png", png)


def cleared(folder: Path) -> Path:
    """The folder of the pictures in the sketcher's `folder`, those of an earlier run removed from
    it. Raises Refused where it is reached through a link, or is no folder."""
    pictures = folder / FOLDER
    if pictures.is_symlink() or (pictures.exists() and not pictures.is_dir()):
        raise Refused(f"`{FOLDER}` in the sketcher's folder is no folder of its own: remove it")
    for each in pictures.glob("*.png"):
        each.unlink()
    return pictures


def write(folder: Path, pictures: Sequence[Picture]) -> None:
    """Write `pictures` in `folder`, one `cleared` gave, none over what lies there."""
    if pictures:
        folder.mkdir(exist_ok=True)
    for each in pictures:
        with (folder / each.name).open("xb") as out:
            out.write(each.png)


def _plain(text: str) -> str:
    """`text` as a piece of a file's name: its letters and digits, whatever the page wrote."""
    parts = (_OTHER.sub("-", part).strip("-") for part in text.lower().split("--"))
    return "--".join(part for part in parts if part) or "unnamed"
