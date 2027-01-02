"""The producer of made 3D scenes: Chrome runs the 3D scene's file with a pinned three.js and draws
it by path tracing, for each set of colours, size and title (visual-communication DEC-099 points 1
to 4).

The file is code, so the browser starts shut off: it reaches no network and no file of the machine,
and is served the file, its models and its pin's files alone (`shut_browser`, `made_scene.runtime`).
Nothing is fetched here: a pin the clone lacks stops the run, naming the command that fetches it.
What the page draws of a hand-over is `made_scene/draw.js`, which this module asks for each variant.

`produce` makes the pictures a page shows. `small` makes the same scene's in a few seconds, for
whoever draws it to look at, which no page shows.
"""

from __future__ import annotations

import base64
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import pictures, shut_browser, three_pins
from _lib.made_scene import runtime
from _lib.plugins.drawing import css
from _lib.root import project_root

#: The producer's word for the 3D scene's file, and for the program that draws. Every other file it
#: is handed is a model, by the name the 3D scene shows it by.
FILE = "scene"
PROGRAM = "chrome"

#: How closely a JPEG keeps the picture, from 0 to 1.
QUALITY = 0.9

#: How long the page may take to be ready, in seconds, and one picture to be drawn.
READY_SECONDS = 60.0
DRAW_SECONDS = 1200.0

#: Calls the page's drawing with what it is handed.
_DRAW = '(handed) => window.pkit.run("/draw.js", "draw", handed)'


@dataclass(frozen=True)
class Finish:
    """How finely a picture is drawn: how many times light is followed through each pixel, and the
    widest it is, in pixels, where it is made smaller than its page needs."""

    samples: int
    widest: int | None = None

    def pixels(self, asked: Mapping[str, int]) -> dict[str, int]:
        """The pixels drawn for a picture of the size `asked`."""
        width, height = asked["width"], asked["height"]
        if self.widest is None or width <= self.widest:
            return {"width": width, "height": height}
        return {"width": self.widest, "height": max(round(height * self.widest / width), 1)}


#: The picture a page shows, and the small one.
FULL = Finish(samples=64)
SMALL = Finish(samples=16, widest=720)


class Undrawn(Exception):
    """A 3D scene no picture is made of; the message says why and what to do."""


def produce(handover: Mapping[str, Any], out_dir: Path) -> dict[str, Any]:
    """Writes each variant's picture, `<variant key>.jpg`. Raises Undrawn where something it needs
    is missing, and chromium.Stopped where the browser does not draw it."""
    version = ""
    for key, picture, drawn_by in _drawn(handover, out_dir.parent, FULL):
        (out_dir / f"{key}.jpg").write_bytes(picture)
        version = drawn_by
    return {"points": {}, "programs": {PROGRAM: version}}


def small(handover: Mapping[str, Any], folder: Path) -> Iterator[tuple[str, bytes]]:
    """Each variant's small picture, by its key; the browser's own files lie under `folder`. Raises
    as `produce`."""
    for key, picture, _ in _drawn(handover, folder, SMALL):
        yield key, picture


def _drawn(
    handover: Mapping[str, Any], folder: Path, finish: Finish
) -> Iterator[tuple[str, bytes, str]]:
    """Each variant's key and picture, with the browser's version."""
    files = {name: Path(path) for name, path in handover["files"].items()}
    code = files.pop(FILE).read_bytes()
    root = project_root()
    try:
        pin = three_pins.held_by(root, code.decode("utf-8", "replace"))
    except three_pins.Unheld as exc:
        raise Undrawn(f"the 3D scene's file: {exc}") from exc
    served = runtime.served(root, pin, code, _fetched(files))
    program = Path(handover["programs"][PROGRAM])
    with shut_browser.serving(program, folder, served) as (started, version):
        started.ask(runtime.READY, within=READY_SECONDS)
        for key, variant in handover["variants"].items():
            handed = _handed(handover, key, variant, files, finish)
            picture = started.ask(_DRAW, handed, within=DRAW_SECONDS)
            if started.refused:
                refused = ", ".join(dict.fromkeys(started.refused))
                raise Undrawn(f"the 3D scene asked for {refused}, which was refused")
            yield key, base64.b64decode(picture), version


def _fetched(models: Mapping[str, Path]) -> Mapping[str, Path]:
    """The models, each with its own bytes in the clone. Raises Undrawn for one whose large-file
    store's pointer alone is there."""
    for name, path in models.items():
        if pictures.is_pointer(path.read_bytes()):
            raise Undrawn(
                f"the model `{name}` is kept in a large-file store, and this clone holds its "
                f"pointer alone: run `git lfs pull`, then run this again"
            )
    return models


def _handed(
    handover: Mapping[str, Any],
    key: str,
    variant: Mapping[str, Any],
    models: Mapping[str, Path],
    finish: Finish,
) -> dict[str, Any]:
    """What the page's drawing is handed for one variant:

    - `width`, `height`: the picture's pixels, its overhang included;
    - `frame`: the width and the height of the image on the page, in px, and `overhang`, how far
      the picture runs past each side of it;
    - `title`: None, or the title it draws, its `text`, its `lines` and its `letters`
      (`title_letters.Title.handed`);
    - `colours`: each role the image names -> its colour, as CSS writes one;
    - `models`: each model's name -> the name the page asks for it by;
    - `samples`: how many times light is followed through each pixel, and `quality`, the JPEG's.
    """
    return {
        **finish.pixels(variant["pixels"]),
        "frame": variant["frame"],
        "overhang": variant["overhang"],
        "title": variant.get("title"),
        "colours": {
            role: css(handover["tokens"][role]["values"][key]) for role in handover["inputs"]
        },
        "models": {name: runtime.model_name(place) for place, name in enumerate(models)},
        "samples": finish.samples,
        "quality": QUALITY,
    }
