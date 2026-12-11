"""The library folder, the list of the project's libraries, versions, the libraries the
capability ships, a piece's lock, and the versions a library is checked alone with
(DEC-001 point 5, DEC-002 point 3, DEC-003 points 1, 4, 5, 8 and 9, DEC-004 point 6,
DEC-005 point 7, DEC-008 point 1, DEC-013 points 2, 5 and 6, DEC-014 point 5, DEC-019
point 7, DEC-084 points 1 and 5).

- **The library folder** is `libraries/` in the location. Each version a lock may name is
  a folder of its own at its library's place, `libraries/<place>/<version>/` (`places`,
  DEC-084 points 1 and 5), holding the version whole with its `library.yaml`, which names
  the library. A version is *held* when its folder's `library.yaml` is listed as git sees
  the files. A version folder at no place is held by no command, and named (`Held`).
- **The list**, `libraries/libraries.yaml` (format `libraries`), names each library's
  source and the versions present, which of them are released, and the fingerprint of
  each released one (form 1, over every file of its folder). A released version whose
  folder no longer verifies has changed since its release.
- **A shipped library** is one the capability ships. Its version being built lies in a
  folder of its own under `SHIPPED_LIBRARIES`, named for the library and for no version,
  and the capability ships one for each library (`shipped_names`). Its released versions
  and its record lie apart from it (`shipped`, DEC-013 point 2). A person brings a version
  in by a command, which copies it whole into the library folder and lists it with the
  source `shipped`, every other byte of the list kept, and brings every copy of the
  library up to date in the same run (`copies`, DEC-013 point 5). The source the list
  gives a library (`Held.source`) says whether a copy is of a library the capability
  ships, which only whoever maintains the capability corrects (DEC-013 point 6).
- **Versions** are `X.Y.Z` with X at least 1 in format 1, and a library's *line* is its
  major. `builds-on` names each library a library builds on by its major, an integer. A
  brand marks at most one of them as its base, `base: true` (DEC-004 point 6); a
  component library marks none. Whether the base is a brand is read with the brand
  (`tokens.read_brand`). The base is one of the libraries the brand builds on, so the
  lock names it as it names the others.
- **The release a library needs**, `needs-release`, is a release of the capability; the
  installed capability reads no library that needs a newer one. That number is no fault
  in the version, so its finding names no version, and fails released or not: the project
  corrects it, by upgrading the capability or by removing a version no lock names.
- **A draft's lock** moves, at each render, to the newest combination of held versions the
  installed capability reads that fit together, within the lines the lock names. It tries
  the newest of each library first, and where two libraries build on two majors of one
  library, it backs off library by library; it refuses, naming the conflict, when none
  fits. A judgement the caller gives (`Judge`) judges each whole combination it reaches,
  and the search backs off first a library the judgement implicates (DEC-003 point 8,
  DEC-010 point 2, DEC-011 point 4). A library the lock names stays at or above the
  version it names, unless no combination fits so (`_Search`). The search stops after
  `SEARCH_STEPS` steps, each a version tried for one library, and refuses as when none
  fits, naming the libraries it was choosing. After `SEARCH_JUDGED` combinations judged,
  it stops and keeps the lock. A library the lock does not name yet takes its newest
  version of any major. A pinned draft's lock never moves: it is checked, never changed.
- **A lock's proposed move** (`propose_lock`, DEC-019 point 7) is worked out as a draft's
  lock is, among released versions alone, and it says why it held back each newer version
  (`HeldBack`). A version a person names moves what it names and only what that needs: a
  library the name leaves alone keeps the version the lock names. Only a name takes a new
  major, and no clash or lost end holds it back, so the result names each (`Moved.past`).
  A lock a hand moves, a pinned draft's or written code's, may take a version not yet
  released, so its move is worked out among every version (DEC-019 point 8).
- **What is newer than a lock** (`newer_than`, DEC-003 point 9, DEC-019 point 8): for each
  library it names, the newest released version the installed capability reads of the
  lock's major, and of a later major, read from the list and the versions alone.
- **A version checked alone** is resolved with the newest version the project holds of
  each major it builds on, and of each major those build on (`newest_of_majors`). The
  search and that choice take a library's versions through one filter (`readable`): the
  versions of its line the installed capability reads, the newest first. Where two of
  the versions build on two majors of one library, such as a brand and its base, none
  fits (`MajorsConflict`).
"""

from __future__ import annotations

import re
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Any

from _lib import fingerprint, notations, places, records
from _lib.files import FileError, read_bound
from _lib.findings import ATTENTION, FAILS, PROJECT, Finding
from _lib.location import files as listed_files
from _lib.location import walked as walked_files
from _lib.names import is_name
from _lib.places import FOLDER, LIST
from _lib.reading import ReadError, read_yaml
from _lib.root import SHIPPED

#: The library that owns the shared roles, axes, families and pairs (DEC-004 point 7).
FOUNDATIONS = "foundations"

#: The command that moves a library folder of the earlier layout to its place (DEC-084
#: point 7).
PLACE_COMMAND = "pkit visual place-libraries"

#: The kind of source the list gives a library the capability ships (DEC-013 point 5).
SHIPPED_SOURCE = "shipped"

#: The kind of source the list gives a library of the project's own (DEC-003 point 4).
PROJECT_SOURCE = "project"

#: The version being built of each library the capability ships, each in a folder of its
#: own named for the library, under a name that names no version (DEC-013 point 2). Its
#: released versions and its record lie apart, under `shipped.RELEASES`.
SHIPPED_LIBRARIES = SHIPPED / "libraries"

#: The comment that opens a list a command writes whole, a line each.
LIST_HEADER = (
    "The list of the project's libraries (visual-communication DEC-003 point 4): each",
    "library's source, the versions the library folder holds, which of them are released,",
    "and the fingerprint of each released one. `pkit visual add` lists a version it copies.",
)

#: The kinds of library format 1 reads.
KINDS = ("components", "brand", "notation")

#: A brand's brief, a file of its own schema in a brand's version folder, and in no other
#: version (DEC-086 points 2 and 5).
BRAND_BRIEF = "brand-brief.yaml"

#: The most versions a search for a draft's lock tries, one library's version a step,
#: before it stops and refuses: far more than a project of a few versions of each library
#: takes, and few enough that a render never waits on it.
SEARCH_STEPS = 10_000

#: The most whole combinations a search for a draft's lock judges, each by placing the
#: piece under it, before it stops and keeps the lock: far more than a draft whose
#: libraries each bring a few new versions takes, and few enough that a render never
#: waits on them.
SEARCH_JUDGED = 50

_SEMVER = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")


class LibraryError(Exception):
    """A library version that cannot be read, or a list that cannot."""


class LockRefused(Exception):
    """No lock fits: the message names the conflict, or what the project lacks."""


class MajorsConflict(LockRefused):
    """Two versions that build on two majors of one library, so no versions fit them both:
    the message names both."""


@dataclass(frozen=True, order=True)
class Version:
    """A library's version, `X.Y.Z` with X at least 1 (format 1)."""

    major: int
    minor: int
    patch: int

    @classmethod
    def parse(cls, text: object) -> Version:
        """The version `text` spells. Raises ValueError for another shape, or a major of 0."""
        match = _SEMVER.match(text) if isinstance(text, str) else None
        if match is None or int(match.group(1)) < 1:
            raise ValueError(f"`{text}` is not a version `X.Y.Z` with X at least 1")
        return cls(*(int(part) for part in match.groups()))

    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}"


