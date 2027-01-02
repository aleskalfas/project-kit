"""Write a pin of three.js, which draws the 3D scenes of visual work, for a maintainer to ship
(visual-communication DEC-099 point 2).

    uv run python scripts/visual_three_pin.py <pin> three@0.187.0 three-gpu-pathtracer@0.0.31 ...

It fetches each package from npm's registry, works out which files drawing may load, and writes
the pin's data, `<pin>.json`, beside those the capability ships: of each package its version, its
licence and its archive's hash, and each file's hash. The files are those the capability's page
names (`runtime.IMPORTS`), the folders of three.js's own add-ons a scene may use (`ADDONS`), and
every file any of them imports. It runs none of them.

A pin once shipped never changes: a newer set takes a new name, and `three_pins.NEWEST` names it
only once `tests/test_visual_communication_made_scene_browser.py` draws with it.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import posixpath
import re
import sys
from collections.abc import Mapping
from pathlib import Path

SCRIPTS = Path(__file__).parents[1] / ".pkit/capabilities/visual-communication/scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))  # noqa: TID251  # the capability's scripts are no installed package

three_pins = importlib.import_module("_lib.three_pins")
runtime = importlib.import_module("_lib.made_scene.runtime")

#: The add-ons of three.js a scene may use, by folder, and the files the capability's page loads.
ADDONS = ("geometries", "utils", "math", "curves", "modifiers")
LOADED = (
    "loaders/GLTFLoader.js",
    "exporters/GLTFExporter.js",
    "libs/meshopt_decoder.module.js",
)

#: The files kept beside what is imported: the denoiser's weights, and each package's licence.
WEIGHTS = {"oidn-weights": ("rt_hdr_alb_nrm.tza",)}
LICENCES = ("LICENSE", "LICENSE.txt")

#: What a file of JavaScript imports, and a worker it starts.
IMPORTS = re.compile(
    r"""(?:^|[;\s}])(?:import|export)\s*(?:[^'"`;()]*?\sfrom\s*)?['"]([^'"\n]+)['"]"""
    r"""|import\(\s*['"]([^'"\n]+)['"]|new URL\(\s*['"]([^'"\n]+)['"]"""
)


def main(name: str, *packages: str) -> int:
    held: dict[str, dict[str, bytes]] = {}
    integrity: dict[str, str] = {}
    for package in packages:
        called, _, version = package.partition("@")
        address = f"{three_pins.REGISTRY}/{called}/-/{called}-{version}.tgz"
        integrity[called] = three_pins.integrity_of(three_pins.get(address))
        held[called] = three_pins.unpacked(address, integrity[called])
    every = {
        f"{called}/{path}": data for called, files in held.items() for path, data in files.items()
    }
    kept = reached(every)
    written = []
    for called, files in held.items():
        about = json.loads(files["package.json"])
        mine = sorted(
            path
            for path in files
            if f"{called}/{path}" in kept or path in (*LICENCES, *WEIGHTS.get(called, ()))
        )
        written.append(
            {
                "name": called,
                "version": about["version"],
                "licence": about["license"],
                "integrity": integrity[called],
                "files": {path: hashlib.sha256(files[path]).hexdigest() for path in mine},
            }
        )
    target = three_pins.SHIPPED / f"{name}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps({"packages": written}, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {target}: {sum(len(each['files']) for each in written)} files")
    return 0


def reached(every: Mapping[str, bytes]) -> set[str]:
    """Each file drawing may load, by its package's name and its path there."""
    addons = f"{runtime.ADDONS}"
    todo = [path for path in runtime.IMPORTS.values() if not path.endswith("/")]
    todo += [f"{addons}{path}" for path in LOADED]
    todo += [
        path
        for path in every
        if path.endswith(".js")
        and path.startswith(tuple(f"{addons}{folder}/" for folder in ADDONS))
        and "/" not in path[len(addons) :].partition("/")[2]
    ]
    found: set[str] = set()
    while todo:
        path = todo.pop()
        if path in found or path not in every:
            continue
        found.add(path)
        for groups in IMPORTS.findall(every[path].decode("utf-8", "replace")):
            named = resolved(next(group for group in groups if group), path)
            if named is not None:
                todo.append(named)
    return found


def resolved(named: str, by: str) -> str | None:
    """The file an import of `named` in the file `by` reads; None for one outside the set."""
    if named in runtime.IMPORTS:
        return runtime.IMPORTS[named]
    for prefix, path in runtime.IMPORTS.items():
        if prefix.endswith("/") and named.startswith(prefix):
            return path + named[len(prefix) :]
    return (
        posixpath.normpath(posixpath.join(posixpath.dirname(by), named))
        if named[0] == "."
        else None
    )


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
