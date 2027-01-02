#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "ruamel.yaml==0.19.1",
#   "uharfbuzz==0.57.0",
#   "fonttools==4.68.0",
#   "uniseg==0.10.1",
# ]
# ///
"""visual-communication capability — fetch-three: fetch the pinned files of three.js that draw a 3D
scene, into the clone (DEC-099 point 2).

A *pin* is a set of files known to draw together: three.js, the path tracer, its denoiser and the
denoiser's weights, each of one version. The capability ships each pin as a list, with each file's
hash, and no copy of the files. A 3D scene's file names its pin by the line
`export const pin = "three-187";`.

With no pin named, the command fetches each pin a 3D scene of the project names, and the newest,
which a new one takes. It reads npm's registry and no other host, checks each archive against its
pin before it reads anything in it, and keeps only the pin's files, in the capability's local
folder `three/<pin>/`, which is never committed. A file already there as its pin has it is left.
Drawing itself fetches nothing, and stops where a file is missing.

Usage:
  pkit visual fetch-three [<pin>...]

Exit codes:
  0  fetched, or every file was there already
  1  no such pin, or the registry gave no answer or another archive than the pinned one: nothing of
     that pin is written
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))

from _lib import framing, location, made_scenes, pictures, three_pins
from _lib.root import project_root


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="pkit visual fetch-three",
        description="Fetch the pinned files of three.js that draw a 3D scene, into the clone.",
        epilog="Such as: pkit visual fetch-three",
    )
    parser.add_argument(
        "pins",
        nargs="*",
        metavar="<pin>",
        help="a pin to fetch; without one, each the project's 3D scenes name, and the newest",
    )
    args = parser.parse_args()
    root = project_root()
    try:
        for name in args.pins or sorted({*_named(root), three_pins.NEWEST}):
            _fetch(root, name)
    except (three_pins.Unfetched, location.LocationRefused, location.GitFailed, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


def _fetch(root: Path, name: str) -> None:
    if name not in three_pins.names():
        shipped = ", ".join(three_pins.names())
        raise three_pins.Unfetched(f"the capability ships no pin `{name}`: it ships {shipped}")
    pin = three_pins.pin(name)
    written = three_pins.fetch(root, pin)
    at = three_pins.folder(root, name).relative_to(root).as_posix()
    print(f"{name}: {f'fetched {written} files into' if written else 'every file lies in'} {at}/")
    for package in pin.packages:
        print(f"  {package.name} {package.version}, {package.licence}")


def _named(root: Path) -> set[str]:
    """Each pin a 3D scene of the project's pieces names, of those the capability ships."""
    where = location.for_reading(root)
    if where is None:
        return set()
    held = location.listed(root, f"{where.path}/{framing.PIECES}")
    scenes = [
        root / path
        for path in held
        if made_scenes.names_scene(path) and path.split("/")[-2] == pictures.FOLDER
    ]
    named = {three_pins.named_by(path.read_text("utf-8", "replace")) for path in scenes}
    return {name for name in named if name in three_pins.names()}


if __name__ == "__main__":
    sys.exit(main())