def release_of(text: object) -> tuple[int, int, int]:
    """A release of the capability, `X.Y.Z`. Raises ValueError for another shape."""
    match = _SEMVER.match(text) if isinstance(text, str) else None
    if match is None:
        raise ValueError(f"`{text}` is not a release `X.Y.Z`")
    major, minor, patch = (int(part) for part in match.groups())
    return major, minor, patch


def installed_release() -> tuple[int, int, int]:
    """The release of the installed capability, as its `package.yaml` gives it."""
    package = read_yaml(SHIPPED / "package.yaml")
    return release_of(package["component"]["version"])


@dataclass(frozen=True)
class BuildsOn:
    """A library a library builds on, by its major; `base` when a brand marks it its base."""

    name: str
    major: int
    base: bool = False


@dataclass(frozen=True)
class Library:
    """A library version as its `library.yaml` gives it."""

    name: str
    version: Version
    kind: str
    needs_release: tuple[int, int, int]
    builds_on: tuple[BuildsOn, ...]
    folder: Path

    @property
    def label(self) -> str:
        return f"{self.name}@{self.version}"

    @property
    def base(self) -> BuildsOn | None:
        """The library of `builds-on` it marks as its base, or None."""
        return next((need for need in self.builds_on if need.base), None)


def read_library(folder: Path) -> Library:
    """The library version in `folder`, from its `library.yaml`. Raises LibraryError."""
    path = folder / "library.yaml"
    try:
        data = read_bound(path, "library")
    except (ReadError, FileError) as exc:
        raise LibraryError(str(exc)) from exc
    name, kind = data.get("name"), data.get("kind")
    if not is_name(name):
        raise LibraryError(f"{path}: `name` is not a name of lower-case words")
    if kind not in KINDS:
        raise LibraryError(f"{path}: `kind` is not one of {', '.join(KINDS)}")
    try:
        version = Version.parse(data.get("version"))
        needs = release_of(data.get("needs-release"))
    except ValueError as exc:
        raise LibraryError(f"{path}: {exc}") from exc
    raw = data.get("builds-on")
    if not isinstance(raw, list):
        raise LibraryError(f"{path}: `builds-on` is not a list")
    builds_on = []
    for entry in raw:
        if (
            not isinstance(entry, Mapping)
            or not {"name", "major"} <= set(entry) <= {"name", "major", "base"}
            or not is_name(entry["name"])
            or not isinstance(entry["major"], int)
            or isinstance(entry["major"], bool)
            or entry["major"] < 1
            or entry.get("base", True) is not True
        ):
            raise LibraryError(
                f"{path}: each of `builds-on` is `{{name, major}}`, a major from 1, and "
                f"`base: true` on a brand's base"
            )
        builds_on.append(BuildsOn(entry["name"], entry["major"], base="base" in entry))
    bases = [need.name for need in builds_on if need.base]
    if len(bases) > 1:
        raise LibraryError(
            f"{path}: `builds-on` marks {', '.join(f'`{name}`' for name in bases)} as bases; a "
            f"brand has at most one base"
        )
    if bases and kind != "brand":
        raise LibraryError(
            f"{path}: `builds-on` marks `{bases[0]}` as a base, but only a brand has a base"
        )
    return Library(
        name=name,
        version=version,
        kind=kind,
        needs_release=needs,
        builds_on=tuple(builds_on),
        folder=folder,
    )


def kind_within(within: Sequence[str], *, brand: bool) -> str | None:
    """The kind of file of the capability's format a path within a version folder names,
    by its name and place, `within` being its parts; None for a file no name makes one.
    `brand` says whether the version is a brand's: only there does `brand-brief.yaml` name
    a brand's brief, so in a version of another kind nothing reads a file of that name as
    one, and none is ever a component (DEC-086 point 5)."""
    parts = tuple(within)
    if parts == ("library.yaml",):
        return "library"
    if brand and parts == (BRAND_BRIEF,):
        return "brand-brief"
    if parts == ("roles.yaml",):
        return "roles"
    if parts == (notations.FILE,):
        return "notation"
    if len(parts) == 2 and parts[0] == "components" and parts[1].endswith(".yaml"):
        return "component"
    return None


