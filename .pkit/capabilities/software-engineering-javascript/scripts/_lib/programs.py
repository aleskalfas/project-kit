"""The programs TypeScript's checker reads in the tree under check, and the configurations
each extends ([software-engineering-javascript:DEC-001-javascript-typescript-floor] points 4
and 5).

- **A program** is each `tsconfig.json` of the tree, and each configuration one of them names
  among its `references`, as a configuration that only gathers others does. A
  `tsconfig.*.json` that nobody references is a configuration others extend, not a program.
- **Where they are found:** in a checkout of the repository, among the files git tracks there
  and the untracked files it does not ignore; in a copy of a commit, which holds only the
  commit's files, among all of them. Never in a folder of installed packages, nor in the agent
  workspace, where the floor's check keeps its copies of commits whether or not git ignores
  it.
- **The configurations a program reads** (`chain`): those its `extends` names, each before
  the one that extends it, as TypeScript reads them: a path from the configuration's own
  folder, `.json` added where the file has none, or a package's, found in the folders of
  installed packages from that folder up.
"""

from __future__ import annotations

import os
from collections.abc import Iterator, Mapping
from pathlib import Path, PurePosixPath
from typing import Any

from _lib import jsonc, tools

#: The name of a program's configuration.
PROGRAM = "tsconfig.json"

_MODULES = "node_modules"

#: The folders that never hold a program of the project's own: git's, those of installed
#: packages, and the agent workspace.
_SKIPPED = (".git", _MODULES, ".agent-workspace")


def find(tree: Path, checkouts: list[str]) -> list[str]:
    """Each program's configuration in `tree`, relative to it, in order (module docstring)."""
    found = {
        f
        for f in _files(tree, checkouts)
        if PurePosixPath(f).name == PROGRAM and (tree / f).is_file()
    }
    waiting = sorted(found)
    while waiting:
        for named in references(tree, waiting.pop()):
            if named not in found:
                found.add(named)
                waiting.append(named)
    return sorted(found)


def read(configuration: Path) -> Mapping[str, Any]:
    """What a configuration's own text holds, or nothing where it cannot be read, which
    TypeScript itself then reports."""
    try:
        return jsonc.read(configuration)
    except (OSError, ValueError):
        return {}


def chain(configuration: Path) -> list[Path]:
    """The configurations `configuration` reads, each it extends before it, itself last, each
    once; one that cannot be found is left out, which TypeScript reports."""
    read_in: list[Path] = []
    _follow(configuration.resolve(), read_in, set())
    return read_in


def _follow(configuration: Path, read_in: list[Path], seen: set[Path]) -> None:
    if configuration in seen or not configuration.is_file():
        return
    seen.add(configuration)
    for named in _listed(read(configuration).get("extends")):
        if isinstance(named, str):
            base = _extended(configuration.parent, named)
            if base is not None:
                _follow(base.resolve(), read_in, seen)
    read_in.append(configuration)


def _extended(folder: Path, named: str) -> Path | None:
    """The file an `extends` of a configuration in `folder` names, or None."""
    if named.startswith(("./", "../")) or os.path.isabs(named):
        path = folder / named
        return path if path.is_file() else _with_suffix(path)
    for above in (folder, *folder.parents):
        package = above / _MODULES / named
        for candidate in (package, _with_suffix(package), package / PROGRAM):
            if candidate is not None and candidate.is_file():
                return candidate
    return None


def _with_suffix(path: Path) -> Path | None:
    with_json = path.with_name(path.name + ".json")
    return with_json if path.suffix != ".json" and with_json.is_file() else None


def names_references(configuration: Path) -> bool:
    """Whether the program at `configuration` names any reference, wherever it leads."""
    return bool(_listed(read(configuration).get("references")))


def references(tree: Path, configuration: str) -> Iterator[str]:
    """The configurations the program at `configuration` references, that lie in `tree`."""
    folder = (tree / configuration).parent
    for reference in _listed(read(tree / configuration).get("references")):
        named = reference.get("path") if isinstance(reference, Mapping) else None
        if not isinstance(named, str):
            continue
        path = folder / named
        path = path / PROGRAM if path.is_dir() else path
        try:
            inside = path.resolve().relative_to(tree.resolve()).as_posix()
        except ValueError:
            continue
        if path.is_file() and _MODULES not in PurePosixPath(inside).parts:
            yield inside


def _files(tree: Path, checkouts: list[str]) -> list[str]:
    """The files of `tree` a program may lie among (module docstring)."""
    if tree.resolve() in {Path(c).resolve() for c in checkouts}:
        listed = [*_listed_by_git(tree, "--cached"), *_listed_by_git(tree, "--others")]
        return [f for f in listed if not set(PurePosixPath(f).parts) & set(_SKIPPED)]
    found: list[str] = []
    for folder, folders, names in os.walk(tree):
        here = Path(folder).relative_to(tree)
        folders[:] = [f for f in folders if f not in _SKIPPED]
        found.extend((here / name).as_posix() for name in names)
    return found


def _listed_by_git(tree: Path, which: str) -> list[str]:
    proc = tools.run(["git", "ls-files", "-z", "--exclude-standard", which], tree)
    if proc.returncode != 0:
        raise tools.NoAnswer(f"`git ls-files` gave no answer in {tree}: {proc.stderr.strip()}")
    return [f for f in proc.stdout.split("\0") if f]


def _listed(value: Any) -> list[Any]:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]
