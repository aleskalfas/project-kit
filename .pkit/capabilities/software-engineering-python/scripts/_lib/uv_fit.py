"""The command's interpreter: whether `uv.lock` was made for what the project's files ask for
now. The lock says what it was made for: each of the project's own packages' requirements, the
constraints and overrides, the versions of Python and the modes of its resolution. uv makes
the lock again where one of them differs, so what an install then takes is not what the lock
pins. uv's rewriting of markers is its own, so no marker is compared.
"""

from __future__ import annotations

import posixpath
import re
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Any

from _lib import requirements, tables
from _lib.declared import PROJECT
from _lib.locks import PYPI, REGISTRY, Lock
from _lib.names import normal
from _lib.uv_sources import Asked, Given, Sources, index_address, recorded

#: Each list of `[tool.uv]` that bounds every package, by the lock's key for it.
_BOUNDS = {
    "constraints": "constraint-dependencies",
    "overrides": "override-dependencies",
    "build-constraints": "build-constraint-dependencies",
}

#: Each mode of `[tool.uv]`, with the lock's key for it and the one in force unsaid.
_MODES = {
    "resolution": ("resolution-mode", "highest"),
    "prerelease": ("prerelease-mode", "if-necessary-or-explicit"),
    "fork-strategy": ("fork-strategy", "requires-python"),
}

_LOWER = re.compile(r">=\d+(?:\.\d+)*")
_UPPER = re.compile(r"<\d+(?:\.\d+)*")

#: The extra or the group a requirement is in, as `("extra", "excel")`.
_Where = tuple[str, str]


@dataclass(frozen=True)
class _Project:
    """One of the project's own packages: its file, that file's folder and document, and what
    the lock says that it was made for."""

    folder: str
    document: Mapping[str, Any]
    made_for: list[Mapping[str, Any]]

    @property
    def file(self) -> str:
        return posixpath.normpath(posixpath.join(self.folder, PROJECT))

    @property
    def name(self) -> str:
        return normal(tables.optional_text(tables.table(self.document, "project"), "name") or "")

    @property
    def uv(self) -> Mapping[str, Any]:
        return tables.table(self.document, "tool", "uv")

    @property
    def requires_python(self) -> frozenset[str]:
        said = tables.optional_text(tables.table(self.document, "project"), "requires-python")
        return frozenset(c for clause in requirements.clauses(said or "") for c in _spelt(clause))


def differences(
    lock: Lock, made: Mapping[str, Any], documents: Mapping[str, Mapping[str, Any]]
) -> Iterator[str]:
    """Each way the lock, whose document is `made`, does not fit the files, by path, in
    `documents`."""
    root = documents.get(posixpath.join(lock.folder, PROJECT), {})
    named = tables.optional_text(tables.table(root, "project"), "name")
    if named is not None and normal(named) not in lock.own:
        yield f"it does not hold the project `{named}` itself"
        return
    manifest = tables.table(made, "manifest")
    workspace = {normal(str(name)) for name in tables.items(manifest, "members")}
    projects = list(_projects(lock, made, documents))
    if "project" not in root:
        projects.append(_Project(lock.folder, root, _listed(manifest, "dependency-groups")))
    own = _Project(lock.folder, root, [])
    for project in projects:
        # A member of the workspace takes the root's sources, its own over them.
        sources = _sources([own, project] if project.name in workspace else [project], lock)
        packages = _differing(project, sources, lock.folder)
        if packages:
            yield f"it was not made for what {project.file} asks of {', '.join(packages)}"
    yield from _bounds(own, _sources([own], lock), manifest)
    sharing = [p for p in projects if p.name in workspace or p.folder == own.folder]
    yield from _python(sharing, made)
    yield from _settings(own, projects, lock, tables.table(made, "options"))


def _projects(
    lock: Lock, made: Mapping[str, Any], documents: Mapping[str, Mapping[str, Any]]
) -> Iterator[_Project]:
    """Each of the lock's own packages whose file has the standard table. uv asks the build
    of any other what it requires."""
    for entry in tables.tables(made, "package"):
        folder = lock.own.get(normal(tables.text(entry, "name")))
        if folder is None:
            continue
        folder = "" if folder == "." else folder
        document = documents.get(posixpath.normpath(posixpath.join(folder, PROJECT)), {})
        if "project" in document:
            metadata = tables.table(entry, "metadata")
            asked = [*tables.tables(metadata, "requires-dist"), *_listed(metadata, "requires-dev")]
            yield _Project(folder, document, asked)


def _listed(holder: Mapping[str, Any], key: str) -> list[Mapping[str, Any]]:
    """The requirements of every group of the table `key`."""
    groups = tables.table(holder, key)
    return [entry for group in groups for entry in tables.tables(groups, group)]


def _sources(projects: list[_Project], lock: Lock) -> Sources:
    """What the files of `projects` say of their sources, a later one's over an earlier's."""
    given: dict[str, list[Given]] = {}
    indexes: dict[str, str] = {}
    for project in projects:
        sources = tables.table(project.uv, "sources")
        for name in sources:
            one = isinstance(sources[name], Mapping)
            listed = [sources[name]] if one else tables.tables(sources, name)
            given[normal(name)] = [(project.folder, source) for source in listed]
        for index in tables.tables(project.uv, "index"):
            if "name" in index:
                indexes[tables.text(index, "name")] = index_address(tables.text(index, "url"))
    return Sources(given, indexes, lock.own)