class Held:
    """The library versions a location holds, and its list.

    `root` is the project root and `location` the location's path within it. `release` is
    the installed capability's release, read from its `package.yaml` unless given. `walked`
    lists the files as they lie, not as git sees them, for a location a command built in the
    clone's local folder, which git ignores (`before_after`).

    A version is held where its folder lies at a library's place, `<place>/<version>/`
    (`places`), and is the library's that the `library.yaml` of the versions there name:
    the list records no place (DEC-084 point 5). Where they name none, as where no file can
    be read, or more than one, the place's library is its last owner's name, where that is
    among them, so a version that names another is read as a fault of its file
    (`file_fault`). A version folder that lies at no place, such as one of the earlier
    layout, `<name>/<version>/`, is read by no command, and named in a finding
    (`unplaced`); so is a library that lies at two places, read at the first alone, and a
    place whose versions name libraries none of which is its owner's name. The libraries the
    versions at each place name are kept (`named_at`), and so is every file of the library
    folder (`every_file`), for the check of the layout (`library_folder`)."""

    def __init__(
        self,
        root: Path,
        location: str,
        release: tuple[int, int, int] | None = None,
        *,
        walked: bool = False,
    ) -> None:
        self.root = root
        self.location = location
        self.walked = walked
        self.release = release if release is not None else installed_release()
        self._libraries: dict[tuple[str, Version], Library | LibraryError] = {}
        self.folders: dict[str, dict[Version, Path]] = {}
        self.places: dict[str, places.Place] = {}
        self.strays: list[str] = []
        #: Each version folder that lies at no place, relative to the project root, with the
        #: library and version its `library.yaml` names, where it names them.
        self.unplaced: dict[str, tuple[str, str] | None] = {}
        #: Each library that lies at more than one place, with the places, the first read.
        self.twice: dict[str, list[places.Place]] = {}
        #: Each version folder whose library no file names, relative to the project root.
        self.unnamed: list[str] = []
        #: The libraries the versions at each place name, in name order: more than one is a
        #: second library of one kind in an owner (DEC-084 point 1).
        self.named_at: dict[places.Place, list[str]] = {}
        prefix = f"{location}/{FOLDER}/"
        self._files = (walked_files if walked else listed_files)(root, f"{location}/{FOLDER}")
        at_places: dict[places.Place, list[tuple[Version, str | None]]] = {}
        others: list[list[str]] = []
        for rel in self._files:
            if not rel.endswith("/library.yaml"):
                continue
            parts = rel[len(prefix) :].split("/")
            lies = places.lies(parts)
            if lies is None or lies.within != ("library.yaml",):
                others.append(parts[:-1])
                continue
            folder = places.version_path(location, lies.place, lies.version)
            try:
                version = Version.parse(lies.version)
            except ValueError:
                self.strays.append(folder)
                continue
            name = _name_in(root / folder)
            at_places.setdefault(lies.place, []).append((version, name))
        for place in sorted(at_places):
            given = {name for _, name in at_places[place] if name}
            self.named_at[place] = sorted(given)
            name = _library_at(place, given)
            for version, _ in at_places[place]:
                folder = places.version_path(location, place, version)
                if name is None:
                    self.unnamed.append(folder)
                    continue
                first = self.places.setdefault(name, place)
                if first != place:
                    found = self.twice.setdefault(name, [first])
                    if place not in found:
                        found.append(place)
                    continue
                self.folders.setdefault(name, {})[version] = root / folder
        held = [f"{path}/" for path in (*self.unnamed, *self.strays)] + [
            f"{places.version_path(location, self.places[name], version)}/"
            for name, versions in self.folders.items()
            for version in versions
        ]
        for parts in others:
            folder = prefix + "/".join(parts)
            if len(parts) < 2 or any(f"{folder}/".startswith(path) for path in held):
                continue
            try:
                Version.parse(parts[-1])
            except ValueError:
                continue
            self.unplaced[folder] = _label_in(root / folder)

    @property
    def every_file(self) -> list[str]:
        """Every file of the library folder, relative to the project root, as the location
        lists them, in path order."""
        return list(self._files)

    @property
    def list_path(self) -> str:
        """The list's path, relative to the project root."""
        return f"{self.location}/{LIST}"

    def names(self) -> list[str]:
        """The libraries held, in name order."""
        return sorted(self.folders)

    def versions(self, name: str) -> list[Version]:
        """The versions of `name` held, the newest first."""
        return sorted(self.folders.get(name, {}), reverse=True)

    def place(self, name: str) -> places.Place | None:
        """The place the library `name` lies at, or None where the location holds no version
        of it at one."""
        return self.places.get(name)

    def said(self, name: str, version: Version | str | None = None) -> str:
        """The library `name`, or its version `version`, as a message names it: by its name
        and its place, where it lies at one (`places.said`, DEC-084 point 4)."""
        if version is None:
            return places.said(name, self.places.get(name))
        return places.said(f"{name}@{version}", self.place_of(name, version))

    def place_of(self, name: str, version: Version | str) -> places.Place | None:
        """The place the version `version` of `name` lies at; None where the location does
        not hold it. A version the location does not hold lies at no place, even where
        another version of its library does, so a message names it by its name alone."""
        held = any(str(each) == str(version) for each in self.folders.get(name, {}))
        return self.places.get(name) if held else None

    def lock_said(self, lock: Mapping[str, str]) -> str:
        """A lock in words: each version it names, in name order, as a message names it
        (`said`)."""
        return ", ".join(self.said(name, version) for name, version in sorted(lock.items()))

    def said_label(self, label: str) -> str:
        """The version `label`, `<name>@<version>`, or a library's name, as a message names
        it (`said`)."""
        name, _, version = label.partition("@")
        return self.said(name, version or None)

    def name_of(self, reference: places.Reference) -> str:
        """The library `reference` names, by its name: the name it gives, or the name of the
        library at the place it gives (DEC-084 point 4). Raises places.Unresolved where no
        library the location holds lies at that place, naming the places that hold one."""
        if reference.place is None:
            return str(reference.name)
        for name, place in self.places.items():
            if place == reference.place:
                return name
        held = sorted(self.places.items(), key=lambda item: str(item[1]))
        if held:
            shown = ", ".join(f"`{place}` (`{name}`)" for name, place in held)
            fix = f"name a place that holds a library, {shown}, or a library by its name"
        else:
            fix = "bring the library into the library folder first, or name a library by its name"
        raise places.Unresolved(
            f"`{reference.text}` names the place `{reference.place}`, which holds no library",
            fix,
        )

    def where(self, name: str, version: Version | str) -> str:
        """The folder of a version of `name`, relative to the project root: at the library's
        place, or, for a library the location holds at none, the library folder itself."""
        place = self.places.get(name)
        if place is None:
            return f"{self.location}/{FOLDER}"
        return places.version_path(self.location, place, version)

    def holding(self, rel: str) -> tuple[str, Version] | None:
        """The library and version whose folder holds the file `rel`, relative to the project
        root, or None where no version the location holds does."""
        for name, versions in self.folders.items():
            for version in versions:
                if rel.startswith(f"{self.where(name, version)}/"):
                    return name, version
        return None

    def files(self, name: str, version: Version) -> list[Path]:
        """Every file of a version's folder, as git sees them, in path order."""
        if version not in self.folders.get(name, {}):
            return []
        prefix = f"{self.where(name, version)}/"
        return [self.root / rel for rel in self._files if rel.startswith(prefix)]

    def library(self, name: str, version: Version) -> Library:
        """The library version held, read. Raises LibraryError."""
        key = (name, version)
        if key not in self._libraries:
            folder = self.folders.get(name, {}).get(version)
            if folder is None:
                self._libraries[key] = LibraryError(
                    f"the project holds no version {version} of {self.said(name)}"
                )
            else:
                try:
                    self._libraries[key] = read_library(folder)
                except LibraryError as exc:
                    self._libraries[key] = exc
        found = self._libraries[key]
        if isinstance(found, LibraryError):
            raise found
        return found

    def unreadable(self, name: str, version: Version) -> str | None:
        """Why the installed capability cannot read a version held, or None: a fault in
        its `library.yaml` (`file_fault`), or a newer release of the capability that it
        needs (`needs_newer`)."""
        fault = self.file_fault(name, version)
        if fault is not None:
            return fault
        newer = self.needs_newer(name, version)
        return f"{newer}: upgrade the capability" if newer is not None else None

    def file_fault(self, name: str, version: Version) -> str | None:
        """Why a version held cannot be read as its folder names it, or None: its
        `library.yaml` cannot be read, or names another library or version than its
        folder. Only its releaser corrects that in a released version."""
        try:
            library = self.library(name, version)
        except LibraryError as exc:
            return str(exc)
        if (library.name, library.version) != (name, version):
            return (
                f"its `library.yaml` says {library.label}, but it lies in the folder of "
                f"{self.said(name, version)}"
            )
        return None

    def needs_newer(self, name: str, version: Version) -> str | None:
        """The release of the capability a version held needs, where it is newer than the
        installed one, in words; else None, as for a `library.yaml` that cannot be read.
        The project corrects it, whether the version is released or not (DEC-014 point 5)."""
        try:
            library = self.library(name, version)
        except LibraryError:
            return None
        if library.needs_release <= self.release:
            return None
        needs = ".".join(map(str, library.needs_release))
        have = ".".join(map(str, self.release))
        return f"it needs release {needs} of the capability, and {have} is installed"

    @cached_property
    def listed(self) -> Mapping[str, Any] | None:
        """The list's libraries, or None when the location holds no list. Raises
        LibraryError when it cannot be read."""
        path = self.root / self.list_path
        if self.list_path not in self._files:
            return None
        try:
            data = records.read(path, "libraries")
        except records.RecordError as exc:
            raise LibraryError(str(exc)) from exc
        libraries = data.get("libraries")
        if not isinstance(libraries, Mapping):
            raise LibraryError(f"{path}: `libraries` is not a mapping of libraries")
        return libraries

    def source(self, name: str) -> str | None:
        """The kind of source the list gives a library, such as `shipped` for one the
        capability ships (`SHIPPED_SOURCE`); None where the list names no source of it, or
        cannot be read."""
        try:
            listed = self.listed or {}
        except LibraryError:
            return None
        library = listed.get(name)
        source = library.get("source") if isinstance(library, Mapping) else None
        kind = source.get("kind") if isinstance(source, Mapping) else None
        return kind if isinstance(kind, str) else None

    def released(self, name: str, version: Version) -> bool:
        """Whether the list marks a version released."""
        try:
            entry = self._listed_version(name, version)
        except LibraryError:
            return False
        return bool(entry and entry.get("released") is True)

    def _listed_version(self, name: str, version: Version) -> Mapping[str, Any] | None:
        listed = self.listed or {}
        library = listed.get(name)
        versions = library.get("versions") if isinstance(library, Mapping) else None
        entry = versions.get(str(version)) if isinstance(versions, Mapping) else None
        return entry if isinstance(entry, Mapping) else None

    def hash_changes(self, name: str, version: Version) -> list[str]:
        """What no longer matches a released version's fingerprint in the list, each line
        naming a library's version by its place too (`said`); empty when it verifies, or
        the version is not released."""
        entry = self._listed_version(name, version)
        if not entry or entry.get("released") is not True:
            return []
        recorded = entry.get("hash")
        if not isinstance(recorded, Mapping):
            return ["the list keeps no fingerprint of it"]
        folder = self.folders.get(name, {}).get(version)
        if folder is None:
            return ["the project no longer holds its folder"]
        return fingerprint.verify(
            recorded,
            "library-version",
            said=self.said,
            library=name,
            version=str(version),
            folder=folder,
            files=self.files(name, version),
        )

    def changed(
        self, name: str, version: Version, changes: Sequence[str], restored: Collection[str]
    ) -> Finding:
        """The finding on a released version that no longer matches what was released, by
        its `hash_changes`. `restored` is as `findings` takes it."""
        label = f"{name}@{version}"
        return Finding(
            "library-changed",
            FAILS,
            f"{self.said(name, version)} no longer matches what was released: "
            + "; ".join(changes),
            file=self.where(name, version),
            library=label,
            fix=f"run `pkit visual add {name}`, which restores it as released"
            if label in restored
            else "restore the version folder as it was released",
        )

    def findings(self, restored: Collection[str] = ()) -> list[Finding]:
        """What is wrong with the library folder and its list (DEC-003 point 9): a version
        the list does not name or the folder does not hold, a version the capability
        cannot read, and a released version that changed. `restored` names, by label, each
        released version the command that brings a shipped library in restores, so its
        `library-changed` names that command (`copies.compare`, DEC-013 point 6)."""
        found: list[Finding] = self.unplaced_findings()
        file = self.list_path
        for stray in self.strays:
            found.append(
                Finding(
                    "library-folder",
                    FAILS,
                    f"`{stray}` is not a version folder `X.Y.Z`",
                    file=stray,
                    fix="name the folder after the version its `library.yaml` gives",
                )
            )
        try:
            listed = self.listed
        except LibraryError as exc:
            return [*found, Finding("list-unreadable", FAILS, str(exc), file=file)]
        if listed is None:
            if self.folders:
                found.append(
                    Finding(
                        "list-missing",
                        FAILS,
                        "the library folder holds versions but no list of them",
                        file=file,
                        fix=f"write {file}, naming each library's source and versions",
                    )
                )
            return found
        found.extend(self._places_listed(listed))
        for name in self.names():
            for version in self.versions(name):
                where = self.where(name, version)
                label = f"{name}@{version}"
                said = self.said(name, version)
                if self._listed_version(name, version) is None:
                    found.append(
                        Finding(
                            "version-unlisted",
                            FAILS,
                            f"the list does not name {said}, which the library folder holds",
                            file=file,
                            where=f"libraries.{name}.versions",
                            fix=f"add {version} under `libraries.{name}.versions`",
                        )
                    )
                fault = self.file_fault(name, version)
                newer = None if fault is not None else self.needs_newer(name, version)
                if fault is not None:
                    found.append(
                        Finding(
                            "library-unreadable",
                            FAILS,
                            f"the installed capability cannot read {said}: {fault}",
                            file=f"{where}/library.yaml",
                            library=label,
                        )
                    )
                elif newer is not None:
                    # The number is no fault in the version, so the finding names no
                    # version, which a released one would give to its releaser: the project
                    # corrects it, released or not (DEC-014 point 5, DEC-002 point 7).
                    found.append(
                        Finding(
                            "library-unreadable",
                            FAILS,
                            f"the installed capability cannot read {said}: {newer}",
                            file=f"{where}/library.yaml",
                            fix=f"upgrade the capability, or take {said} out of the library "
                            f"folder and off the list once no lock names it",
                            who=PROJECT,
                        )
                    )
                changes = self.hash_changes(name, version)
                if changes:
                    found.append(self.changed(name, version, changes, restored))
        unplaced = {label for label in self.unplaced.values() if label is not None}
        for name, library in listed.items():
            versions = library.get("versions") if isinstance(library, Mapping) else None
            for text in versions or {}:
                try:
                    version = Version.parse(text)
                except ValueError:
                    continue
                if version not in self.folders.get(name, {}) and (name, text) not in unplaced:
                    found.append(
                        Finding(
                            "version-missing",
                            FAILS,
                            f"the list names {self.said(name, text)}, which the library folder "
                            f"does not hold",
                            file=file,
                            where=f"libraries.{name}.versions.{text}",
                            fix="restore the version's folder, or take it off the list",
                        )
                    )
        return found

    def unplaced_findings(self) -> list[Finding]:
        """What the location holds that no command reads, since it lies at no library's place
        (DEC-084 point 1): a version folder of the earlier layout or of none, which asks the
        project for attention, as a folder the migration leaves does (point 7), and is
        `library-both` where its library's place holds that version too (`both_places`); a
        library that lies at a second place; and a version folder whose library no file
        names. Each command that reads the libraries names them, so a person learns why a
        version they see is not drawn."""
        found = []
        for folder, label in self.unplaced.items():
            both = self._held_too(label)
            if both is not None:
                found.append(both_places(folder, *both))
                continue
            named = f", {label[0]}@{label[1]}," if label is not None else ""
            found.append(
                Finding(
                    "library-unplaced",
                    ATTENTION,
                    f"`{folder}`{named} lies at no library's place, so no command reads it: "
                    f"a library's versions lie at `<owner>/<kind word>/<version>/` in the "
                    f"library folder",
                    file=folder,
                    fix=f"run `{PLACE_COMMAND}`, which moves a library folder of the earlier "
                    f"layout to its place, and move by hand a folder it leaves",
                    who=PROJECT,
                )
            )
        for name, at in self.twice.items():
            shown = ", ".join(f"`{place}`" for place in at)
            found.append(
                Finding(
                    "library-twice",
                    FAILS,
                    f"`{name}` lies at {shown}, and a library lies at one place: the "
                    f"commands read it at `{at[0]}` alone",
                    file=f"{self.location}/{FOLDER}/{at[1]}",
                    fix=f"keep `{name}`'s versions at one place",
                )
            )
        for folder in self.unnamed:
            found.append(
                Finding(
                    "library-unreadable",
                    FAILS,
                    f"no file names the library of `{folder}`: the versions at its place name "
                    f"more than one library, and none is named after its last owner",
                    file=f"{folder}/library.yaml",
                    fix="give the library's name in its `library.yaml`",
                )
            )
        return found

    def _held_too(self, label: tuple[str, str] | None) -> tuple[str, str, places.Place] | None:
        """For a version folder at no place that the library and version `label` names, where
        the location holds that version at the library's place too: the library, the version
        and its place; else None."""
        if label is None:
            return None
        name, text = label
        try:
            version = Version.parse(text)
        except ValueError:
            return None
        if version not in self.folders.get(name, {}):
            return None
        return name, text, self.places[name]

    def _places_listed(self, listed: Mapping[str, Any]) -> list[Finding]:
        """Each library the list gives a place, which only the record of releases of a
        library the capability ships names: the folders give a library's place in a
        location (DEC-084 point 5)."""
        return [
            Finding(
                "list-place",
                FAILS,
                f"the list gives {self.said(name)} a place, which the folders give in a "
                f"location: only the record of releases of a library the capability ships "
                f"names one",
                file=self.list_path,
                where=f"libraries.{name}.place",
                fix=f"take `place` out of `libraries.{name}`",
            )
            for name, library in listed.items()
            if isinstance(library, Mapping) and "place" in library
        ]


