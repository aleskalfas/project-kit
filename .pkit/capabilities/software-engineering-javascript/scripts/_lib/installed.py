"""Biome's program in the project's installed packages, and how to install it where it is not
there ([software-engineering-javascript:DEC-001-javascript-typescript-floor] points 5 and 6).

The program is the native one the package for this machine holds, so checking needs no Node.
It is looked for from the folder of a file's settings up to the root of the tree the check
runs in, never in a copy of a commit. One that lies outside a `node_modules` folder once its
links are followed, or that git tracks, is a file of the project's own, and is not run: no
commit supplies its own checker.
"""

from __future__ import annotations

import os
import platform
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from _lib import tools

#: The version the bundle was built and tested with, which the README names too.
VERSION = "2.6.11"

PACKAGE = "@biomejs/biome"
_MODULES = "node_modules"


@dataclass(frozen=True)
class Manager:
    """A package manager: its lock, how it installs what the lock names, and how it adds a
    package at one version, each running no package's script."""

    locks: tuple[str, ...]
    install: str
    add: str


_NPM = Manager(
    ("package-lock.json", "npm-shrinkwrap.json"),
    "npm ci --ignore-scripts",
    "npm install --save-dev --save-exact --ignore-scripts",
)
_MANAGERS = (
    _NPM,
    Manager(
        ("pnpm-lock.yaml",),
        "pnpm install --frozen-lockfile --ignore-scripts",
        "pnpm add --save-dev --save-exact --ignore-scripts",
    ),
    Manager(
        ("yarn.lock",),
        "YARN_ENABLE_SCRIPTS=false YARN_NODE_LINKER=node-modules yarn install --immutable",
        "YARN_ENABLE_SCRIPTS=false YARN_NODE_LINKER=node-modules yarn add --dev --exact",
    ),
    Manager(
        ("bun.lock", "bun.lockb"),
        "bun install --frozen-lockfile --ignore-scripts",
        "bun add --dev --exact --ignore-scripts",
    ),
)


def program(root: Path, folder: str) -> Path | None:
    """Biome's program for the settings in `folder` of the tree at `root`, or None."""
    for above in _upward(folder):
        package = root / above / _MODULES / PACKAGE
        if package.is_dir():
            found = _native(package.resolve())
            return found if found is not None and _is_installed(found, root) else None
    return None


def missing(tree: Path, folder: str) -> str:
    """How to install Biome for the settings in `folder`: what the lock already names, or a
    new package at the bundle's version."""
    for above in _upward(folder):
        for manager in _MANAGERS:
            for name in manager.locks:
                lock = tree / above / name
                if lock.is_file():
                    if PACKAGE.encode() in lock.read_bytes():
                        why = f"{name} names it, and this checkout's {_MODULES} does not hold it"
                        return f"{why}: run `{manager.install}` {_in(above)}"
                    return _add(manager, above)
    return _add(_NPM, folder)


def _add(manager: Manager, folder: str) -> str:
    return (
        f"the project does not name it: run `{manager.add} {PACKAGE}@{VERSION}` {_in(folder)}, "
        f"and commit package.json and the lock"
    )


def _in(folder: str) -> str:
    return f"in {folder}/" if folder else "at the repository's root"


def _upward(folder: str) -> Iterator[str]:
    """`folder` and each folder above it, the tree's root last, as ``""``."""
    here = PurePosixPath(folder)
    for part in (here, *here.parents):
        yield "" if part.as_posix() == "." else part.as_posix()


def _native(package: Path) -> Path | None:
    """The program for this machine, from the package beside Biome's or inside it."""
    name = "biome.exe" if os.name == "nt" else "biome"
    for modules in (package / _MODULES, *(p for p in package.parents if p.name == _MODULES)):
        for machine in _machine_packages():
            found = modules / "@biomejs" / machine / name
            if found.is_file() and os.access(found, os.X_OK):
                return found.resolve()
    return None


def _machine_packages() -> tuple[str, ...]:
    """The names of the packages that may hold this machine's program, the fitting first."""
    system = {"darwin": "darwin", "win32": "win32"}.get(sys.platform, "linux")
    chip = "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "x64"
    name = f"cli-{system}-{chip}"
    if system != "linux":
        return (name,)
    musl = f"{name}-musl"
    return (name, musl) if platform.libc_ver()[0] == "glibc" else (musl, name)


def _is_installed(found: Path, root: Path) -> bool:
    if _MODULES not in found.parts:
        return False
    try:
        inside = found.relative_to(root.resolve())
    except ValueError:
        return True
    asked = ["git", "ls-files", "--error-unmatch", "--", inside.as_posix()]
    return tools.run(asked, root).returncode != 0