def _asks(project: _Project) -> Iterator[tuple[str, _Where | None]]:
    """Each requirement of the file, with the extra or the group that asks for it."""
    standard = tables.table(project.document, "project")
    for text in tables.items(standard, "dependencies"):
        yield text, None
    extras = tables.table(standard, "optional-dependencies")
    groups = tables.table(project.document, "dependency-groups")
    for key, held in (("extra", extras), ("group", groups)):
        for name in held:
            for text in tables.items(held, name):
                # A group may include another, whose own list gives its packages.
                if isinstance(text, str):
                    yield text, (key, normal(name))
    for text in tables.items(project.uv, "dev-dependencies"):
        yield text, ("group", "dev")


def _differing(project: _Project, sources: Sources, folder: str) -> list[str]:
    asks = _asks(project)
    dynamic = tables.items(tables.table(project.document, "project"), "dynamic")
    whole = not {"dependencies", "optional-dependencies"}.intersection(dynamic)
    return _unlike(asks, sources, [recorded(e, folder) for e in project.made_for], whole=whole)


def _unlike(
    asks: Iterator[tuple[str, _Where | None]],
    sources: Sources,
    made_for: list[Asked],
    *,
    whole: bool = True,
) -> list[str]:
    """The packages the files ask for otherwise than the lock was made for. Where the files
    do not give the `whole` list, what the lock holds beyond it says nothing."""
    must: set[Asked] = set()
    may: set[Asked] = set()
    for text, where in asks:
        needed, allowed = sources.asked(text, where)
        must |= needed
        may |= allowed
    held = set(made_for)
    unlike = (must - held) | (held - must - may if whole else set())
    return sorted({asked.package for asked in unlike})


def _bounds(root: _Project, sources: Sources, manifest: Mapping[str, Any]) -> Iterator[str]:
    for key, given in _BOUNDS.items():
        held = [recorded(entry, root.folder) for entry in tables.tables(manifest, key)]
        asks = ((text, None) for text in tables.items(root.uv, given))
        packages = _unlike(asks, sources, held)
        if packages:
            yield f"it was not made under the `{given}` of {', '.join(packages)}"


def _python(projects: list[_Project], made: Mapping[str, Any]) -> Iterator[str]:
    """The lock is made for the versions of Python that every one of `projects` takes."""
    held = requirements.clauses(tables.optional_text(made, "requires-python") or "")
    asked = {clause for project in projects for clause in project.requires_python}
    if asked and held != _narrowest(asked):
        yield f"it was made for Python {', '.join(sorted(held)) or 'unsaid'}"


def _narrowest(clauses: set[str]) -> set[str]:
    """The clauses, less each lower or upper bound that another of them makes idle."""

    def numbers(clause: str) -> list[int]:
        return [int(part) for part in clause.lstrip("<>=").split(".")]

    idle: set[str] = set()
    for bound, narrowest in ((_LOWER, max), (_UPPER, min)):
        bounds = {clause for clause in clauses if bound.fullmatch(clause)}
        if bounds:
            idle |= bounds - {narrowest(bounds, key=numbers)}
    return clauses - idle


def _spelt(clause: str) -> list[str]:
    """`~=3.11` as the lock writes it: `>=3.11` and `<4`."""
    if not clause.startswith("~="):
        return [clause]
    version = clause[len("~=") :]
    kept = version.split(".")[:-1]
    if not kept or not all(part.isdecimal() for part in kept):
        return [clause]
    return [f">={version}", "<" + ".".join([*kept[:-1], str(int(kept[-1]) + 1)])]


def _settings(
    root: _Project, projects: list[_Project], lock: Lock, options: Mapping[str, Any]
) -> Iterator[str]:
    """The settings under which uv would take other versions, or from another index."""
    for key, (held, unsaid) in _MODES.items():
        if root.uv.get(key, unsaid) != options.get(held, unsaid):
            yield f"it was not made under the `{key}` of [tool.uv]"
    if "exclude-newer" in root.uv and "exclude-newer" not in options:
        yield "it was not made under the `exclude-newer` of [tool.uv]"
    yield from _elsewhere([root, *projects], lock)


def _elsewhere(projects: list[_Project], lock: Lock) -> Iterator[str]:
    """An index the lock takes a package from, which is none uv would look for it in: PyPI,
    where the root, the first of `projects`, replaces it, or one the files do not name."""
    known = set() if _replaces_pypi(projects[0].uv) else {PYPI}
    explicit: set[str] = set()
    placed: set[str] = set()
    for uv in (project.uv for project in projects):
        for index in tables.tables(uv, "index"):
            only = index.get("explicit") is True
            (explicit if only else known).add(index_address(tables.text(index, "url")))
        lists = [url for key in ("extra-index-url", "find-links") for url in tables.items(uv, key)]
        single = tables.optional_text(uv, "index-url")
        known.update(index_address(str(url)) for url in [*lists, *([single] if single else [])])
        placed.update(normal(name) for name in tables.table(uv, "sources"))
    for p in lock.pinned:
        address = index_address(p.address or "")
        if p.kind != REGISTRY or address in known:
            continue
        # uv looks in an explicit index only for a package whose source names it.
        if address not in explicit or p.package not in placed:
            yield f"it takes {p.package} from {address}, where the files do not have uv look"
            return


def _replaces_pypi(uv: Mapping[str, Any]) -> bool:
    return "index-url" in uv or any(i.get("default") is True for i in tables.tables(uv, "index"))