def both_places(folder: str, name: str, version: str, place: places.Place) -> Finding:
    """A version found both at no place, at `folder`, and at its library's place, as a run of
    the migration leaves one it would move onto a version already there (DEC-084 point 7):
    it asks the project for attention, since only a person tells which to keep."""
    return Finding(
        "library-both",
        ATTENTION,
        f"{places.said(f'{name}@{version}', place)} lies both at its library's place, which the "
        f"commands read, and at `{folder}`, which no command reads",
        file=folder,
        fix=f"keep the version at `{place}` once it holds what you mean, and take `{folder}` out",
        who=PROJECT,
    )


def unplaced_said(held: Held) -> list[str]:
    """What a command that reads the libraries says of what it reads none of, since it lies
    at no library's place (`Held.unplaced_findings`), a line each, as a command says a
    finding: so a person learns why a version they see is not drawn."""
    return [
        f"{finding.level}: {finding.file}: "
        + " — ".join(part for part in (finding.message, finding.fix) if part)
        for finding in held.unplaced_findings()
    ]


def _library_at(place: places.Place, given: set[str]) -> str | None:
    """The library that lies at `place`, whose versions' `library.yaml` name `given`: the
    one they name; where they name none or more than one, its last owner's name, where that
    is a name and among them; else None."""
    if len(given) == 1:
        (name,) = given
        return name
    owner = place.owners[-1]
    if is_name(owner) and (not given or owner in given):
        return owner
    return None


