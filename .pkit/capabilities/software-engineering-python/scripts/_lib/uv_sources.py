"""The command's interpreter: where uv takes a package from, in one form for a `pyproject.toml`
and for `uv.lock`, so the two can be compared (`_lib.uv_fit`): what a requirement asks for,
under the file's `[tool.uv.sources]`, and what the lock says it was made for.
"""

from __future__ import annotations

import posixpath
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Any
from urllib.parse import unquote, urlsplit, urlunsplit

from _lib import markers, requirements, tables, versions
from _lib.locks import GIT, PATH, REGISTRY, URL, Lock
from _lib.names import FormError, normal
from _lib.requirements import Requirement
from _lib.uv_project import Project, Where

#: The keys that say which state, or which folder, of an address is taken.
_STATE = ("rev", "tag", "branch", "subdirectory")

#: The keys of a lock's requirement that name a place on the machine's own disk.
_LOCAL = (PATH, "directory", "editable", "virtual")

#: What uv puts the lock's folder in place of, in an address.
_LOCK_FOLDER = "${PROJECT_ROOT}"


@dataclass(frozen=True)
class Asked:
    """One package asked for. A `registry` with no address is whichever index has it, and
    only one from a registry is asked for by its versions."""

    package: str
    extras: frozenset[str]
    kind: str = REGISTRY
    address: str | None = None
    state: frozenset[str] = frozenset()
    versions: frozenset[versions.Clause] = frozenset()

    def matches(self, other: Asked) -> bool:
        """Whether both ask for one thing, though they may give its place on the disk in two
        forms."""
        if self.kind not in (PATH, REGISTRY) or self.address is None or other.address is None:
            return self == other
        alike = replace(self, address=other.address) == other
        return alike and same_place(self.address, other.address)


def index_address(url: str) -> str:
    """An index's address, less the user it may name and the slash at its end. uv takes one
    that is a path from the lock's folder, whichever file gives it."""
    address = _address(url)[0].rstrip("/")
    return address if "://" in address else posixpath.normpath(address)


def same_place(one: str, other: str) -> bool:
    """Whether two addresses are one place. A whole path is another on each machine, so where
    one of two places on the disk is given by it, only the names of the two are compared."""
    if one == other:
        return True
    if any("://" in place and not place.startswith("file:") for place in (one, other)):
        return False
    whole = any(place.startswith(("/", "file:")) for place in (one, other))
    return whole and unquote(posixpath.basename(one)) == unquote(posixpath.basename(other))


def _address(url: str) -> tuple[str, frozenset[str]]:
    """The address less the user it may name, and what its query and its fragment say of the
    state or the folder taken. A lock holds no user, and no digest a fragment gives."""
    parts = urlsplit(url)
    folder = [said for said in parts.fragment.split("&") if said.startswith("subdirectory=")]
    said = frozenset(unquote(pair) for pair in [*parts.query.split("&"), *folder] if pair)
    host = parts.netloc.rpartition("@")[2].lower()
    return urlunsplit((parts.scheme, host, parts.path, "", "")), said


def _remote(requirement: Requirement, kind: str, url: str, given: Mapping[str, Any]) -> Asked:
    address, said = _address(url)
    beside = {f"{key}={given[key]}" for key in _STATE if key in given}
    return Asked(requirement.package, requirement.extras, kind, address, said | beside)


def recorded(entry: Mapping[str, Any], folder: str) -> Asked:
    """One requirement as the lock in `folder` holds it."""
    asked = Requirement(
        normal(tables.text(entry, "name")),
        frozenset(normal(str(extra)) for extra in tables.items(entry, "extras")),
        versions.clauses(tables.optional_text(entry, "specifier") or ""),
        None,
    )
    for kind in (GIT, URL):
        if kind in entry:
            return _remote(asked, kind, tables.text(entry, kind), entry)
    for key in _LOCAL:
        if key in entry:
            return _local(asked, folder, tables.text(entry, key))
    index = tables.optional_text(entry, "index")
    return _plain(asked, index_address(index) if index else None)


def _plain(requirement: Requirement, index: str | None = None) -> Asked:
    package, extras = requirement.package, requirement.extras
    return Asked(package, extras, address=index, versions=requirement.versions)


def _local(requirement: Requirement, folder: str, path: str) -> Asked:
    place = posixpath.normpath(posixpath.join(folder, path))
    return Asked(requirement.package, requirement.extras, PATH, place)


#: One source of `[tool.uv.sources]`, after the folder of the file that gives it.
Given = tuple[str, Mapping[str, Any]]


