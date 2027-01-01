"""A drawing shown alone: large and small, on a light ground and on a dark one, for whoever
draws it to look at (visual-communication DEC-097 point 8).

Chrome draws the file in its own colours as its producer has it drawn (`plugins.drawing`), at
each size apart, so a small showing is drawn small rather than scaled. One picture for each
ground lies in the clone's local folder, never committed. It needs no piece, no brand and no
location.
"""

from __future__ import annotations

import base64
import re
from collections.abc import Iterator
from pathlib import Path

from _lib import svg_drawings
from _lib.files import Change, FileError, refuse_links
from _lib.plugins import drawing as producer
from _lib.root import LOCAL

#: Where a drawing shown alone lies, a folder for each drawing.
FOLDER = f"{LOCAL}/drawings"

#: The grounds it is shown on, by name.
GROUNDS = {"light": "#ffffff", "dark": "#14161c"}

#: The longest side of each showing, in px: large, then as an emblem in a list and in a line.
SIDES = (960, 192, 64)

#: The room around each showing, in px.
ROOM = 40


class Refused(Exception):
    """A drawing that cannot be shown; the message says why."""


def read(file: Path) -> tuple[svg_drawings.Drawing, bytes]:
    """The drawing the file `file` holds, and its bytes. Raises Refused."""
    try:
        with file.open("rb") as opened:
            data = opened.read(svg_drawings.MOST_BYTES + 1)
        return svg_drawings.read(data), data
    except OSError as exc:
        raise Refused(f"{file} cannot be read: {exc.strerror or exc}") from exc
    except svg_drawings.Unreadable as exc:
        raise Refused(f"{file} {exc.problem.message} — {exc.problem.fix}") from exc


def show(
    root: Path, browser: Path, name: str, drawing: svg_drawings.Drawing, data: bytes
) -> Iterator[Path]:
    """Draws the drawing `drawing`, whose file's bytes are `data`, on each ground, and gives the
    path of each picture, in a folder of `name` in the clone's local folder. Raises
    chromium.Stopped where the browser does not draw it, and Refused where a picture cannot be
    kept."""
    longest = max(drawing.width, drawing.height)
    sizes = [
        (
            max(round(drawing.width * side / longest), 1),
            max(round(drawing.height * side / longest), 1),
        )
        for side in SIDES
    ]
    folder = root / FOLDER / (re.sub(r"[^A-Za-z0-9-]+", "-", name).strip("-") or "drawing")
    width = max(wide for wide, _ in sizes) + 2 * ROOM
    height = sum(high + ROOM for _, high in sizes) + ROOM
    pictures: dict[Path, bytes] = {}
    with producer.drawing_in(browser, root / LOCAL) as (started, _):
        shown = []
        for wide, high in sizes:
            solid, picture = producer.draw(started, data, wide, high)
            held = base64.b64encode(picture).decode("ascii")
            shown.append((f"image/{'jpeg' if solid else 'png'}", held, wide, high))
        for ground, colour in GROUNDS.items():
            started.ask(_LAY, shown, colour, ROOM)
            clip = {"x": 0, "y": 0, "width": width, "height": height}
            pictures[folder / f"{ground}.png"] = started.picture(clip)
    change = Change(root)
    for path, picture in pictures.items():
        try:
            refuse_links(root, path)
        except FileError as exc:
            raise Refused(str(exc)) from exc
        change.write(path, picture)
    change.commit()
    yield from pictures


#: Lays each showing below the one before it on a ground of one colour.
_LAY = """async (shown, colour, room) => {
  document.body.style.cssText = `margin:0;padding:${room}px;background:${colour}`;
  document.body.replaceChildren(...shown.map(([kind, data, width, height]) => {
    const image = new Image(width, height);
    image.src = `data:${kind};base64,${data}`;
    image.style.cssText = `display:block;margin-bottom:${room}px`;
    return image;
  }));
  await Promise.all([...document.images].map((image) => image.decode()));
}"""