def _name_in(folder: Path) -> str | None:
    """The library's name the `library.yaml` of the version folder `folder` gives, or None
    where it cannot be read or gives none."""
    try:
        data = read_yaml(folder / "library.yaml")
    except ReadError:
        return None
    name = data.get("name") if isinstance(data, Mapping) else None
    return name if is_name(name) else None


def _label_in(folder: Path) -> tuple[str, str] | None:
    """The library and version the version folder `folder` holds, by its `library.yaml`'s
    name and its own, or None where that file gives no name."""
    name = _name_in(folder)
    return (name, folder.name) if name is not None else None


# --- a shipped library --------------------------------------------------------------------------


def shipped_names(folder: Path | None = None) -> list[str]:
    """The libraries the capability ships, in name order, read from their versions being
    built alone: each folder of `folder`, `SHIPPED_LIBRARIES` unless given, that holds a
    `library.yaml`."""
    folder = SHIPPED_LIBRARIES if folder is None else folder
    if not folder.is_dir():
        return []
    return sorted(path.name for path in folder.iterdir() if (path / "library.yaml").is_file())


# --- the lock -----------------------------------------------------------------------------------


def readable(held: Held, name: str, line: int | None = None) -> tuple[list[Library], list[str]]:
    """The versions of `name` the project holds that the installed capability reads, the
    newest first, within the major `line` where one is given; and why it cannot read each
    other version of that line. The lock's search and the choice of the versions a library
    is checked alone with both take a library's versions through it."""
    found, unread = [], []
    for version in held.versions(name):
        if line is not None and version.major != line:
            continue
        why = held.unreadable(name, version)
        if why is None:
            found.append(held.library(name, version))
        else:
            unread.append(f"{held.said(name, version)}: {why}")
    return found, unread


def newest_of_majors(held: Held, library: Library) -> dict[str, Library]:
    """The versions `library` is checked alone with (DEC-005 point 7, DEC-008 point 1), by
    name: itself, the newest version the project holds of the major it names of each
    library it builds on, and so on for what those build on, each through `readable`.

    Raises MajorsConflict where two of them build on two majors of one library, such as a
    brand and its base, or one builds on `library` at another major than its own; and
    LockRefused where the project holds no version of a major one of them names that the
    installed capability reads."""
    said = held.said
    chosen: dict[str, Library] = {library.name: library}
    named: dict[str, tuple[int, str]] = {
        library.name: (library.version.major, said(library.name, library.version))
    }
    pending = [library]
    while pending:
        current = pending.pop(0)
        by_current = said(current.name, current.version)
        for need in current.builds_on:
            if need.name in named:
                major, by = named[need.name]
                if major != need.major:
                    first = (
                        f"{by} is of major {major}"
                        if need.name == library.name
                        else f"{by} builds on {said(need.name)} {major}"
                    )
                    raise MajorsConflict(
                        f"no versions fit: {first}, and {by_current} builds on "
                        f"{said(need.name)} {need.major}"
                    )
                continue
            named[need.name] = (need.major, by_current)
            found, unread = readable(held, need.name, need.major)
            if not found:
                reasons = f" ({'; '.join(unread)})" if unread else ""
                raise LockRefused(
                    f"{by_current} builds on {said(need.name)} {need.major}, of which the project "
                    f"holds no version the installed capability reads{reasons}"
                )
            chosen[need.name] = found[0]
            pending.append(found[0])
    return {name: chosen[name] for name in sorted(chosen)}


#: What holds a version back from a proposed move, beside a misfit, each a `Reason.rule`
#: (DEC-019 point 7): it is not released; it is of a later major, or builds on a later major
#: of a library the lock holds; or the installed capability cannot read it.
NOT_RELEASED = "not-released"
LATER_MAJOR = "later-major"
UNREADABLE = "unreadable"

#: What holds back a version the search tried, where none of those rules says why: what it
#: builds on fits nothing the search could take with it. The search gives its own words.
NO_FIT = "no-fit"


@dataclass(frozen=True)
class Reason:
    """Why a search held a version back: `rule` says which kind of reason it is, and `said`
    says it in words."""

    rule: str
    said: str


@dataclass(frozen=True)
class Misfit(Reason):
    """One reason a whole combination of versions does not fit a piece as its lock does
    (DEC-003 point 8). `rule` is `clash`: an item carries a key that both its component and
    its list declare, where it does not under the lock (DEC-010 point 2). Or it is `end`:
    an end of a tie that the lock finds would not be found (DEC-011 point 4). `said` names
    the item and the key, or the tie and the end. `implicates` names the libraries whose
    versions decide it."""

    implicates: frozenset[str]


#: The judgement of a whole combination of versions, by library: what makes it not fit the
#: piece, nothing where it fits. The pipeline builds it (`pipeline.Fit`), so this module
#: reads no piece and no component.
Judge = Callable[[Mapping[str, Library]], Sequence[Misfit]]


