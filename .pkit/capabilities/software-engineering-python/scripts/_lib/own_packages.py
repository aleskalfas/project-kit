"""The command's interpreter: whether a file takes a package from the project's own repository,
as the lock beside it holds it ([software-engineering:DEC-016-technology-choices] point 1). A
lock the change leaves behind still holds the package as the project's own once a file takes it
from elsewhere, so the file's own words decide.
"""

from __future__ import annotations

import posixpath
from collections.abc import Collection, Mapping
from typing import Any

from _lib import declared, requirements, tables, uv_sources, uv_workspace
from _lib.declared import PROJECT, Declared
from _lib.locks import PATH, Lock
from _lib.names import FormError, normal
from _lib.uv_project import Project

_Documents = Mapping[str, Mapping[str, Any]]


def is_own(d: Declared, file: str, locks: Collection[Lock], documents: _Documents) -> bool:
    """Whether `file`, which declares the package, takes it from the folder where each of
    `locks` that holds it as the project's own has it. Where that cannot be told, it does not."""
    holding = [lock for lock in locks if d.package in lock.own]
    try:
        return bool(holding) and all(_takes(d, file, lock, documents) for lock in holding)
    except FormError:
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
    return uv_sources.same_place(posixpath.normpath(place), folder)


def _by_uv(d: Declared, file: str, lock: Lock, documents: _Documents) -> bool:
    """Whether every place uv may take the package from is its folder, as each release of uv
    reads the workspaces, and under the overrides of the lock's project."""
    root = Project(lock.folder, documents.get(posixpath.join(lock.folder, PROJECT), {}), [])
    is_script = posixpath.basename(file) != PROJECT
    asked = [
        (d.requirement, givers, givers[0].uv if is_script else root.uv)
        for givers in uv_workspace.givers_as_read(documents, file)
    ]
    if not is_script:
        overrides = tables.items(root.uv, "override-dependencies")
        named = [text for text in overrides if requirements.read(text).package == d.package]
        asked += [(text, [root], root.uv) for text in named]
    for text, givers, settings in asked:
        _, may = uv_sources.said_by(givers, settings, lock).asked(text, None)
        if not all(a.kind == PATH and _is_at(a.address or "", lock.own[d.package]) for a in may):
            return False
    return True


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
