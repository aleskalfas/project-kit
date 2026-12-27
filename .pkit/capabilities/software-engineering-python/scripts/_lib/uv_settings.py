"""The command's interpreter: whether `uv.lock` was made under the settings `[tool.uv]` gives
now, those under which uv would take other packages, other versions, or from another index.
"""

from __future__ import annotations

from collections.abc import Collection, Iterator, Mapping
from itertools import product
from typing import Any

from _lib import requirements, tables, versions
from _lib.locks import PYPI, REGISTRY, Lock
from _lib.names import normal
from _lib.uv_project import Project
from _lib.uv_sources import index_address, same_place

#: Each mode, with the lock's key for it and the one in force unsaid.
_MODES = {
    "resolution": ("resolution-mode", "highest"),
    "prerelease": ("prerelease-mode", "if-necessary-or-explicit"),
    "fork-strategy": ("fork-strategy", "requires-python"),
}

#: The settings that name the newest day a package may be from. uv writes the day otherwise.
_DAYS = ("exclude-newer", "exclude-newer-package")

#: Each list of markers, with the lock's key for it. uv writes each marker otherwise.
_ENVIRONMENTS = {
    "environments": "supported-markers",
    "required-environments": "required-markers",
}

#: The settings that name an index, or a folder or page of files, beside `[[tool.uv.index]]`.
_LISTS = ("extra-index-url", "find-links")

#: One side of a conflict: the package, `extra`, `group` or `project`, and that one's name.
_Side = tuple[str, str, str]

#: What `dependency-metadata` says of one package: its name, its version, what it requires, a
#: marker aside, and the versions of Python it takes.
_Metadata = tuple[
    str, "versions.Version | None", frozenset[requirements.Requirement], frozenset[versions.Clause]
]


def differing(
    root: Project, members: Collection[Project], lock: Lock, made: Mapping[str, Any]
) -> Iterator[str]:
    """Each setting of the files that the lock, whose document is `made`, was not made under.
    Only `conflicts` counts in a member's file beside the root's."""
    options, manifest = tables.table(made, "options"), tables.table(made, "manifest")
    for key, (held, unsaid) in _MODES.items():
        if root.uv.get(key, unsaid) != options.get(held, unsaid):
            yield key
    yield from (key for key in _DAYS if (key in root.uv) != (key in options))
    for key, held in _ENVIRONMENTS.items():
        if not _as_many(root.uv, key, made, held):
            yield key
    if not _same_conflicts(root, members, made):
        yield "conflicts"
    if _names(root.uv, "exclude-dependencies") != _names(manifest, "excludes"):
        yield "exclude-dependencies"
    if not _same_metadata(root.uv, manifest, lock):
        yield "dependency-metadata"


def _as_many(uv: Mapping[str, Any], key: str, made: Mapping[str, Any], held: str) -> bool:
    """Whether the lock holds as many environments as the file gives. It holds an empty list
    where the file gives one that every version of Python it was made for meets."""
    given = 1 if isinstance(uv.get(key), str) else len(tables.items(uv, key))
    kept = tables.items(made, held)
    return given > 0 if held in made and not kept else given == len(kept)


def _names(holder: Mapping[str, Any], key: str) -> set[str]:
    return {normal(str(name)) for name in tables.items(holder, key)}


def _same_metadata(uv: Mapping[str, Any], manifest: Mapping[str, Any], lock: Lock) -> bool:
    """Whether the lock holds the files' `dependency-metadata`. What the files say of a package
    the lock does not hold changes nothing."""
    given, held = _metadata(uv), _metadata(manifest)
    unknown = {name for name, *_ in given - held}
    return held <= given and not any(name in lock.own or lock.pins(name) for name in unknown)


def _metadata(holder: Mapping[str, Any]) -> set[_Metadata]:
    found: set[_Metadata] = set()
    for entry in tables.tables(holder, "dependency-metadata"):
        version = tables.optional_text(entry, "version")
        found.add(
            (
                normal(tables.text(entry, "name")),
                versions.read(version) if version else None,
                frozenset(requirements.read(r) for r in tables.items(entry, "requires-dist")),
                versions.clauses(tables.optional_text(entry, "requires-python") or ""),
            )
        )
    return found


