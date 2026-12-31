"""The producer of drawings: Chrome makes a picture of a drawing's SVG file for each set of
colours, on a clear ground (visual-communication DEC-097 point 4).

The file is handed to the browser as an image's data, which a browser draws with no script, no
request and no reader's input, and without the graphics card, which changes the bytes
(`chromium.FLAGS`). Each variant takes the file with its colours bound to the variant's
(`svg_drawings.recoloured`), drawn at the variant's pixels, so its filters are drawn at that
size too, never scaled. The whole picture is then read once for its transparency: solid, it is
kept as a JPEG, and otherwise as a PNG.
"""

from __future__ import annotations

import base64
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from _lib import chromium, svg_drawings
from _lib.canvas import colour_text

#: The producer's word for the file it reads, and for the program that draws.
FILE = "drawing"
PROGRAM = "chrome"

#: How long one picture may take, in seconds: a cover of 6000 pixels took 23 s.
DRAW_SECONDS = 180.0

#: How closely a JPEG keeps the picture, from 0 to 1.
QUALITY = 0.92

#: The page the pictures are drawn in, which holds nothing.
_PAGE = "<!DOCTYPE html><meta charset=utf-8><title>A drawing</title>"

#: An SVG file, as base64, drawn on a clear ground: whether every pixel is solid, and the
#: picture as base64.
_DRAW = """async (svg, width, height, quality) => {
  const image = new Image(width, height);
  image.src = `data:image/svg+xml;base64,${svg}`;
  await image.decode();
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const ink = canvas.getContext("2d", { willReadFrequently: true });
  ink.drawImage(image, 0, 0, width, height);
  const held = ink.getImageData(0, 0, width, height).data;
  let solid = true;
  for (let at = 3; solid && at < held.length; at += 4) solid = held[at] === 255;
  const kind = solid ? "image/jpeg" : "image/png";
  const blob = await new Promise((done) => canvas.toBlob(done, kind, quality));
  const reader = new FileReader();
  await new Promise((done, failed) => {
    reader.onload = done;
    reader.onerror = () => failed(reader.error);
    reader.readAsDataURL(blob);
  });
  return { solid, data: reader.result.slice(reader.result.indexOf(",") + 1) };
}"""


class Undrawn(Exception):
    """A drawing the browser did not draw as the producer keeps one."""


def produce(handover: Mapping[str, Any], out_dir: Path) -> dict[str, Any]:
    """Writes each variant's picture, `<variant key>.jpg` or `.png`. Raises chromium.Stopped
    where the browser does not draw it."""
    data = Path(handover["files"][FILE]).read_bytes()
    drawing = svg_drawings.read(data)
    with drawing_in(Path(handover["programs"][PROGRAM]), out_dir.parent) as (started, version):
        for key, variant in handover["variants"].items():
            colours = {
                name: css(handover["tokens"][path]["values"][key])
                for name, path in handover["inputs"].items()
            }
            pixels = variant["pixels"]
            svg = svg_drawings.recoloured(data, drawing, colours)
            solid, picture = draw(started, svg, pixels["width"], pixels["height"])
            (out_dir / f"{key}.{'jpg' if solid else 'png'}").write_bytes(picture)
    return {"points": {}, "programs": {PROGRAM: version}}


@contextmanager
def drawing_in(program: Path, folder: Path) -> Iterator[tuple[chromium.Started, str]]:
    """The browser `program`, open on an empty page for as long as the block runs, with its
    version. Its throwaway folder lies under `folder`."""
    with chromium.running(program, folder, 800, 1) as started:
        product = started.call("Browser.getVersion", within=chromium.START_SECONDS)["product"]
        started.open_tab()
        page = started.place / "drawing.html"
        page.write_text(_PAGE, encoding="utf-8")
        started.open(page.resolve().as_uri())
        yield started, product


def draw(started: chromium.Started, svg: bytes, width: int, height: int) -> tuple[bool, bytes]:
    """Whether the picture of the SVG file `svg` at `width` by `height` pixels is solid, and the
    picture: a JPEG where it is, else a PNG."""
    held = base64.b64encode(svg).decode("ascii")
    drawn = started.ask(_DRAW, held, width, height, QUALITY, within=DRAW_SECONDS)
    if started.refused:
        raise Undrawn(f"the drawing asked for {', '.join(started.refused)}, which was refused")
    return drawn["solid"], base64.b64decode(drawn["data"])


def css(colour: Mapping[str, Any]) -> str:
    """A colour in its canonical form as a drawing's rule writes one."""
    text, alpha = colour_text(colour)
    return text if alpha >= 1 else f"{text}{int(alpha * 255 + 0.5):02x}"
