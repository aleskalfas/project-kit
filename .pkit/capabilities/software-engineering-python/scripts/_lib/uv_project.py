"""The command's interpreter: the project's own packages as `uv.lock` and their files give them,
and the members of the workspace they form.
"""

from __future__ import annotations

import posixpath
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from fnmatch import fnmatchcase
from typing import Any

from _lib import tables, versions
from _lib.declared import PROJECT
from _lib.locks import Lock
from _lib.names import normal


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


def grouped(holder: Mapping[str, Any], key: str) -> list[Mapping[str, Any]]:
    """The requirements of every group of the table `key`."""
    groups = tables.table(holder, key)
    return [entry for group in groups for entry in tables.tables(groups, group)]


def members(root: Project, documents: Mapping[str, Mapping[str, Any]]) -> set[str]:
    """The packages of the workspace that `root` gives, itself among them."""
    workspace = tables.table(root.uv, "workspace")
    among = [posixpath.normpath(str(p)).split("/") for p in tables.items(workspace, "members")]
    without = [posixpath.normpath(str(p)) for p in tables.items(workspace, "exclude")]
    found = {root.name} if root.name else set()
    for file, document in documents.items():
        if posixpath.basename(file) != PROJECT:
            continue
        project = Project(posixpath.dirname(file), document, [])
        folder = posixpath.relpath(project.folder or ".", root.folder or ".")
        if any(fnmatchcase(folder, pattern) for pattern in without):
            continue
        if project.name and project.uv.get("managed") is not False:
            if any(_holds(pattern, folder.split("/")) for pattern in among):
                found.add(project.name)
    return found


def _holds(pattern: list[str], folder: list[str]) -> bool:
    """Whether the pattern names the folder, both given part by part. A `**` is any parts, and at
    the pattern's end at least one."""
    if not pattern:
        return not folder
    if pattern == ["**"]:
        return bool(folder)
    if pattern[0] == "**":
        return any(_holds(pattern[1:], folder[start:]) for start in range(len(folder) + 1))
    return bool(folder) and fnmatchcase(folder[0], pattern[0]) and _holds(pattern[1:], folder[1:])
