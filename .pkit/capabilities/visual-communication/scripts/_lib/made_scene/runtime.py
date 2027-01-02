"""What the browser is served to draw a 3D scene or to save a model: the capability's own page, the
pinned files of three.js, and the files the caller names (visual-communication DEC-099 point 2)."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path

from _lib import three_pins
from _lib.shut_browser import PAGE, Served

#: Where the pinned files lie under the page's origin, and three.js's add-ons among them.
THREE = "three/"
ADDONS = "three/examples/jsm/"

#: The names the code imports by, each the file it reads, by its package's name and its path there.
IMPORTS: Mapping[str, str] = {
    "three": "three/build/three.webgpu.js",
    "three/webgpu": "three/build/three.webgpu.js",
    "three/tsl": "three/build/three.tsl.js",
    "three/addons/": ADDONS,
    "three/examples/jsm/": ADDONS,
    "three-mesh-bvh": "three-mesh-bvh/src/index.js",
    "three-mesh-bvh/webgpu": "three-mesh-bvh/src/webgpu/index.js",
    "three-mesh-bvh/worker": "three-mesh-bvh/src/workers/index.js",
    "three-gpu-pathtracer/webgpu": "three-gpu-pathtracer/src/webgpu/index.js",
    "oidn-webgpu": "oidn-webgpu/dist/oidn.js",
}

#: The capability's own modules, beside this one.
_OWN = ("page.js", "draw.js", "save.js", "objects.js", "materials.js", "settings.js")

#: The names the page knows the caller's code and its models by.
CODE = "code.js"
MODELS = "models/"

#: A wait for the page's module, or for what stopped it.
READY = """() => new Promise((done, failed) => {
  const look = () => {
    if (window.pkit?.failed) failed(new Error(window.pkit.failed));
    else if (window.pkit?.ready) done(true);
    else setTimeout(look, 20);
  };
  look();
})"""


def served(root: Path, held: three_pins.Pin, code: bytes, models: Mapping[str, Path]) -> Served:
    """What the page is served: the code `code`, each model of `models` by the name `model_name`
    gives its place, and the files of the pin `held` as the clone keeps them."""
    here = Path(__file__).parent
    at = three_pins.folder(root, held.name)
    files: dict[str, bytes | Path] = {PAGE: _page().encode("utf-8"), CODE: code}
    files.update({name: here / name for name in _OWN})
    files.update({f"{THREE}{name}": at / name for name in held.files()})
    files.update({model_name(place): path for place, path in enumerate(models.values())})
    return Served(files)


def model_name(place: int) -> str:
    """The name the page asks for the caller's model at `place` by."""
    return f"{MODELS}{place}.glb"


def _page() -> str:
    imports = {name: f"/{THREE}{path}" for name, path in IMPORTS.items()}
    return (
        "<!DOCTYPE html><meta charset=utf-8><title>A 3D scene</title>"
        f'<script type="importmap">{json.dumps({"imports": imports})}</script>'
        '<script type="module" src="/page.js"></script>'
    )