@dataclass(frozen=True)
class Sources:
    """What the files say of where one project's packages are taken from: `given`, the sources
    of each package, each with the folder of the file that gives it; `indexes`, each index's
    address by its name; `members`, the folder of each of the lock's own packages; `folder`,
    the lock's; and `aside`, the packages whose sources a setting has uv leave out."""

    given: Mapping[str, list[Given]]
    indexes: Mapping[str, str]
    members: Mapping[str, str]
    folder: str
    aside: frozenset[str] = frozenset()

    def asked(self, text: str, where: Where | None) -> tuple[set[Asked], set[Asked]]:
        """What a lock made for the requirement `text` must hold, and what it may hold.
        `where` is the extra or the group that asks for it, as `("extra", "excel")`."""
        requirement = requirements.read(text)
        plain = {self._unsaid(requirement)}
        forms = self._forms(requirement)
        if not forms:
            return plain, plain
        may = {form for form, _ in forms}
        if any(key in source for _, source in forms for key in ("marker", "extra", "group")):
            may |= plain
        must = {
            form
            for form, source in forms
            if _applies(source, where)
            and not markers.disjoint(requirement.marker, str(source.get("marker", "")))
        }
        return must or plain, may

    def taken(self, text: str, where: Where | None, at: markers.Environment) -> set[Asked]:
        """What uv takes for the requirement `text` of `where` in the environment `at`: each
        source that applies there or, where none does, what the requirement says alone."""
        requirement = requirements.read(text)
        if not markers.read(requirement.marker).holds(at):
            return set()
        found = {
            form
            for form, source in self._forms(requirement)
            if _applies(source, where) and marker_of(source).holds(at)
        }
        return found or {self._unsaid(requirement)}

    def _unsaid(self, requirement: Requirement) -> Asked:
        """What is asked for where no source of the package applies."""
        if requirement.address is not None:
            return _direct(requirement, requirement.address, self.folder)
        return _plain(requirement)

    def _forms(self, requirement: Requirement) -> list[tuple[Asked, Mapping[str, Any]]]:
        """What each source of the package asks for, beside the source. uv takes a source over
        the address a requirement gives."""
        given = self.given.get(requirement.package, [])
        return [(self._form(requirement, folder, source), source) for folder, source in given]

    def _form(self, requirement: Requirement, folder: str, source: Mapping[str, Any]) -> Asked:
        for kind in (GIT, URL):
            if kind in source:
                return _remote(requirement, kind, tables.text(source, kind), source)
        if PATH in source:
            return _local(requirement, folder, tables.text(source, PATH))
        if "index" in source:
            return _plain(requirement, self._index(tables.text(source, "index")))
        if source.get("workspace") is True:
            return _local(requirement, "", self.members.get(requirement.package, ".."))
        raise FormError(f"the source of {requirement.package} is of a kind it does not know")

    def _index(self, name: str) -> str:
        if name not in self.indexes:
            raise FormError(f"`[tool.uv.sources]` names the index `{name}`, which is not given")
        return self.indexes[name]


def said_by(projects: Iterable[Project], settings: Mapping[str, Any], lock: Lock) -> Sources:
    """What the files of `projects` say of their sources, a later one's over an earlier's, under
    the `settings` in force, a `[tool.uv]` that may set every source aside, or some."""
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
    aside = {normal(str(name)) for name in tables.items(settings, "no-sources-package")}
    if settings.get("no-sources") is True:
        aside |= set(given)
    kept = {package: sources for package, sources in given.items() if package not in aside}
    return Sources(kept, indexes, lock.own, lock.folder, frozenset(aside & set(given)))


def marker_of(source: Mapping[str, Any]) -> markers.Marker:
    return markers.read(tables.optional_text(source, "marker") or "")


def _applies(source: Mapping[str, Any], where: Where | None) -> bool:
    """Whether a source that may name an extra or a group is for a requirement of `where`."""
    named = [(key, normal(str(source[key]))) for key in ("extra", "group") if key in source]
    return not named or where in named


def on_disk(address: str) -> str | None:
    """The path of an address on the machine's own disk, from the lock's folder where it names
    that, and otherwise whole. None for any other address."""
    if "://" in address and not address.startswith("file:"):
        return None
    _, named, rest = address.partition(_LOCK_FOLDER)
    path = unquote(urlsplit(rest if named else address).path)
    return path.lstrip("/") if named else path


def _direct(requirement: Requirement, address: str, folder: str) -> Asked:
    """A requirement that gives its own address, a git one's state after its `@`."""
    path = on_disk(address)
    if path is not None:
        return _local(requirement, folder, path)
    if not address.startswith("git+"):
        return _remote(requirement, URL, address, {})
    parts = urlsplit(address[len("git+") :])
    path, _, state = parts.path.rpartition("@") if "@" in parts.path else (parts.path, "", "")
    url = urlunsplit((parts.scheme, parts.netloc, path, parts.query, parts.fragment))
    return _remote(requirement, GIT, url, {"rev": state} if state else {})
