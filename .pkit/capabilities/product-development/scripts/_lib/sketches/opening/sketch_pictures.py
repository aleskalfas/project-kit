"""The pictures the check writes for a sketcher to look at (DEC-007 point 8; DEC-008 point 8), PNGs
in `pictures/` of the sketcher's own folder, in place of those of an earlier run: one of each state,
numbered in the order they were shown, and one of each new view beside those it followed, numbered
in the page's order. The pictures of a saved sketch or a kept view are written the same way, into a
folder of their own (`pictures`), and so are those of a storyboard's frames, each by itself. Their
names are made here, from what the page calls its states and its views. Two of those may read alike
in a file's name, so the number is what keeps the names apart."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from _lib.common.plain_text import plain
from _lib.common.writes import Refused
from _lib.sketches.opening.sketch_reading import State

FOLDER = "pictures"

#: How long a name is, short of what a file system takes.
LONGEST = 80

_OTHER = re.compile(r"[^a-z0-9]+")


@dataclass(frozen=True)
class Picture:
    """A picture, the `name` of its file, and what of the page it is `of`, in words."""

    name: str
    png: bytes
    of: str


def of_state(number: int, state: State, png: bytes) -> Picture:
    """The picture of `state`, the `number`th shown, such as `03-spares-drawer--open.png`."""
    if state.name is None:
        named = "as-it-loads"
    else:
        whose = "page" if state.called is None else state.called
        named = f"{_plain(whose)}--{_plain(state.name)}"
    return Picture(f"{number:02d}-{named[:LONGEST]}.png", png, plain(str(state)))


def of_frame(place: int | None, png: bytes) -> Picture:
    """The picture of a storyboard's frame at `place` by itself, such as `frame-03.png`, or, with
    none, of a whole sketch, as the state it loads in is named."""
    if place is None:
        return of_state(1, State(), png)
    return Picture(f"frame-{place:02d}.png", png, f"frame {place}")


def of_view(number: int, code: str, png: bytes) -> Picture:
    """The picture of the page's `number`th new view, whose code is `code`, such as
    `view-02-vw-001-el-004-a.png`."""
    return Picture(
        f"view-{number:02d}-{_plain(code)[:LONGEST]}.png", png, f"the view {plain(code)}"
    )


def place(folder: Path) -> Path:
    """Where the pictures lie in the sketcher's `folder`. Raises Refused where it is reached through
    a link, or is no folder."""
    pictures = folder / FOLDER
    if pictures.is_symlink() or (pictures.exists() and not pictures.is_dir()):
        raise Refused(f"`{FOLDER}` in the sketcher's folder is no folder of its own: remove it")
    return pictures


def write(folder: Path, pictures: Sequence[Picture]) -> None:
    """Write `pictures` in their place in the sketcher's `folder`, once those of an earlier run are
    removed from it. Raises Refused as `place` does."""
    write_into(place(folder), pictures)


def write_into(into: Path, pictures: Sequence[Picture]) -> None:
    """Write `pictures` into the folder `into`, once those of an earlier run are removed from it."""
    for earlier in into.glob("*.png"):
        earlier.unlink()
    if pictures:
        into.mkdir(parents=True, exist_ok=True)
    for each in pictures:
        with (into / each.name).open("xb") as out:
            out.write(each.png)


def _plain(text: str) -> str:
    """`text` as a piece of a file's name: its letters and digits, whatever the page wrote."""
    parts = (_OTHER.sub("-", part).strip("-") for part in text.lower().split("--"))
    return "--".join(part for part in parts if part) or "unnamed"
