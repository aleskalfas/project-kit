"""The command's interpreter: whether `uv.lock` was made for what the project's files ask for
now. The lock says what it was made for: each of the project's own packages' requirements, the
constraints and overrides, the workspace's members, the versions of Python and the settings of
its resolution. uv makes the lock again where one of them differs, so what an install then takes
is not what the lock pins. What the README names as not compared is left aside here.
"""

from __future__ import annotations

import posixpath
from collections.abc import Iterable, Iterator, Mapping
from typing import Any

from _lib import tables, uv_project, uv_settings, versions
from _lib.declared import PROJECT
from _lib.locks import Lock
from _lib.names import normal
from _lib.uv_project import Project
from _lib.uv_sources import Asked, Given, Sources, index_address, recorded
from _lib.uv_workspace import READINGS, Workspaces

#: Each list of `[tool.uv]` that bounds every package, by the lock's key for it.
_BOUNDS = {
    "constraints": "constraint-dependencies",
    "overrides": "override-dependencies",
    "build-constraints": "build-constraint-dependencies",
}

#: The extra or the group a requirement is in, as `("extra", "excel")`.
_Where = tuple[str, str]


def differences(
    lock: Lock, made: Mapping[str, Any], documents: Mapping[str, Mapping[str, Any]]
) -> list[str]:
    """Each way the lock, whose document is `made`, does not fit the files, by path, in
    `documents`. It fits where it does as any release of uv reads the workspaces."""
    found: list[list[str]] = []
    for reading in READINGS:
        found.append(list(_differences(lock, made, Workspaces(documents, reading))))
        if not found[-1]:
            return []
    return found[0]


def _differences(lock: Lock, made: Mapping[str, Any], workspaces: Workspaces) -> Iterator[str]:
    documents = workspaces.documents
    root = documents.get(posixpath.join(lock.folder, PROJECT), {})
    named = tables.optional_text(tables.table(root, "project"), "name")
    if named is not None and normal(named) not in lock.own:
        yield f"it does not hold the project `{named}` itself"
        return
    manifest = tables.table(made, "manifest")
    projects = list(uv_project.own(lock, made, documents))
    if "project" not in root:
        groups = uv_project.grouped(manifest, "dependency-groups")
        projects.append(Project(lock.folder, root, groups))
    own = Project(lock.folder, root, [])
    # The lock lists the members only where there are more than the root.
    workspace = {normal(str(name)) for name in tables.items(manifest, "members")}
    joined = workspaces.members(own) ^ (workspace or {own.name} - {""})
    if joined:
        yield f"it was not made for the workspace's members now: {', '.join(sorted(joined))}"
    for project in projects:
        sources = _sources(workspaces.givers(project), lock)
        packages = _differing(project, sources, lock.folder)
        if packages:
            yield f"it was not made for what {project.file} asks of {', '.join(packages)}"
    yield from _bounds(own, _sources([own], lock), manifest)
    sharing = [p for p in projects if p.name in workspace or p.folder == own.folder]
    yield from _python(sharing, made)
    for key in uv_settings.differing(own, sharing, lock, made):
        yield f"it was not made under the `{key}` of [tool.uv]"
    givers = [giver for project in projects for giver in workspaces.givers(project)]
    taken = uv_settings.elsewhere(own, givers, lock)
    if taken is not None:
        yield f"it takes {taken}, where the files do not have uv look"


def _sources(projects: list[Project], lock: Lock) -> Sources:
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
    return Sources(given, indexes, lock.own, lock.folder)


def _asks(project: Project) -> Iterator[tuple[str, _Where | None]]:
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


def _differing(project: Project, sources: Sources, folder: str) -> list[str]:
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
    missing = _unmatched(must - held, held)
    beyond = _unmatched(held - must - may, must | may) if whole else set[Asked]()
    return sorted({asked.package for asked in missing | beyond})


def _unmatched(some: set[Asked], others: Iterable[Asked]) -> set[Asked]:
    """Those of `some` that none of `others` asks for in another form."""
    return {asked for asked in some if not any(asked.matches(other) for other in others)}


def _bounds(root: Project, sources: Sources, manifest: Mapping[str, Any]) -> Iterator[str]:
    for key, given in _BOUNDS.items():
        held = [recorded(entry, root.folder) for entry in tables.tables(manifest, key)]
        asks = ((text, None) for text in tables.items(root.uv, given))
        packages = _unlike(asks, sources, held)
        if packages:
            yield f"it was not made under the `{given}` of {', '.join(packages)}"


def _python(projects: list[Project], made: Mapping[str, Any]) -> Iterator[str]:
    """The lock is made for the versions of Python that every one of `projects` takes."""
    held = tables.optional_text(made, "requires-python") or ""
    asked = {clause for project in projects for clause in project.requires_python}
    if asked and versions.reach(versions.clauses(held)) != versions.reach(asked):
        yield f"it was made for Python {held or 'unsaid'}"
