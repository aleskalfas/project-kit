"""The command's interpreter: the project's own packages as `uv.lock` and their files give
them, and what each asks for.
"""

from __future__ import annotations

import posixpath
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Any

from _lib import tables, versions
from _lib.declared import PROJECT
from _lib.locks import Lock
from _lib.names import normal

#: The extra or the group a requirement is in, as `("extra", "excel")`.
Where = tuple[str, str]


@dataclass(frozen=True)
class Project:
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
    def managed(self) -> bool:
        return self.uv.get("managed") is not False

    @property
    def requires_python(self) -> frozenset[versions.Clause]:
        # A script's block gives it in no table.
        holder = tables.table(self.document, "project") or self.document
        said = tables.optional_text(holder, "requires-python")
        return versions.clauses(said or "")


def own(
    lock: Lock, made: Mapping[str, Any], documents: Mapping[str, Mapping[str, Any]]
) -> Iterator[Project]:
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
            asked = [*tables.tables(metadata, "requires-dist"), *grouped(metadata, "requires-dev")]
            yield Project(folder, document, asked)


def asks(project: Project) -> Iterator[tuple[str, Where | None]]:
    """Each requirement of the file, with the extra or the group that asks for it. A group asks
    for what those it includes do. uv tells no groups apart in a root with no project."""
    standard = tables.table(project.document, "project")
    for text in tables.items(standard, "dependencies"):
        yield text, None
    extras = tables.table(standard, "optional-dependencies")
    for name in extras:
        for text in tables.items(extras, name):
            yield text, ("extra", normal(name))
    groups = tables.table(project.document, "dependency-groups")
    asking = including(groups)
    in_groups = [
        (text, group)
        for name in groups
        for text in tables.items(groups, name)
        if isinstance(text, str)
        for group in sorted(asking[normal(name)])
    ]
    in_groups += [(text, "dev") for text in tables.items(project.uv, "dev-dependencies")]
    for text, group in in_groups:
        yield text, ("group", group) if "project" in project.document else None


def including(groups: Mapping[str, Any]) -> dict[str, set[str]]:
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


def grouped(holder: Mapping[str, Any], key: str) -> list[Mapping[str, Any]]:
    """The requirements of every group of the table `key`."""
    groups = tables.table(holder, key)
    return [entry for group in groups for entry in tables.tables(groups, group)]
