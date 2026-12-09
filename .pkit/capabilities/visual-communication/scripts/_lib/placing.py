"""Moving a location's library folders of the earlier layout, `libraries/<name>/<version>/`, to
their places (visual-communication DEC-084 point 7): what the capability's migration runs, and
what a person runs where such a folder comes in later, such as from a branch made before.

- **It moves folders only.** Each version folder moves whole and unchanged, by a rename, to
  `<place>/<version>/`. No byte of a library version, a piece, a lock, the list or a name is
  written, and nothing is deleted. A reference by name reads as before, so every piece draws
  as before.
- **It acts only on a positive sign:** a folder at the top of the library folder that the
  list names as a library, and that holds version folders, each a folder `X.Y.Z` with its
  `library.yaml`. A library already at its place is left as it is.
- **Where each goes** (`plan`). A library the location already holds at a place takes its
  other versions there. Otherwise: a shipped library goes to the place its record of releases
  names; a project's library of name `<n>` goes to `<n>/<kind word>`; a brand whose base is
  not shipped goes under its base's owner, `<base owner>/<n>/brand`, so a chain of bases
  comes out as the folders give it (DEC-084 point 3), and moves after its base. A brand whose
  base is shipped, or that builds on none, goes to the top.
- **What stays where it lies,** with why: a project's library whose name is a reserved word,
  which would name its owner, and every brand built on it; a library whose versions cannot
  all be read, or name another library, or declare different kinds; a brand whose versions
  name different bases; a brand whose base the location lacks, or that is left itself; a
  shipped library the installed capability no longer ships; a library whose place holds
  another library; and a version found both at the top and at its place, for a person.
- **A run cut short finishes on the next:** a library moves version folder by version folder,
  each whole, so a run that stops between them leaves some at the place and some at the top,
  each a positive sign of its own. A top folder left empty stays, for the check to name.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import places, shipped
from _lib.libraries import (
    FOLDER,
    SHIPPED_SOURCE,
    Held,
    LibraryError,
    Version,
)
from _lib.names import is_name
from _lib.places import Place
from _lib.reading import ReadError, read_yaml
from _lib.root import SHIPPED


@dataclass(frozen=True)
class Move:
    """A version folder to move, whole: its library, and where it lies and goes, each relative
    to the project root."""

    name: str
    source: str
    target: str


@dataclass(frozen=True)
class Left:
    """A folder left where it lies, relative to the project root, and why."""

    folder: str
    why: str


@dataclass(frozen=True)
class Plan:
    """What a run moves, base first, and what it leaves."""

    moves: tuple[Move, ...]
    left: tuple[Left, ...]


@dataclass(frozen=True)
class _Flat:
    """A library of the earlier layout: its folder at the top of the library folder, its
    version folders by their names, its kind, and the base each of its versions names."""

    folder: str
    versions: tuple[str, ...]
    kind: str
    bases: frozenset[str | None]


class _Unplaced(Exception):
    """A library that cannot be placed: the message says why."""


def plan(root: Path, location: str, folder: Path = SHIPPED) -> Plan:
    """The run over the library folder of `location`, the capability whose folder is `folder`
    naming the places of the libraries it ships. Reads the folders as they lie, so it moves
    what git does not list too."""
    top = root / location / FOLDER
    listed = _listed(root / location / places.LIST)
    held = Held(root, location, walked=True)
    flats: dict[str, _Flat | str] = {}
    for name in sorted(listed):
        versions = _version_folders(top / name)
        if versions:
            flats[name] = _flat(top, location, name, versions)
    ships = {each.name: each for each in shipped.read(folder)}
    placer = _Placer(listed, held, flats, ships)
    moves: list[Move] = []
    left: list[Left] = []
    for name in sorted(flats):
        flat = flats[name]
        shown = f"{location}/{FOLDER}/{name}"
        if isinstance(flat, str):
            left.append(Left(shown, flat))
            continue
        try:
            placer.place(name)
        except _Unplaced as exc:
            left.append(Left(shown, str(exc)))
    for name in placer.order:
        flat = flats[name]
        assert not isinstance(flat, str)
        place = placer.placed[name]
        for version in flat.versions:
            source = f"{flat.folder}/{version}"
            target = places.version_path(location, place, version)
            if (root / target).exists():
                left.append(Left(source, f"`{target}` holds this version too: keep one of them"))
            else:
                moves.append(Move(name, source, target))
    return Plan(tuple(moves), tuple(left))


def write(root: Path, planned: Plan) -> list[str]:
    """Move each version folder of `planned`, whole, in turn, and say each move and each
    folder left. A version folder whose place was taken since the plan is left. Raises
    OSError where a move fails, every move before it kept, so a run again finishes it."""
    said = []
    for move in planned.moves:
        target = root / move.target
        if target.exists():
            said.append(f"left {move.source} where it lies: `{move.target}` holds it already")
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        os.rename(root / move.source, target)
        said.append(f"moved {move.source} to {move.target}")
    said.extend(f"left {each.folder} where it lies: {each.why}" for each in planned.left)
    return said


class _Placer:
    """Where each library of the earlier layout goes, worked out base first."""

    def __init__(
        self,
        listed: Mapping[str, Any],
        held: Held,
        flats: Mapping[str, _Flat | str],
        ships: Mapping[str, shipped.Shipped],
    ) -> None:
        self.listed = listed
        self.held = held
        self.flats = flats
        self.ships = ships
        self.placed: dict[str, Place] = {}
        self.order: list[str] = []
        self._failed: dict[str, str] = {}
        self._placing: set[str] = set()

    def place(self, name: str) -> Place:
        """The place of the library `name`, worked out once. Raises _Unplaced."""
        if name in self.placed:
            return self.placed[name]
        if name in self._failed:
            raise _Unplaced(self._failed[name])
        if name in self._placing:
            raise _Unplaced(f"its chain of bases comes back to {self.held.said(name)}")
        self._placing.add(name)
        try:
            place = self._place(name)
        except _Unplaced as exc:
            self._failed[name] = str(exc)
            raise
        finally:
            self._placing.discard(name)
        self.placed[name] = place
        if isinstance(self.flats.get(name), _Flat):
            self.order.append(name)
        return place

    def _place(self, name: str) -> Place:
        at = self.held.place(name)
        flat = self.flats.get(name)
        if isinstance(flat, str):
            raise _Unplaced(flat)
        if flat is None:
            if at is not None:
                return at
            raise _Unplaced(f"the location holds no version of {self.held.said(name)}")
        if self._source(name) == SHIPPED_SOURCE:
            library = self.ships.get(name)
            if library is None:
                raise _Unplaced(f"the installed capability no longer ships {self.held.said(name)}")
            try:
                place = at or library.project_place()
            except (shipped.ShippedError, LibraryError) as exc:
                raise _Unplaced(f"its place cannot be read: {exc}") from exc
        elif name in places.RESERVED:
            # Its name would be its owner's, which no owner takes; a shipped library's place
            # is its record's, so its name is no owner's.
            raise _Unplaced(f"`{name}` is a reserved word, which no owner takes: move it by hand")
        elif at is not None:
            place = at
        elif flat.kind != "brand":
            place = Place((name,), places.word_of(flat.kind, name))
        else:
            place = self._brand_place(name, flat)
        if place.kind != flat.kind:
            raise _Unplaced(f"`{place}` holds a library of another kind than its `{flat.kind}`")
        other = next(
            (each for each, lies in self.held.places.items() if lies == place and each != name),
            None,
        )
        if other is not None:
            raise _Unplaced(f"`{place}` holds `{other}` already")
        return place

    def _brand_place(self, name: str, flat: _Flat) -> Place:
        """The place of a project's brand: under its base's owner where that base is not
        shipped, else at the top."""
        if len(flat.bases) != 1:
            named = ", ".join(
                sorted(self.held.said(base) if base else "none" for base in flat.bases)
            )
            raise _Unplaced(f"its versions name different bases: {named}")
        (base,) = flat.bases
        if base is None or self._source(base) == SHIPPED_SOURCE or base in self.ships:
            return Place((name,), places.BRAND)
        if base not in self.flats and self.held.place(base) is None:
            raise _Unplaced(f"its base `{base}` is not in the location")
        try:
            above = self.place(base)
        except _Unplaced as exc:
            raise _Unplaced(
                f"its base {self.held.said(base)} is left where it lies: {exc}"
            ) from exc
        if above.word != places.BRAND:
            raise _Unplaced(f"its base `{base}` lies at `{above}`, which holds no brand")
        return Place((*above.owners, name), places.BRAND)

    def _source(self, name: str) -> str | None:
        """The kind of source the list gives `name`, or None."""
        library = self.listed.get(name)
        source = library.get("source") if isinstance(library, Mapping) else None
        kind = source.get("kind") if isinstance(source, Mapping) else None
        return kind if isinstance(kind, str) else None


def _listed(path: Path) -> Mapping[str, Any]:
    """The libraries the list names, by name; none where it cannot be read, which is no
    positive sign."""
    try:
        data = read_yaml(path)
    except ReadError:
        return {}
    libraries = data.get("libraries") if isinstance(data, Mapping) else None
    return {name: entry for name, entry in (libraries or {}).items() if is_name(name)}


def _version_folders(folder: Path) -> tuple[str, ...]:
    """The version folders directly in `folder`, each a folder `X.Y.Z` that holds a
    `library.yaml`, in version order."""
    if folder.is_symlink() or not folder.is_dir():
        return ()
    found = []
    for path in folder.iterdir():
        try:
            version = Version.parse(path.name)
        except ValueError:
            continue
        if path.is_dir() and not path.is_symlink() and (path / "library.yaml").is_file():
            found.append(version)
    return tuple(str(version) for version in sorted(found))


def _flat(top: Path, location: str, name: str, versions: tuple[str, ...]) -> _Flat | str:
    """The library `name` of the earlier layout, read from each of its versions' files; or,
    where they do not let it be placed, why."""
    kinds: set[str] = set()
    bases: set[str | None] = set()
    for version in versions:
        try:
            data = read_yaml(top / name / version / "library.yaml")
        except ReadError as exc:
            return f"the `library.yaml` of {name}@{version} cannot be read: {exc}"
        if not isinstance(data, Mapping) or data.get("name") != name:
            return f"the `library.yaml` of {name}@{version} names another library"
        kind = data.get("kind")
        if kind not in places.KIND_WORDS.values():
            return f"the `library.yaml` of {name}@{version} declares no kind of library"
        kinds.add(str(kind))
        bases.add(_base(data.get("builds-on")))
    if len(kinds) != 1:
        return f"its versions declare different kinds: {', '.join(sorted(kinds))}"
    return _Flat(f"{location}/{FOLDER}/{name}", versions, kinds.pop(), frozenset(bases))


def _base(builds_on: object) -> str | None:
    """The library a `builds-on` marks as its base, or None."""
    if not isinstance(builds_on, list):
        return None
    for entry in builds_on:
        if isinstance(entry, Mapping) and entry.get("base") is True:
            name = entry.get("name")
            return name if isinstance(name, str) else None
    return None
