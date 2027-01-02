"""A piece's 3D scenes drawn small, for whoever draws them to look at (visual-communication DEC-099
point 2).

Each is drawn by its producer as its picture is, with fewer samples and fewer pixels, so it is
ready in seconds. The pictures lie in the clone's local folder, never committed, and no page shows
one: a page shows the picture `pkit visual produce` keeps in the piece.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from pathlib import Path

from _lib import framing
from _lib.files import Change, FileError, refuse_links
from _lib.plugins import made_scene
from _lib.root import LOCAL

#: Where they lie: a folder for each piece, and in it one for each output.
FOLDER = f"{LOCAL}/small"


def draw(root: Path, plan: framing.Plan, programs: Mapping[str, Path]) -> Iterator[Path]:
    """Draws each variant of the 3D scene's `plan` small, and gives its path. Raises
    framing.Refused where it is not drawn, its cause what stopped it."""
    framing.runnable(plan, programs)
    handed = framing.handover(plan, programs)
    change = Change(root)
    drawn: list[Path] = []
    (root / LOCAL).mkdir(parents=True, exist_ok=True)
    try:
        for key, picture in made_scene.small(handed, root / LOCAL):
            path = root / FOLDER / plan.piece / plan.output / f"{key}.jpg"
            refuse_links(root, path)
            change.write(path, picture)
            drawn.append(path)
    except (made_scene.Undrawn, FileError) as exc:
        raise framing.Refused(f"`{plan.output}` was not drawn small: {exc}") from exc
    change.commit()
    yield from drawn
