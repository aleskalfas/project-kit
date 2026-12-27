"""The command's interpreter: where uv takes a package from, in one form for a `pyproject.toml`
and for `uv.lock`, so the two can be compared (`_lib.uv_fit`): what a requirement asks for,
under the file's `[tool.uv.sources]`, and what the lock says it was made for.
"""

from __future__ import annotations

import posixpath
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any
from urllib.parse import unquote, urlsplit, urlunsplit

from _lib import requirements, tables, versions
from _lib.locks import GIT, PATH, REGISTRY, URL
from _lib.names import FormError, normal
from _lib.requirements import Requirement

#: The keys that say which state, or which folder, of an address is taken.
_STATE = ("rev", "tag", "branch", "subdirectory")

#: The keys of a lock's requirement that name a place on the machine's own disk.
_LOCAL = (PATH, "directory", "editable", "virtual")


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


def index_address(url: str) -> str:
    """An index's address, less the user it may name and the slash at its end."""
    return _address(url)[0].rstrip("/")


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
    address by its name; and `members`, the folder of each of the lock's own packages."""

    given: Mapping[str, list[Given]]
    indexes: Mapping[str, str]
    members: Mapping[str, str]

    def asked(self, text: str, where: tuple[str, str] | None) -> tuple[set[Asked], set[Asked]]:
        """What a lock made for the requirement `text` must hold, and what it may hold.
        `where` is the extra or the group that asks for it, as `("extra", "excel")`."""
        requirement = requirements.read(text)
        if requirement.address is not None:
            must = {_direct(requirement, requirement.address)}
            return must, must
        given = self.given.get(requirement.package, [])
        plain = {_plain(requirement)}
        if not given:
            return plain, plain
        forms = [(self._form(requirement, folder, source), source) for folder, source in given]
        may = {form for form, _ in forms}
        if any(key in source for _, source in forms for key in ("marker", "extra", "group")):
            may |= plain
        must = {form for form, source in forms if _applies(source, where)}
        return must or plain, may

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


def _applies(source: Mapping[str, Any], where: tuple[str, str] | None) -> bool:
    """Whether a source that may name an extra or a group is for a requirement of `where`."""
    named = [(key, normal(str(source[key]))) for key in ("extra", "group") if key in source]
    return not named or where in named


def _direct(requirement: Requirement, address: str) -> Asked:
    """A requirement that gives its own address, a git one's state after its `@`."""
    if not address.startswith("git+"):
        return _remote(requirement, URL, address, {})
    parts = urlsplit(address[len("git+") :])
    path, _, state = parts.path.rpartition("@") if "@" in parts.path else (parts.path, "", "")
    url = urlunsplit((parts.scheme, parts.netloc, path, parts.query, parts.fragment))
    return _remote(requirement, GIT, url, {"rev": state} if state else {})
