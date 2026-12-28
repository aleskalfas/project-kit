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
        said = tables.optional_text(tables.table(self.document, "project"), "requires-python")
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


def grouped(holder: Mapping[str, Any], key: str) -> list[Mapping[str, Any]]:
    """The requirements of every group of the table `key`."""
    groups = tables.table(holder, key)
    return [entry for group in groups for entry in tables.tables(groups, group)]
