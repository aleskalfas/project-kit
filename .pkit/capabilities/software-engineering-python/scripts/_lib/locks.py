"""The command's interpreter: the packages a lock file pins, where it takes each from, and the
packages each brings in ([software-engineering:DEC-016-technology-choices] point 3), from the
locks of uv, Poetry and PDM.
"""

from __future__ import annotations

import posixpath
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

from _lib import tables
from _lib.names import FormError, normal, required

#: The address a lock's packages come from where Poetry or PDM names none.
PYPI = "https://pypi.org/simple"

#: The kinds of source, as the point's schema names them.
REGISTRY = "registry"
GIT = "git"
URL = "url"
PATH = "path"
UNKNOWN = "unknown"


@dataclass(frozen=True)
class Pinned:
    """One package a lock pins."""

    package: str
    version: str | None
    kind: str
    address: str | None
    digests: tuple[str, ...] | None
    brings: tuple[str, ...]


@dataclass(frozen=True)
class Lock:
    """One lock file: the packages it pins, and the project's own, each with its folder."""

    path: str
    pinned: list[Pinned] = field(default_factory=list)
    own: dict[str, str] = field(default_factory=dict)

    @property
    def folder(self) -> str:
        return posixpath.dirname(self.path)

    def pins(self, package: str) -> bool:
        return any(p.package == package for p in self.pinned)


def read(path: str, document: Mapping[str, Any], project: Mapping[str, Any]) -> Lock:
    """The lock at `path`, `project` the document of the `pyproject.toml` beside it. A form
    this does not know raises `FormError`."""
    return READERS[posixpath.basename(path)](path, document, project)


def _inside(lock: Lock, folder: str) -> str | None:
    """`folder`, as the lock gives it, relative to the tree, or None where it lies outside."""
    found = posixpath.normpath(posixpath.join(lock.folder, folder))
    outside = posixpath.isabs(found) or found.split("/")[0] == ".."
    return None if outside else found


def _digests(files: list[Mapping[str, Any]]) -> tuple[str, ...] | None:
    """Each file's digest, or None where one has none: a digest left out in silence would
    leave a file nobody compares."""
    found = [tables.optional_text(file, "hash") for file in files]
    given = [digest for digest in found if digest]
    return tuple(sorted(set(given))) if given and len(given) == len(found) else None


def _known_version(version: object, known: tuple[str, ...]) -> None:
    major = str(version).split(".")[0]
    if major not in known:
        raise FormError(f"its format is version {version}, and this command reads {known[-1]}")


# --- uv -------------------------------------------------------------------------------------


def _uv(path: str, document: Mapping[str, Any], project: Mapping[str, Any]) -> Lock:
    _known_version(document.get("version"), ("1",))
    lock = Lock(path)
    for entry in tables.tables(document, "package"):
        package = normal(tables.text(entry, "name"))
        kind, address = _uv_source(tables.table(entry, "source"))
        local = kind in ("editable", "virtual", "directory")
        folder = _inside(lock, address) if local and address is not None else None
        if folder is not None:
            lock.own[package] = folder
            continue
        extras = tables.table(entry, "optional-dependencies")
        brought = [*tables.tables(entry, "dependencies")]
        for extra in extras:
            brought += tables.tables(extras, extra)
        files = [*tables.tables(entry, "wheels")]
        if "sdist" in entry:
            files.append(tables.table(entry, "sdist"))
        lock.pinned.append(
            Pinned(
                package,
                tables.optional_text(entry, "version"),
                PATH if local else kind,
                address,
                _digests(files),
                tuple(normal(tables.text(b, "name")) for b in brought),
            )
        )
    return lock


def _uv_source(source: Mapping[str, Any]) -> tuple[str, str | None]:
    """The one key of uv's source that says its kind, and its address."""
    for key in (REGISTRY, GIT, URL, PATH, "editable", "virtual", "directory"):
        address = tables.optional_text(source, key)
        if address is not None:
            return key, address.rstrip("/") if key == REGISTRY else address
    return UNKNOWN, None


# --- Poetry ---------------------------------------------------------------------------------

#: Poetry's kinds of source, by the point's.
_POETRY_KINDS = {"legacy": REGISTRY, "git": GIT, "url": URL, "file": PATH, "directory": PATH}


def _poetry(path: str, document: Mapping[str, Any], project: Mapping[str, Any]) -> Lock:
    _known_version(tables.table(document, "metadata").get("lock-version"), ("1", "2"))
    lock = Lock(path)
    for entry in tables.tables(document, "package"):
        package = normal(tables.text(entry, "name"))
        source = tables.table(entry, "source")
        kind, address = REGISTRY, PYPI
        if source:
            kind = _POETRY_KINDS.get(tables.text(source, "type"), UNKNOWN)
            address = tables.text(source, "url")
            folder = _inside(lock, address) if source["type"] == "directory" else None
            if folder is not None:
                lock.own[package] = folder
                continue
        lock.pinned.append(
            Pinned(
                package,
                tables.text(entry, "version"),
                kind,
                address.rstrip("/") if kind == REGISTRY else address,
                _digests(tables.tables(entry, "files")),
                tuple(normal(name) for name in tables.table(entry, "dependencies")),
            )
        )
    return lock


# --- PDM ------------------------------------------------------------------------------------


def _pdm(path: str, document: Mapping[str, Any], project: Mapping[str, Any]) -> Lock:
    _known_version(tables.table(document, "metadata").get("lock_version"), ("4",))
    # PDM's lock names no index, so it comes from PyPI only where the project names none.
    named = tables.tables(tables.table(project, "tool", "pdm"), "source")
    lock = Lock(path)
    pinned: dict[tuple[str, str | None], Pinned] = {}
    for entry in tables.tables(document, "package"):
        package = normal(tables.text(entry, "name"))
        version = tables.optional_text(entry, "version")
        kind, address = (UNKNOWN, None) if named else (REGISTRY, PYPI)
        for key in (GIT, URL, PATH):
            if key in entry:
                kind, address = key, tables.text(entry, key)
        folder = _inside(lock, address) if kind == PATH and address is not None else None
        if folder is not None and not folder.endswith((".whl", ".tar.gz", ".zip")):
            lock.own[package] = folder
            continue
        brings = [normal(required(str(r))) for r in tables.items(entry, "dependencies")]
        # PDM gives a package asked for with extras an entry of its own beside the plain one.
        digests = _digests(tables.tables(entry, "files"))
        other = pinned.get((package, version))
        if other is not None:
            brings += other.brings
            whole = digests is not None and other.digests is not None
            digests = tuple(sorted({*digests, *other.digests})) if whole else None
        pinned[package, version] = Pinned(package, version, kind, address, digests, tuple(brings))
    lock.pinned.extend(pinned.values())
    return lock


#: The reader of each lock file, by the file's name.
READERS: dict[str, Callable[[str, Mapping[str, Any], Mapping[str, Any]], Lock]] = {
    "uv.lock": _uv,
    "poetry.lock": _poetry,
    "pdm.lock": _pdm,
}