@dataclass(frozen=True)
class HeldBack:
    """A version the search held back, newer than the one it chose of its library, with
    why: what made the first combination judged with it, that implicated it, not fit, or,
    for a proposed move, each other reason that holds. It names the version, since one the
    installed capability cannot read gives no `Library`, and `said` names it as a message
    does, by its place too (DEC-084 point 4)."""

    name: str
    version: Version
    reasons: tuple[Reason, ...]
    said: str = ""

    @property
    def label(self) -> str:
        return f"{self.name}@{self.version}"

    @property
    def shown(self) -> str:
        """The version as a message names it: by its place too, where the search said it."""
        return self.said or self.label


@dataclass(frozen=True)
class Moved:
    """The lock a search gives, and what it states of it: each version it held back; each
    library it moved below the version the lock named, in words; where it stopped at its
    bound of combinations judged and kept the lock, that, in words; and each clash or lost
    end that versions a person named go past, as those records state one (`propose_lock`)."""

    lock: dict[str, str]
    held_back: tuple[HeldBack, ...] = ()
    below: tuple[str, ...] = ()
    kept: str = ""
    past: tuple[Misfit, ...] = ()


def move_lock(
    held: Held,
    roots: Iterable[str],
    lock: Mapping[str, str] | None = None,
    *,
    pinned: bool = False,
    judge: Judge | None = None,
) -> Moved:
    """The lock a render writes for a piece that names the libraries `roots` (its top's
    library, its brand, every library its content uses), with what they build on.

    A draft's lock moves to the newest combination that fits within the lines `lock`
    names; a first lock, or a library the lock does not name yet, takes the newest version
    of any major. `judge`, where given, judges each whole combination the search reaches,
    and the search holds back one that does not fit (`_Search`). A pinned draft's lock is
    returned as it is once it is checked, and never judged.

    Raises LockRefused, naming the conflict or what the project lacks, or the libraries the
    search was choosing where it stops at its bound of versions tried (`SEARCH_STEPS`).
    Past its bound of combinations judged (`SEARCH_JUDGED`), it keeps the lock, with the
    newest version that fits of each library the lock does not name yet, and says so."""
    roots = sorted(set(roots))
    if pinned:
        return Moved(_checked_pinned(held, roots, lock))
    return _searched(_Search(held, lock or {}, judge), roots)


def propose_lock(
    held: Held,
    roots: Iterable[str],
    lock: Mapping[str, str] | None = None,
    *,
    names: Iterable[str] = (),
    unreleased: bool = False,
    judge: Judge | None = None,
) -> Moved:
    """The lock a person's move proposes for a piece that names the libraries `roots`, with
    what they build on (DEC-019 point 7).

    With no `names`, the search works as a draft's render does (`move_lock`), among released
    versions alone unless `unreleased`, and `Moved.held_back` gives each newer version it did
    not take, with why.

    Each of `names` is `<library>@<version>`, the form `pkit visual add` takes. The lock takes
    what is named, which may lie below it, and only what that needs: a library the name leaves
    alone keeps the version the lock names, and a library it needs moves within the lock's
    major. So `Moved.held_back` is empty, since nothing was held back. `judge`, where given,
    judges the lock found once and moves nothing: `Moved.past` gives each clash or lost end.

    `unreleased` lets the lock hold a version not yet released, as a pinned draft's look ahead
    may, and as a hand may move a pinned draft's or written code's lock, which a published
    piece's move may not (DEC-003 point 8, DEC-019 points 5 and 8).

    Raises LockRefused, naming the fault: a list that cannot be read, a name `_named` refuses
    or the piece does not use, a new major a name needs that nothing names, and all that
    `move_lock` refuses. Past the bound of combinations judged, it keeps the lock, as
    `move_lock` does."""
    try:
        _ = held.listed
    except LibraryError as exc:
        raise LockRefused(str(exc)) from exc
    named = _named(held, names, unreleased)
    search = _Search(
        held, lock or {}, judge, released_only=not unreleased, named=named, proposed=True
    )
    moved = _searched(search, sorted(set(roots)))
    unused = sorted(set(named) - set(moved.lock))
    if unused:
        listed = ", ".join(held.said(name) for name in unused)
        raise LockRefused(f"the piece does not use {listed}, so no lock of it names one")
    return moved


def _named(held: Held, names: Iterable[str], unreleased: bool) -> dict[str, Version]:
    """The version each of `names` names, by library, each `<library>@<version>`, the
    library by its name or its place (DEC-084 point 4). Raises LockRefused for a name of
    another form, a place that holds no library, two versions of one library, a version the
    project does not hold, one the installed capability cannot read, and, unless
    `unreleased`, one not released."""
    named: dict[str, Version] = {}
    for text in names:
        given, _, number = text.partition("@")
        try:
            version = Version.parse(number)
        except ValueError as exc:
            raise LockRefused(f"`{text}` is no `<library>@<version>`") from exc
        try:
            name = held.name_of(places.library_reference(given))
        except places.Unresolved as exc:
            raise LockRefused(f"`{text}`: {exc}: {exc.fix}") from exc
        said = held.said(name, version)
        if named.setdefault(name, version) != version:
            raise LockRefused(
                f"{held.said(name)} is named at {named[name]} and at {version}: a lock holds one "
                f"version of each library"
            )
        if version not in held.folders.get(name, {}):
            raise LockRefused(f"the project does not hold {said}: bring it in")
        why = held.unreadable(name, version)
        if why is not None:
            raise LockRefused(f"{said} cannot be read: {why}")
        if not unreleased and not held.released(name, version):
            raise LockRefused(f"{said} is not released, and this move takes released versions")
    return named


def _searched(search: _Search, roots: list[str]) -> Moved:
    """The lock `search` finds for `roots`, with what it states. Raises LockRefused, as
    `move_lock` says."""
    kept = ""
    try:
        try:
            found = search.run(roots)
        except _Bounded as bounded:
            named = ", ".join(search.held.said(name) for name in bounded.choosing)
            kept = (
                f"the search for versions that fit together stopped at its bound, "
                f"{SEARCH_JUDGED} combinations judged, choosing among those of {named}: the "
                f"lock is kept, with the newest version that fits of each library it does not "
                f"name yet; move the lock by hand, or take the versions no piece needs out of "
                f"the library folder"
            )
            search = _Search(
                search.held,
                search.lock,
                released_only=search.released_only,
                proposed=search.proposed,
            )
            found = search.run(roots, fixed=True)
    except _Stopped as stopped:
        named = ", ".join(search.held.said(name) for name in stopped.choosing)
        raise LockRefused(
            f"the search for versions that fit together stopped at its bound, "
            f"{SEARCH_STEPS} versions tried, choosing among those of {named}: name the "
            f"line of each in the lock, or take the versions no piece needs out of the "
            f"library folder"
        ) from None
    if found is None:
        raise LockRefused(search.conflict or "no versions the project holds fit together")
    return Moved(
        {name: str(found[name].version) for name in sorted(found)},
        search.held_back(found),
        search.below(found),
        kept,
        search.past,
    )


class _Stopped(Exception):
    """A search for a lock that reached its bound of versions tried; `choosing` names the
    libraries it had reached, in name order."""

    def __init__(self, choosing: Sequence[str]) -> None:
        super().__init__(", ".join(choosing))
        self.choosing = tuple(choosing)


class _Bounded(_Stopped):
    """A search for a lock that reached its bound of combinations judged."""


