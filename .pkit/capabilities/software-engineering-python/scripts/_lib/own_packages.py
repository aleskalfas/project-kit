"""The command's interpreter: whether a file takes a package from the project's own repository,
as the lock beside it holds it ([software-engineering:DEC-016-technology-choices] point 1). A
lock the change leaves behind still holds the package as the project's own once a file takes it
from elsewhere, so the file's own words decide.
"""

from __future__ import annotations

import posixpath
from collections.abc import Collection, Iterable, Iterator, Mapping
from typing import Any

from _lib import (
    declared,
    requirements,
    tables,
    uv_project,
    uv_settings,
    uv_sources,
    uv_workspace,
)
from _lib.declared import PROJECT, Declared
from _lib.locks import Lock
from _lib.names import normal, required
from _lib.uv_project import Project, Where

_Documents = Mapping[str, Mapping[str, Any]]

#: A requirement as written, with the extra or the group it stands in.
_Asked = tuple[str, Where | None]


def is_own(d: Declared, file: str, locks: Collection[Lock], documents: _Documents) -> bool:
    """Whether `file`, which declares the package, takes it from the folder where each of
    `locks` that holds it as the project's own has it. Where that cannot be told, it does not."""
    holding = [lock for lock in locks if d.package in lock.own]
    try:
        return bool(holding) and all(_takes(d, file, lock, documents) for lock in holding)
    except ValueError:
        return False


def _takes(d: Declared, file: str, lock: Lock, documents: _Documents) -> bool:
    folder, tool = lock.own[d.package], posixpath.basename(lock.path)
    if d.keyed:
        return _by_poetry(d.package, file, documents[file], folder)
    if tool == "uv.lock":
        return _by_uv(d, file, lock, documents)
    if tool == "pdm.lock" and _overridden_by_pdm(d.package, documents[file]):
        return False
    address = requirements.read(d.requirement).address
    if address is not None:
        path = uv_sources.on_disk(address)
        return path is not None and _is_at(posixpath.join(lock.folder, path), folder)
    # PDM takes a package given by its name alone from an index.
    return tool == "poetry.lock" and _by_poetry(d.package, file, documents[file], folder)


def _is_at(place: str, folder: str) -> bool:
    return posixpath.normpath(place) == folder


def _by_uv(d: Declared, file: str, lock: Lock, documents: _Documents) -> bool:
    """Whether each requirement of the file for the package, and each override of it in force,
    takes it from its folder, as each release of uv reads the workspaces."""
    is_script = posixpath.basename(file) != PROJECT
    at = file if is_script else posixpath.join(lock.folder, PROJECT)
    root = Project(posixpath.dirname(at), documents.get(at, {}), [])
    asked = _named(d.package, _asked_by(file, documents[file]))
    if d.requirement not in (text for text, _ in asked):
        return False  # It stands in a table uv does not read.
    overrides = ((text, None) for text in tables.items(root.uv, "override-dependencies"))
    judged = [(givers, asked) for givers in uv_workspace.givers_as_read(documents, file)]
    judged.append(([root], _named(d.package, overrides)))
    return all(
        uv_sources.said_by(givers, root.uv, lock).give_own_folder(text, where)
        for givers, named in judged
        for text, where in named
    )


def _asked_by(file: str, document: Mapping[str, Any]) -> Iterator[_Asked]:
    """Each requirement uv reads in the file, with the extra or the group it stands in, once for
    each: what a group holds stands also in those that include it."""
    if posixpath.basename(file) != PROJECT:
        yield from ((text, None) for text in tables.items(document, "dependencies"))
        return
    for text in tables.items(tables.table(document, "build-system"), "requires"):
        yield text, None
    includers = uv_settings.including(tables.table(document, "dependency-groups"))
    for text, where in uv_project.asks(Project(posixpath.dirname(file), document, [])):
        if where is None or where[0] != "group":
            yield text, where
        elif "project" not in document:
            yield text, None  # uv tells no groups apart in a file with no project.
        else:
            yield from ((text, ("group", g)) for g in includers.get(where[1], {where[1]}))


def _named(package: str, asked: Iterable[_Asked]) -> list[_Asked]:
    return [(text, where) for text, where in asked if normal(required(str(text))) == package]


def _by_poetry(package: str, file: str, document: Mapping[str, Any], folder: str) -> bool:
    """Whether every entry of Poetry's tables for the package gives its folder as a path."""
    entries: list[Any] = []
    for held, _ in declared.poetry_tables(document):
        for given in (held[name] for name in held if normal(name) == package):
            entries += given if isinstance(given, list) else [given]
    paths = [entry.get("path") if isinstance(entry, Mapping) else None for entry in entries]
    at = posixpath.dirname(file)
    return bool(paths) and all(
        isinstance(path, str) and _is_at(posixpath.join(at, path), folder) for path in paths
    )


def _overridden_by_pdm(package: str, document: Mapping[str, Any]) -> bool:
    overrides = tables.table(document, "tool", "pdm", "resolution", "overrides")
    return any(normal(name) == package for name in overrides)
