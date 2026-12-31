"""A program that references others, read through their sources
([software-engineering-javascript:DEC-001-javascript-typescript-floor] points 2 and 5).

TypeScript's checker reads what a program imports from a program it references through the
declarations that one builds. The check builds nothing, so an import across a reference reads
nothing and finds only `TS6305`, at the head and at the base alike; and declarations built
before the change would be read as they were. So such a program is checked through a
configuration of the check's own (`configuration`), which extends the program's and names no
`references`, since a configuration that extends another does not take its references. The
checker then reads the referenced programs' sources, as an editor does.

- **Where it lies:** in a folder the caller gives and removes, outside the tree under check,
  so nothing is written there. The checker looks for type packages from the configuration's
  folder up, so the folder mirrors the program's path: each folder of the mirror holds a link
  to the `node_modules` the same folder above the program holds.
- **Its root folder** is the file system's, since the referenced programs' sources lie
  outside the program's own, where only their declarations would. Nothing is written, so the
  root folder bounds nothing else.
- **What it takes in:** what the program takes in. Where neither it nor a configuration it
  extends names `files` or `include`, it names the program's folder whole, as TypeScript does
  by default, less the program's `outDir` where none names `exclude`.
"""

from __future__ import annotations

import json
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from _lib import programs

_MODULES = "node_modules"


def configuration(program: Path, scratch: Path) -> Path:
    """Write in `scratch` the configuration that checks the program at `program`, an absolute
    path, through the sources of the programs it references, and give its path."""
    folder = program.parent
    mirror = scratch / folder.relative_to(folder.anchor)
    mirror.mkdir(parents=True)
    for above in (folder, *folder.parents):
        installed = above / _MODULES
        if installed.is_dir():
            os.symlink(installed, scratch / above.relative_to(above.anchor) / _MODULES)
    written = mirror / programs.PROGRAM
    written.write_text(json.dumps(_text(program)), encoding="utf-8")
    return written


def _text(program: Path) -> dict[str, Any]:
    """The configuration's text (module docstring)."""
    text: dict[str, Any] = {
        "extends": str(program),
        "compilerOptions": {"rootDir": program.anchor},
    }
    read = [programs.read(c) for c in programs.chain(program)]
    if any("files" in r or "include" in r for r in read):
        return text
    text["include"] = [str(program.parent / "**" / "*")]
    if not any("exclude" in r for r in read):
        built = _out_dir(program)
        if built is not None:
            text["exclude"] = [str(built)]
    return text


def _out_dir(program: Path) -> Path | None:
    """The `outDir` the program builds into, from the last configuration that names it."""
    built = None
    for read_in in programs.chain(program):
        options = programs.read(read_in).get("compilerOptions")
        named = options.get("outDir") if isinstance(options, Mapping) else None
        if isinstance(named, str):
            built = read_in.parent / named
    return built
