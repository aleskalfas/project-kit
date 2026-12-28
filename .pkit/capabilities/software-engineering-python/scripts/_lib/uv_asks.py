"""The command's interpreter: what a project's files ask of the packages `uv.lock` holds as the
project's own, each requirement with the extra or the group it is in, the sources uv takes it
by and the overrides that stand in its place.
"""

from __future__ import annotations

import posixpath
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass
from functools import cached_property
from typing import Any

from _lib import markers, requirements, tables, uv_project
from _lib.declared import BUILD, PROJECT, SCRIPT
from _lib.locks import Lock
from _lib.uv_project import Project, Where
from _lib.uv_sources import Asked, Sources, marker_of, said_by
from _lib.uv_workspace import Workspaces

#: A requirement as written, with the extra or the group it is in and the sources it is taken by.
_Given = tuple[str, Where | None, Sources]


@dataclass(frozen=True)
class Ask:
    """One requirement of `project` for one of the lock's own packages, `where` being the extra
    or the group it is in. `taken_as` is what uv takes in its place: itself, or what overrides
    it."""

    text: str
    package: str
    project: Project
    where: Where | None
    sources: Sources
    taken_as: list[_Given]

    def beside(self, other: Ask) -> bool:
        """Whether uv never installs the one without the other."""
        return (self.project.folder, self.where) == (other.project.folder, other.where)

    def markers(self) -> Iterator[markers.Marker]:
        yield self._marker
        for text, _, sources in self.taken_as:
            yield markers.read(requirements.read(text).marker)
            yield from (marker_of(source) for _, source in sources.given.get(self.package, []))

    def taken(self, at: markers.Environment) -> set[Asked]:
        """What uv takes for it in the environment `at`."""
        if not self._marker.holds(at):
            return set()
        taken = (sources.taken(text, where, at) for text, where, sources in self.taken_as)
        return set().union(*taken)

    @property
    def _marker(self) -> markers.Marker:
        return markers.read(requirements.read(self.text).marker)


class Asks:
    """The requirements for the packages that `lock` holds as the project's own, as the release
    of uv whose `reading` of a workspace's patterns is given finds the workspaces of
    `documents`."""

    def __init__(
        self,
        lock: Lock,
        documents: Mapping[str, Mapping[str, Any]],
        reading: Callable[[str], str],
    ) -> None:
        self.lock = lock
        self._documents = documents
        self._workspaces = Workspaces(documents, reading)
        self.root = self._project(lock.folder)
        #: The packages of the lock's workspace.
        self.members = self._workspaces.members(self.root) & set(lock.own)

    @cached_property
    def projects(self) -> list[Project]:
        """The projects of the workspace. The lock is made for each extra and group of theirs."""
        others = self.members - {self.root.name}
        return [self.root, *(self._project(self.lock.own[name]) for name in sorted(others))]

    @cached_property
    def of_members(self) -> list[Ask]:
        return [ask for project in self.projects for ask in self._in_the_lock(project)]

    @cached_property
    def of_each(self) -> dict[str, list[Ask]]:
        """What each of the lock's own packages asks for."""
        return {n: self._in_the_lock(self._project(at)) for n, at in self.lock.own.items()}

    @cached_property
    def of_the_rest(self) -> list[Ask]:
        """What the lock's own packages ask for that are in another workspace, or in none."""
        rest = [asks for name, asks in self.of_each.items() if name not in self.members]
        return [ask for asks in rest for ask in asks]

    def of_file(self, file: str) -> list[Ask]:
        """What the `pyproject.toml` at `file`, the root's or an own package's, asks for."""
        asked = [*self.of_members, *self.of_the_rest]
        return [ask for ask in asked if ask.project.file == file]

    def by_itself(self, file: str, purpose: str) -> list[Ask]:
        """What the script at `file`, or the build of the `pyproject.toml` there, asks for."""
        project = Project(posixpath.dirname(file), self._documents[file], [])
        if purpose == SCRIPT:
            texts = tables.items(project.document, "dependencies")
            sources = said_by([project], project.uv, self.lock)
            overrides = _overrides(project, sources)
            return self._read(project, ((text, None) for text in texts), sources, overrides)
        if purpose == BUILD:
            texts = tables.items(tables.table(project.document, "build-system"), "requires")
            sources = self._sources(project)
            return self._read(project, ((text, None) for text in texts), sources, {})
        raise ValueError(f"what is asked for as {purpose} is no script's and no build's")

    def _project(self, folder: str) -> Project:
        file = posixpath.normpath(posixpath.join(folder, PROJECT))
        return Project(posixpath.dirname(file), self._documents.get(file, {}), [])

    def _sources(self, project: Project) -> Sources:
        return said_by(self._workspaces.givers(project), self.root.uv, self.lock)

    def _in_the_lock(self, project: Project) -> list[Ask]:
        overrides = _overrides(self.root, self._sources(self.root))
        return self._read(project, uv_project.asks(project), self._sources(project), overrides)

    def _read(
        self,
        project: Project,
        asked: Iterable[tuple[str, Where | None]],
        sources: Sources,
        overrides: Mapping[str, list[_Given]],
    ) -> list[Ask]:
        """Those of `asked` for one of the lock's own packages."""
        found: list[Ask] = []
        for text, where in asked:
            package = requirements.read(text).package
            if package in self.lock.own:
                taken_as = overrides.get(package, [(text, where, sources)])
                found.append(Ask(text, package, project, where, sources, taken_as))
        return found


def _overrides(project: Project, sources: Sources) -> dict[str, list[_Given]]:
    """What `project` has uv take in place of every other requirement, by its package."""
    found: dict[str, list[_Given]] = {}
    for text in tables.items(project.uv, "override-dependencies"):
        found.setdefault(requirements.read(text).package, []).append((text, None, sources))
    return found