# --- conflicts ------------------------------------------------------------------------------


def _same_conflicts(root: Project, members: Collection[Project], made: Mapping[str, Any]) -> bool:
    """Whether the lock holds the files' own conflicts and those that follow from the groups of
    the root. uv reads none of a root with no project of its own."""
    named = [member for member in members if member.name]
    given = {found for member in named for found in _conflicts(member.uv, member.name)}
    return _conflicts(made, "") == given | _following(given, root)


def _conflicts(holder: Mapping[str, Any], package: str) -> set[frozenset[_Side]]:
    """Each set of sides, those that name no package of `package`."""
    return {
        frozenset(_side(side, package) for side in tables.tables({"conflicts": sides}, "conflicts"))
        for sides in tables.items(holder, "conflicts")
    }


def _side(given: Mapping[str, Any], package: str) -> _Side:
    of = normal(tables.optional_text(given, "package") or package)
    for kind in ("extra", "group"):
        if kind in given:
            return of, kind, normal(tables.text(given, kind))
    return of, "project", ""


def _following(given: set[frozenset[_Side]], root: Project) -> set[frozenset[_Side]]:
    """The conflicts that follow from the `given` ones: a group that includes a side's group
    stands in that side's place. As uv does, a group is of the first package that gives it
    as a side, or of the root's."""
    of_package: dict[str, str] = {}
    for package, kind, name in sorted(side for sides in given for side in sides):
        if kind == "group":
            of_package.setdefault(name, package)
    including = _including(tables.table(root.document, "dependency-groups"))

    def in_place(side: _Side) -> list[_Side]:
        package, kind, name = side
        if kind != "group" or of_package[name] != package:
            return [side]
        return [(of_package.get(g, root.name), kind, g) for g in including.get(name, {name})]

    return {frozenset(s) for sides in given for s in product(*(in_place(one) for one in sides))}


def _including(groups: Mapping[str, Any]) -> dict[str, set[str]]:
    """Each group, with itself and those that include it, directly or through others."""
    includes = {
        normal(name): {
            normal(str(entry["include-group"]))
            for entry in tables.items(groups, name)
            if isinstance(entry, Mapping) and "include-group" in entry
        }
        for name in groups
    }
    found = {name: {name} for name in includes}
    for reached in found.values():
        while more := {name for name, inner in includes.items() if inner & reached} - reached:
            reached |= more
    return found


# --- indexes --------------------------------------------------------------------------------


def elsewhere(root: Project, givers: Collection[Project], lock: Lock) -> str | None:
    """A package the lock takes from an index uv would not look for it in, with that index:
    PyPI, where the root replaces it, or one that neither the root nor the `givers`, whose
    sources its packages take, name. Where the root names none, uv keeps whichever the lock
    holds."""
    if not any(root.uv.get(key) for key in ("index", "index-url", *_LISTS)):
        return None
    known = set() if _replaces_pypi(root.uv) else {PYPI}
    explicit: set[str] = set()
    placed: set[str] = set()
    for uv in (project.uv for project in [root, *givers]):
        for index in tables.tables(uv, "index"):
            only = index.get("explicit") is True
            (explicit if only else known).add(index_address(tables.text(index, "url")))
        single = tables.optional_text(uv, "index-url")
        urls = [url for key in _LISTS for url in tables.items(uv, key)]
        known.update(index_address(str(url)) for url in [*urls, *([single] if single else [])])
        placed.update(normal(name) for name in tables.table(uv, "sources"))
    for p in lock.pinned:
        address = index_address(p.address or "")
        if p.kind != REGISTRY or _among(address, known):
            continue
        # uv looks in an explicit index only for a package whose source names it.
        if not _among(address, explicit) or p.package not in placed:
            return f"{p.package} from {address}"
    return None


def _among(address: str, indexes: set[str]) -> bool:
    return any(same_place(address, index) for index in indexes)


def _replaces_pypi(uv: Mapping[str, Any]) -> bool:
    return "index-url" in uv or any(i.get("default") is True for i in tables.tables(uv, "index"))
