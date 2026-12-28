"""The command's interpreter: whether uv takes a package from the folder where `uv.lock` holds it
as the project's own. uv takes one package from one place wherever it installs it together with
others, and a folder goes before an index. So a requirement that gives the name alone is answered
by any other that gives the folder, unless a marker or a conflict keeps the two apart.
"""

from __future__ import annotations

import posixpath
from collections.abc import Iterable, Sequence
from functools import cached_property

from _lib import markers, requirements, tables, uv_settings
from _lib.declared import BUILD, SCRIPT, Declared
from _lib.locks import PATH, REGISTRY
from _lib.names import normal
from _lib.uv_asks import Ask, Asks
from _lib.uv_project import Project, Where
from _lib.uv_sources import Asked, same_place

#: An environment, with the packages that uv takes from their folders there.
_Installed = tuple[markers.Environment, set[str]]


class UvTaking:
    """Where uv takes the packages that a lock holds as the project's own, by what the files
    ask for."""

    def __init__(self, asks: Asks) -> None:
        self._asks = asks

    @cached_property
    def _in_the_lock(self) -> list[_Installed]:
        """What the lock has uv install, in each environment it is made for."""
        members = self._asks.of_members
        given = self._asks.members
        return [
            (at, given | self._given(members, at))
            for at in _environments([*members, *self._asks.of_the_rest], self._asks.projects)
        ]

    def from_its_folder(self, d: Declared, file: str) -> bool:
        """Whether uv takes the package that `file` declares from its folder alone. Raises
        `FormError` where a file gives what decides it in a form this command does not read."""
        if d.purpose in (BUILD, SCRIPT):
            # uv installs these beside nothing that the lock holds.
            asked = self._asks.by_itself(file, d.purpose)
            by = [ask.project for ask in asked] if d.purpose == SCRIPT else self._asks.projects
            return self._holds(
                d, asked, [(at, self._given(asked, at)) for at in _environments(asked, by)]
            )
        asked = self._asks.of_file(file)
        if any(ask.text == d.requirement and self._is_refused(ask) for ask in asked):
            return False
        return self._holds(d, asked, self._in_the_lock)

    def _holds(self, d: Declared, asked: list[Ask], installed: list[_Installed]) -> bool:
        """Whether uv takes from the folder, wherever it is `installed`, what `asked` holds in
        the words of `d`."""
        asked = [ask for ask in asked if ask.package == d.package]
        judged = [ask for ask in asked if ask.text == d.requirement]
        for at, given in installed:
            for ask in judged:
                away = [form for form in ask.taken(at) if not self._is_own(form)]
                if any(form.kind != REGISTRY for form in away):
                    return False
                beside = (form for other in asked if other.beside(ask) for form in other.taken(at))
                if away and d.package not in given and not any(map(self._is_own, beside)):
                    return False
        return bool(judged)

    def _given(self, together: Iterable[Ask], at: markers.Environment) -> set[str]:
        """The packages that uv takes from their folders in the environment `at` for
        `together`, and for each package it so takes in turn."""
        found: set[str] = set()
        followed: set[tuple[str, Where | None]] = set()
        waiting = [ask for ask in together if not self._is_kept_apart(ask)]
        while waiting:
            for form in filter(self._is_own, waiting.pop().taken(at)):
                found.add(form.package)
                extras = [("extra", extra) for extra in form.extras]
                for asking in {(form.package, where) for where in (None, *extras)} - followed:
                    followed.add(asking)
                    others = self._asks.of_each[form.package]
                    waiting += [ask for ask in others if (form.package, ask.where) == asking]
        return found

    def _is_own(self, form: Asked) -> bool:
        folder = self._asks.lock.own.get(form.package)
        if form.kind != PATH or folder is None or form.address is None:
            return False
        return same_place(posixpath.normpath(form.address), folder)

    def _is_kept_apart(self, ask: Ask) -> bool:
        """Whether a conflict, or the versions of Python its group is for, has uv leave the
        requirement out of some of what it installs."""
        name = ask.project.name
        limited = {normal(group) for group in tables.table(ask.project.uv, "dependency-groups")}
        if ask.where and ask.where[0] == "group" and ask.where[1] in limited:
            return True
        sides = {(name, "project", ""), *([(name, *ask.where)] if ask.where else [])}
        return not sides.isdisjoint(self._conflicting)

    @cached_property
    def _conflicting(self) -> set[uv_settings.Side]:
        conflicts = uv_settings.conflicts(self._asks.root, self._asks.projects)
        return {side for sides in conflicts for side in sides}

    def _is_refused(self, ask: Ask) -> bool:
        """Whether uv makes no lock for it: one member of the workspace asks for another by its
        name alone, or from an index."""
        if not {ask.project.name, ask.package} <= self._asks.members:
            return False
        if ask.package in ask.sources.aside or requirements.read(ask.text).address:
            return False
        given = [source for _, source in ask.sources.given.get(ask.package, [])]
        return not given or any("index" in source for source in given)


def _environments(asked: Iterable[Ask], projects: Sequence[Project]) -> list[markers.Environment]:
    """The environments that tell the markers of `asked` apart, among those the `projects` are
    for: the versions of Python they all take, and the `environments` that the first gives."""
    settings = projects[0].uv if projects else {}
    said = settings.get("environments", [])
    texts = [said] if isinstance(said, str) else tables.items(settings, "environments")
    kept = [markers.read(str(text)) for text in texts]
    python = {clause for project in projects for clause in project.requires_python}
    apart = [marker for ask in asked for marker in ask.markers()]
    found = markers.environments([*apart, *kept], python)
    return [at for at in found if any(marker.holds(at) for marker in kept)] or found
