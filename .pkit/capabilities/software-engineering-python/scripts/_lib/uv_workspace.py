"""The command's interpreter: the workspaces the project's files form, as uv finds them: which
projects are the members of one, and which workspace a project is in, whose root's sources it
takes. uv looks for the second from the project's own folder, so a package of the lock may be in
another workspace than the lock's, or in none.
"""

from __future__ import annotations

import posixpath
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from fnmatch import fnmatchcase
from typing import Any

from _lib import tables
from _lib.declared import PROJECT
from _lib.uv_project import Project


def _of_0_9(pattern: str) -> str:
    dotted = {".", ".."}.intersection(pattern.split("/"))
    return posixpath.normpath(pattern) if dotted else pattern


#: How a release of uv reads a pattern it matches with a path, the newest first: 0.14 takes
#: `libs/b/` for `libs/b`, 0.9 only one with a `.` or `..` in it, and 0.6 each as it stands.
READINGS: tuple[Callable[[str], str], ...] = (posixpath.normpath, _of_0_9, str)


@dataclass(frozen=True)
class Workspaces:
    """The workspaces of `documents`, each file's document by its path, as the release of uv
    whose `reading` of a pattern is given finds them."""

    documents: Mapping[str, Mapping[str, Any]]
    reading: Callable[[str], str]

    def members(self, root: Project) -> set[str]:
        """The packages of the workspace that `root` gives, itself among them."""
        # uv lists these from the folders on the disk, where each form names the same one.
        listed = _patterns(root, "members", posixpath.normpath)
        found = {root.name} - {""}
        for file, document in self.documents.items():
            if posixpath.basename(file) == PROJECT:
                project = Project(posixpath.dirname(file), document, [])
                named = project.name and project.managed
                if named and self._takes(root, project.folder, listed):
                    found.add(project.name)
        return found

    def givers(self, project: Project) -> list[Project]:
        """The projects whose `[tool.uv]` says where the packages of `project` are taken from, a
        later one over an earlier. uv reads none for a project it is told not to manage."""
        if not project.managed:
            return []
        root = None if "workspace" in project.uv else self._above(project.folder)
        if root is None:
            return [project]
        listed = _patterns(root, "members", self.reading)
        return [root, project] if self._takes(root, project.folder, listed) else [project]

    def _above(self, folder: str) -> Project | None:
        """The project of the nearest folder above that has a file. uv looks no further."""
        while folder:
            folder = posixpath.dirname(folder)
            document = self.documents.get(posixpath.join(folder, PROJECT))
            if document is not None:
                return Project(folder, document, [])
        return None

    def _takes(self, root: Project, folder: str, listed: list[str]) -> bool:
        at = posixpath.relpath(folder or ".", root.folder or ".")
        for pattern in _patterns(root, "exclude", self.reading):
            # A `*` of this list also stands for the folders below.
            if fnmatchcase(at, pattern) or _holds(pattern.split("/"), at.split("/")):
                return False
        return any(_holds(pattern.split("/"), at.split("/")) for pattern in listed)


def _patterns(root: Project, key: str, reading: Callable[[str], str]) -> list[str]:
    return [reading(str(p)) for p in tables.items(tables.table(root.uv, "workspace"), key)]


def _holds(pattern: list[str], folder: list[str]) -> bool:
    """Whether the pattern names the folder, both given part by part. A `**` is any parts, and at
    the pattern's end at least one. Only a `..` names the folder above."""
    if not pattern:
        return not folder
    if pattern == ["**"]:
        return bool(folder) and ".." not in folder
    if pattern[0] == "**":
        below = [n for n in range(len(folder) + 1) if ".." not in folder[:n]]
        return any(_holds(pattern[1:], folder[n:]) for n in below)
    if not folder or (folder[0] == ".." and pattern[0] != ".."):
        return False
    return fnmatchcase(folder[0], pattern[0]) and _holds(pattern[1:], folder[1:])
