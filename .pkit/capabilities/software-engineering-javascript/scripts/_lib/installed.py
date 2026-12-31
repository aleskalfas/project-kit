"""The programs of Biome and of TypeScript's checker in the project's installed packages, and
how to install them where they are not there
([software-engineering-javascript:DEC-001-javascript-typescript-floor] points 5 and 6).

Each program is the native one the package for this machine holds, so checking needs no Node.
It is looked for from the folder of a file's settings up to the root of the tree the check
runs in, never in a copy of a commit. One that lies outside a `node_modules` folder once its
links are followed, or that git tracks, is a file of the project's own, and is not run: no
commit supplies its own checker.
"""

from __future__ import annotations

import os
import platform
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from _lib import tools

_MODULES = "node_modules"


@dataclass(frozen=True)
class Tool:
    """A tool's package, at the version the bundle was built and tested with, which the
    README names too, and how its program for this machine is found from the package's
    folder."""

    package: str
    version: str
    native: Callable[[Path], Path | None]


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


def _system() -> str:
    return {"darwin": "darwin", "win32": "win32"}.get(sys.platform, "linux")


def _chip() -> str:
    return "arm64" if platform.machine().lower() in ("arm64", "aarch64") else "x64"


def _executable(name: str) -> str:
    return f"{name}.exe" if os.name == "nt" else name


def _beside(package: Path, *inside: str) -> Path | None:
    """The executable file `inside` names, in the folder of packages beside `package` or in
    the one inside it, the nearest first."""
    for modules in (package / _MODULES, *(p for p in package.parents if p.name == _MODULES)):
        found = modules.joinpath(*inside)
        if found.is_file() and os.access(found, os.X_OK):
            return found.resolve()
    return None


def _biome_native(package: Path) -> Path | None:
    """Biome's program for this machine, from the package that fits it, the musl one where
    the system's C library is."""
    name = f"cli-{_system()}-{_chip()}"
    machines = (name,)
    if _system() == "linux":
        musl = f"{name}-musl"
        machines = (name, musl) if platform.libc_ver()[0] == "glibc" else (musl, name)
    for machine in machines:
        found = _beside(package, "@biomejs", machine, _executable("biome"))
        if found is not None:
            return found
    return None


def _checker_native(package: Path) -> Path | None:
    """TypeScript's checker for this machine, which TypeScript 7 ships as a program of its
    own in the package for the machine; an earlier TypeScript has none."""
    machine = f"typescript-{_system()}-{_chip()}"
    return _beside(package, "@typescript", machine, "lib", _executable("tsc"))


BIOME = Tool("@biomejs/biome", "2.6.11", _biome_native)
TYPESCRIPT = Tool("typescript", "7.1.2", _checker_native)


def program(root: Path, folder: str, tool: Tool = BIOME) -> Path | None:
    """`tool`'s program for the settings in `folder` of the tree at `root`, or None."""
    for above in _upward(folder):
        package = root / above / _MODULES / tool.package
        if package.is_dir():
            found = tool.native(package.resolve())
            return found if found is not None and _is_installed(found, root) else None
    return None


def missing(tree: Path, folder: str, tool: Tool = BIOME, root: Path | None = None) -> str:
    """How to install `tool` for the settings in `folder`: what the lock already names, or a
    new package at the bundle's version. Where the tree the check runs in, `root`, holds the
    package with no program for this machine, as an earlier TypeScript has none, the package
    at the bundle's version."""
    held = root is not None and any(
        (root / above / _MODULES / tool.package).is_dir() for above in _upward(folder)
    )
    for above in _upward(folder):
        for manager in _MANAGERS:
            for name in manager.locks:
                lock = tree / above / name
                if not lock.is_file():
                    continue
                if held:
                    return _add(manager, above, tool, _NO_PROGRAM)
                if _names(lock, tool.package):
                    why = f"{name} names it, and this checkout's {_MODULES} does not hold it"
                    return f"{why}: run `{manager.install}` {_in(above)}"
                return _add(manager, above, tool)
    return _add(_NPM, folder, tool, _NO_PROGRAM if held else _NOT_NAMED)


def _names(lock: Path, package: str) -> bool:
    """Whether the lock names `package` as a package of its own, not only as the start of
    another's name, such as `typescript` in `typescript-eslint`."""
    data = lock.read_bytes()
    return any(f"{package}{end}".encode() in data for end in ('"', "@", ":", "'"))


#: Why a tool is added, where the project does not name it, and where the version it installed
#: has no program for this machine.
_NOT_NAMED = "the project does not name it"
_NO_PROGRAM = "the version installed has no program of its own for this machine"


def _add(manager: Manager, folder: str, tool: Tool, why: str = _NOT_NAMED) -> str:
    return (
        f"{why}: run `{manager.add} {tool.package}@{tool.version}` "
        f"{_in(folder)}, and commit package.json and the lock"
    )


def _in(folder: str) -> str:
    return f"in {folder}/" if folder else "at the repository's root"


def _upward(folder: str) -> Iterator[str]:
    """`folder` and each folder above it, the tree's root last, as ``""``."""
    here = PurePosixPath(folder)
    for part in (here, *here.parents):
        yield "" if part.as_posix() == "." else part.as_posix()


def _is_installed(found: Path, root: Path) -> bool:
    if _MODULES not in found.parts:
        return False
    try:
        inside = found.relative_to(root.resolve())
    except ValueError:
        return True
    asked = ["git", "ls-files", "--error-unmatch", "--", inside.as_posix()]
    return tools.run(asked, root).returncode != 0
