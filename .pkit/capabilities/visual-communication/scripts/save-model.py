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
"""visual-communication capability — save-model: save a 3D model made in three.js as one file, which
any piece's 3D scene shows (DEC-101 point 3).

The source is a file of three.js code whose default function gives the model, an object of
three.js, and which names its pin, `export const pin = "three-187";`, as a 3D scene's does. The
command runs it in Chrome, shut off from the network as a 3D scene is, and writes the model as a
`.glb`, uncompressed, with its pictures inside.

It writes only in the asset folder named `shared`, which the configuration names under `assets:`,
or `assets/` in the location where it names none. It writes over no file unless `--replace` says so.
Such a file holds groups and meshes, with three.js's standard, physical and unlit materials, and not
all they can set. What a material makes in code, by a node, has no place in it. The command names
each object and each material that lost something, with what it lost. So you give it a plain value
or a picture, or let the 3D scene give it a brand's role. It refuses a model that holds any other
object, such as a line, a sprite or a light, naming each.

Usage:
  pkit visual save-model <source.js> shared/<path>.glb [--replace] [--location <path>]

Exit codes:
  0  saved
  1  refused, with nothing written: the name, a file already there, or a model the code does not
     give, a file would not hold or drawing could not read. Or the browser stopped
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_HERE = Path(__file__).parent
sys.path.insert(0, str(_HERE))

from _lib import browser_choice, browser_stop, chromium, files, location, saved_models
from _lib import pipeline as pl
from _lib.root import project_root


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="pkit visual save-model",
        description="Save a 3D model made in three.js as one file any 3D scene shows.",
        epilog="Such as: pkit visual save-model lighthouse.js shared/lighthouse/lighthouse.glb",
    )
    parser.add_argument("source", type=Path, help="the file of three.js code that makes the model")
    parser.add_argument("name", help="the model's name, as `shared/lighthouse/lighthouse.glb`")
    parser.add_argument(
        "--replace", action="store_true", help="write over the model already of that name"
    )
    parser.add_argument(
        "--location",
        help="the location to record, where the configuration records none yet",
    )
    args = parser.parse_args()
    root = project_root()
    try:
        where = location.for_writing(root, args.location)
        target = saved_models.target(root, where.path, args.name, replace=args.replace)
        browser = chromium.find(browser_choice.browser_named(root))
        model = saved_models.made(root, browser, args.source)
        change = files.Change(root)
        said = location.record(change, where)
        change.write(target, model.data)
        change.commit()
    except chromium.Stopped as stop:
        browser_stop.say(stop, "the model")
        return 1
    except (
        saved_models.Refused,
        location.LocationRefused,
        location.GitFailed,
        files.WriteFailed,
        pl.Refused,
    ) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    if said is not None:
        print(said)
    print(f"saved {target.relative_to(root).as_posix()}, {len(model.data)} bytes")
    for each in model.lost:
        print(f"lost: {each.thing}: the file does not hold {', '.join(each.parts)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