class _Search:
    """The newest combination that fits, within `SEARCH_STEPS` versions tried and
    `SEARCH_JUDGED` combinations judged.

    - **One order.** It chooses the libraries in one order: the piece's own in name order,
      then each library one of them builds on, as it reaches them. It tries each library's
      versions newest first.
    - **What fits.** A combination fits where no two of its versions build on two majors of
      one library, and the judgement, where one is given, finds nothing in it (`Judge`).
    - **Backing off.** Where a choice fails, the search backs off the library it chose
      last. Where a whole combination does not fit the judgement, it backs off first the
      library it chose last among those the judgement implicates, and chooses each library
      after that one again, from its newest. A judgement that implicates no library of the
      combination is backed off as any other failure is.
    - **Never below the lock first.** A library the lock names first takes only the
      version the lock names, or a newer one, where the project holds that version and the
      installed capability reads it. Only where no combination fits so does the search
      take any version of its line. `below` names each library it then moved below the
      version the lock named. Past the bound of combinations judged, a library the lock
      names takes only that version (`fixed`).
    - **Released versions alone.** With `released_only`, it takes no version not yet released,
      the one the lock names included.
    - **A proposed move.** With `proposed`, it says each reason it held back a newer version,
      not only a misfit, and only a name moves the lock to another major (`propose_lock`).
    - **Versions named.** A library in `named` takes that version alone, of any major. Each
      other library the lock names tries that version first, so it moves only where what is
      named needs it to, and never past its line. A whole combination is the lock, judged
      once to say what it goes past (`past`), and nothing is held back.

    `_step` returns the combination found, or the libraries whose choice another try may
    mend: those the judgement implicated, every library chosen where a choice failed, and
    each library that builds on one whose versions all failed."""

    def __init__(
        self,
        held: Held,
        lock: Mapping[str, str],
        judge: Judge | None = None,
        *,
        released_only: bool = False,
        named: Mapping[str, Version] | None = None,
        proposed: bool = False,
    ) -> None:
        self.held = held
        self.lock = lock
        self.judge = judge
        self.released_only = released_only
        self.named = named or {}
        self.proposed = proposed
        self.past: tuple[Misfit, ...] = ()
        self.conflict: str | None = None
        self._last = ""
        self.steps = 0
        self.judged = 0
        self.reached: set[str] = set()
        self.floors = False
        self.fixed = False
        self._misfits: dict[tuple[str, Version], tuple[Misfit, ...]] = {}
        self._unfit: dict[tuple[str, Version], str] = {}

    def _note(self, conflict: str) -> None:
        self._last = conflict
        if self.conflict is None:
            self.conflict = conflict

    def _crossing(self, label: str, name: str, major: int) -> str | None:
        """Why `label`, which builds on `name` at `major`, stands against what a proposed
        move holds of `name`: a version named, or another major than the lock's, which only
        a name takes (DEC-019 point 7). None where neither says why, as in a draft's search."""
        said = self.held.said
        if name in self.named:
            return (
                f"{label} builds on {said(name)} {major}, and {said(name, self.named[name])} is "
                f"named"
            )
        if self.proposed and name in self.lock:
            return (
                f"{label} builds on {said(name)} {major}, and the lock names "
                f"{said(name, self.lock[name])}: only a name moves a lock to another major"
            )
        return None

    def _locked(self, name: str) -> Version | None:
        """The version the lock names of `name`, where the project holds it and the
        installed capability reads it; else None."""
        try:
            version = Version.parse(self.lock.get(name))
        except ValueError:
            return None
        if version not in self.held.folders.get(name, {}):
            return None
        return version if self.held.unreadable(name, version) is None else None

    def floor(self, name: str) -> Version | None:
        """The version the lock names of `name`, where the search may take it: it is
        `_locked`, and released where the search takes released versions alone; else None."""
        version = self._locked(name)
        if version is None or (self.released_only and not self.held.released(name, version)):
            return None
        return version

    def candidates(self, name: str) -> list[Library]:
        held = self.held
        if name in self.named:
            return [held.library(name, self.named[name])]
        if not held.versions(name):
            self._note(f"the project holds no version of {held.said(name)}: bring it in")
            return []
        line: int | None = None
        if name in self.lock:
            try:
                line = Version.parse(self.lock[name]).major
            except ValueError:
                self._note(
                    f"the lock names `{name}: {self.lock[name]}` of {held.said(name)}, which is no "
                    f"version"
                )
                return []
        found, unread = readable(held, name, line)
        if self.released_only:
            found = [library for library in found if held.released(name, library.version)]
        floor = self.floor(name)
        if floor is not None and (self.floors or self.fixed):
            found = [
                library
                for library in found
                if library.version == floor or (library.version > floor and not self.fixed)
            ]
        if floor is not None and self.named:
            found.sort(key=lambda library: library.version != floor)
        if not found:
            within = f" of major {line}, the line the lock names" if line is not None else ""
            reasons = f" ({'; '.join(unread)})" if unread else ""
            kind = "released version" if self.released_only else "version"
            self._note(
                f"the project holds no {kind} of {held.said(name)}{within} that the installed "
                f"capability reads{reasons}"
            )
        return found

    def run(self, roots: list[str], *, fixed: bool = False) -> dict[str, Library] | None:
        """The combination found, or None where none fits: first with each library the lock
        names at or above that version, then, where none fits so, with any version of its
        line. With `fixed`, each takes that version alone. Raises _Stopped at the bound of
        versions tried, and _Bounded at the bound of combinations judged."""
        if fixed:
            self.fixed = True
        elif any(self.floor(name) is not None for name in self.lock):
            self.floors = True
            found = self._step({}, list(roots))
            self.floors = False
            if isinstance(found, dict):
                return found
            self.conflict = None
        found = self._step({}, list(roots))
        return found if isinstance(found, dict) else None

    def _step(
        self, chosen: dict[str, Library], pending: list[str]
    ) -> dict[str, Library] | frozenset[str]:
        if not pending:
            return self._judged(chosen)
        self.reached.update(pending)
        name, rest = pending[0], pending[1:]
        # A failure at this library that a choice of any library before it may mend.
        before = frozenset(chosen)
        said = self.held.said
        wanted = {
            (said(library.name, library.version), need.major)
            for library in chosen.values()
            for need in library.builds_on
            if need.name == name
        }
        majors = {major for _, major in wanted}
        if len(majors) > 1:
            listed = ", ".join(
                f"{label} builds on {said(name)} {major}" for label, major in sorted(wanted)
            )
            self._note(f"no lock fits: {listed}, and a piece locks one version of each library")
            return before
        candidates = self.candidates(name)
        fitting = [
            library for library in candidates if not majors or library.version.major in majors
        ]
        if candidates and not fitting:
            (label, major), *_ = sorted(wanted)
            self._note(
                self._crossing(label, name, major)
                or f"{label} builds on {said(name)} {major}, of which the project holds no version "
                f"that fits"
            )
        if not fitting:
            return before
        mend: set[str] = set()
        for library in fitting:
            self.steps += 1
            if self.steps > SEARCH_STEPS:
                raise _Stopped(sorted(self.reached))
            clash = next(
                (
                    need
                    for need in library.builds_on
                    if need.name in chosen and chosen[need.name].version.major != need.major
                ),
                None,
            )
            if clash is not None:
                by = said(library.name, library.version)
                other = chosen[clash.name]
                self._note(
                    self._crossing(by, clash.name, clash.major)
                    or f"no lock fits: {by} builds on {said(clash.name)} {clash.major}, but "
                    f"{said(other.name, other.version)} is in the lock"
                )
                self._unfit[name, library.version] = self._last
                mend |= before
                continue
            added = sorted(
                {
                    need.name
                    for need in library.builds_on
                    if need.name not in chosen and need.name not in rest and need.name != name
                }
            )
            found = self._step({**chosen, name: library}, rest + added)
            if isinstance(found, dict):
                return found
            if name not in found:
                return found  # no other version of this library mends what failed
            self._unfit[name, library.version] = self._last
            mend |= found - {name}
        # Every version failed: a library that builds on this one decides which fit.
        mend |= {
            other
            for other, library in chosen.items()
            if any(need.name == name for need in library.builds_on)
        }
        return frozenset(mend)

    def _judged(self, chosen: dict[str, Library]) -> dict[str, Library] | frozenset[str]:
        """A whole combination, judged where a judgement is given: itself where it fits,
        else the libraries the judgement implicates, each of whose versions keeps the
        misfits that implicate it, the first time a combination with it does not fit. Where
        versions are named it is itself in any case, and what the judgement finds is what
        they go past."""
        if self.judge is None:
            return chosen
        if self.named:
            self.past = tuple(self.judge(chosen))
            return chosen
        self.judged += 1
        if self.judged > SEARCH_JUDGED:
            raise _Bounded(sorted(self.reached))
        misfits = list(self.judge(chosen))
        if not misfits:
            return chosen
        labels = ", ".join(self.held.said(name, chosen[name].version) for name in sorted(chosen))
        self._note(f"no versions fit together under which {misfits[0].said}: {labels}")
        implicated: set[str] = set()
        for name in sorted(chosen):
            mine = tuple(misfit for misfit in misfits if name in misfit.implicates)
            if mine:
                implicated.add(name)
                self._misfits.setdefault((name, chosen[name].version), mine)
        return frozenset(implicated or chosen)

    def held_back(self, found: Mapping[str, Library]) -> tuple[HeldBack, ...]:
        """Each version newer than the one chosen of its library that the search says why it
        held back (`_why`), by library and the newest first. Where versions are named there
        is none: a library the name left alone was not held back."""
        if self.named:
            return ()
        held = []
        for name in sorted(found):
            for version in self.held.versions(name):
                if version > found[name].version:
                    why = self._why(name, version, found)
                    if why:
                        said = self.held.said(name, version)
                        held.append(HeldBack(name, version, why, said))
        return tuple(held)

    def _why(self, name: str, version: Version, found: Mapping[str, Library]) -> tuple[Reason, ...]:
        """Why the search did not take a version newer than the one chosen of its library. A
        draft's search says only what a misfit held back. A proposed move's says what a
        misfit held back, else what failed where the search tried the version, else each
        reason that kept it from trying it, its not being released among them where the
        search takes released versions alone. Past the bound of combinations judged no reason
        may hold, and `Moved.kept` says why the lock stayed."""
        key = (name, version)
        misfits = self._misfits.get(key, ())
        if misfits or not self.proposed:
            return misfits
        if key in self._unfit:
            needs = self.held.library(name, version).builds_on
            later = any(
                need.name in found and need.major > found[need.name].version.major for need in needs
            )
            return (Reason(LATER_MAJOR if later else NO_FIT, self._unfit[key]),)
        reasons = []
        unread = self.held.unreadable(name, version)
        if unread is not None:
            reasons.append(Reason(UNREADABLE, unread))
        if self.released_only and not self.held.released(name, version):
            reasons.append(Reason(NOT_RELEASED, "it is not released"))
        taken = found[name].version.major
        if version.major > taken:
            said = f"it is of major {version.major}, and the move stays within major {taken}"
            reasons.append(Reason(LATER_MAJOR, said))
        return tuple(reasons)

    def below(self, found: Mapping[str, Library]) -> tuple[str, ...]:
        """Each library chosen below the version the lock names, in words, with why, other
        than a library a person named at that version."""
        said = []
        for name in sorted(found):
            if name in self.named:
                continue
            try:
                locked = Version.parse(self.lock.get(name))
            except ValueError:
                continue
            version = found[name].version
            if version >= locked:
                continue
            if self.floor(name) is not None:
                why = "no versions at or above those the lock names fit together"
            elif self._locked(name) is not None:
                why = f"{locked} is not released"
            else:
                why = f"the project holds no version {locked} that the installed capability reads"
            said.append(
                f"{self.held.said(name)} moves below {locked}, the version the lock named, to "
                f"{version}: {why}"
            )
        return tuple(said)


@dataclass(frozen=True)
class Newer:
    """What is newer than the version a lock names of a library: the newest released version
    the installed capability reads of the lock's major, and of a later major, each None where
    the project holds none."""

    name: str
    locked: Version
    within: Version | None
    later: Version | None


def newer_than(held: Held, lock: Mapping[str, str]) -> list[Newer]:
    """Each library `lock` names, in name order, of which the project holds a newer released
    version the installed capability reads, of any major (DEC-003 point 9, DEC-019 point 8).
    It reads the list and each version's `library.yaml`, and judges no fit, so it names a
    version no move takes by default too. A version not released, one the capability cannot
    read, and an entry of the lock that is no version give nothing."""
    found = []
    for name, text in sorted(lock.items()):
        try:
            locked = Version.parse(text)
        except ValueError:
            continue
        newer = [
            version
            for version in held.versions(name)
            if version > locked
            and held.released(name, version)
            and held.unreadable(name, version) is None
        ]
        within = next((version for version in newer if version.major == locked.major), None)
        later = next((version for version in newer if version.major > locked.major), None)
        if newer:
            found.append(Newer(name, locked, within, later))
    return found


def _checked_pinned(held: Held, roots: list[str], lock: Mapping[str, str] | None) -> dict[str, str]:
    """A lock that stays, a pinned draft's or a final or published piece's, checked: it
    names every library the piece needs, each a version the project holds and the capability
    reads, fitting together. Each library's own entry is checked before whether the entries
    fit, so a refusal names the plainer fault."""
    if not lock:
        raise LockRefused("the piece is pinned but has no lock yet: unpin it for its first render")
    pending, seen = list(roots), set()
    needs: list[tuple[str, Version, BuildsOn]] = []
    while pending:
        name = pending.pop(0)
        if name in seen:
            continue
        seen.add(name)
        if name not in lock:
            raise LockRefused(
                f"the piece needs {held.said(name)}, which the lock does not name: move the lock "
                f"on purpose"
            )
        try:
            version = Version.parse(lock[name])
        except ValueError as exc:
            raise LockRefused(
                f"the lock names `{name}: {lock[name]}` of {held.said(name)}, which is no version"
            ) from exc
        if version not in held.folders.get(name, {}):
            raise LockRefused(
                f"the lock names {held.said(name, version)}, which the project does not hold: "
                f"restore it"
            )
        why = held.unreadable(name, version)
        if why is not None:
            raise LockRefused(
                f"the lock names {held.said(name, version)}, which cannot be read: {why}"
            )
        for need in held.library(name, version).builds_on:
            needs.append((name, version, need))
            pending.append(need.name)
    for name, version, need in needs:
        locked = Version.parse(lock[need.name])
        if locked.major != need.major:
            raise LockRefused(
                f"the lock does not fit: {held.said(name, version)} builds on "
                f"{held.said(need.name)} {need.major}, but the lock names "
                f"{held.said(need.name, locked)}"
            )
    return dict(lock)
