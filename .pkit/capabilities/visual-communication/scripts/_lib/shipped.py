"""The libraries the capability ships: the version being built of each, its released
versions and its record, and the history that says when a release could be made
(visual-communication DEC-013 points 1 to 4).

**The layout** of the capability's folder, for each library it ships:

- **The version being built,** `libraries/<library>/`, under a name that names no
  version: the one version every change to the library goes into (DEC-013 point 2). The
  libraries the capability ships are read from these alone (`libraries.shipped_names`).
- **Each released version,** whole, as it was released, in a place of its own,
  `releases/<library>/<version>/`. Its release adds the place, and nothing later
  renames, removes or changes a file of it.
- **The library's record,** `releases/<library>/releases.yaml`, a file of the format
  `libraries` that holds the one library: the place it lies at in a project's library
  folder, under `standard` (`place`, DEC-084 point 2), written once, at its first release,
  from its kind (`first_place`); `source: {kind: shipped}`; and each released version as
  the location's list keeps one, `{released: true, hash: <fingerprint>}` (DEC-003 point
  4). So the command that brings the library in copies the entry as it is. The hash is
  the fingerprint, form 1, over every file of the released place, the `library.yaml` that
  names the release it needs included (`entry_of`). A library with no released version
  has no record.

The released places and the record lie outside the place of the version being built, and
each library's apart from every other's, under its own name. So a release touches no file
of the version being built, the look at its history sees only changes to it, and the
releases of two libraries meet nowhere.

**The reader**, `read`, gives each library the capability ships (`Shipped`): its version
being built, each released version with its place and its hash (`Released`), and the
newest released version of each major. It reads the record as it finds it, and names
what does not match it (`Shipped.problems`, `strays`).

**The writer**, `plan_release` then `write_release`, releases a library's version being
built as it stands (DEC-013 points 2 and 3): its files copied to its released place, the
release it needs written in its `library.yaml` there, and its entry added to the record,
with its hash over every file of the place, the release it needs included. It writes no
other file of the capability's folder. The release of a version is the one command that
writes the folder, and only where the capability is authored (`synced_copy`, DEC-002
point 9).

**The history** of the repository the capability is authored in, read with git:

- `release_change`: the release step's change that wrote a version of the capability,
  the change on HEAD's first-parent line that added the changelog's entry for that
  version, which the release step tags inline as `**visual-communication X.Y.Z**`. Never
  a tag, since a release that moves only components is not tagged, and never a change
  that stamped the number by hand, since only the release step writes the changelog.
- `changes_to`: each change to a place between two changes, read with
  `--full-history`, so a change and its take-back on one side of a merge are not pruned.
- `brought_in`: the change that brings a released version in, the last change on HEAD's
  first-parent line that added its place. A place taken back and released again is read
  from its last release.
- `numbers_carried`: the number the version being built carried at each release, each
  change on HEAD's first-parent line that wrote the changelog.
- `held_at`, whether the tree at a change holds a file; `uncommitted`, what the working
  tree changes in a place since HEAD.

Each raises HistoryMissing where the history is not at hand: git cannot be run, the
folder holds no repository, or the clone is shallow, so a change it needs may lie beyond
it; or a change it is given is not in the history. HistoryRefused, which HistoryMissing
is a kind of, says the history at hand cannot answer otherwise.
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Any

from _lib import fingerprint, location, places, records
from _lib.files import FORMAT, Change, schema_of
from _lib.libraries import (
    SHIPPED_LIBRARIES,
    Library,
    LibraryError,
    Version,
    read_library,
    release_of,
    shipped_names,
)
from _lib.reading import ReadError, load_yaml, read_yaml
from _lib.root import CAPABILITY, SHIPPED

#: The folder of the capability that holds the version being built of each library.
BEING_BUILT = SHIPPED_LIBRARIES.name

#: The folder of the capability that holds the released versions and the records.
RELEASES = "releases"

#: A library's record, within `releases/<library>/`.
RECORD = "releases.yaml"

#: The changelog the release step writes, relative to the repository's top.
CHANGELOG = "CHANGELOG.md"

#: The capability's own checks of the versions it ships, relative to the repository's top
#: (DEC-013 point 6). A version is released only where the tree at the release step's
#: change holds them, so they read the version as that release carried it (point 1).
CHECKS = "tests/test_visual_communication_shipped_libraries.py"

#: The methodology's answer to whether a path arrives in a repository as a synced copy,
#: in the tree, relative to its top: the module the backbone loads by path.
OWNERSHIP = ".pkit/lifecycle/ownership.py"

#: The comment that opens a library's record, written whole at its first release.
RECORD_HEADER = (
    "The released versions of a library the capability ships (visual-communication",
    "DEC-013 point 2), each with its hash. `pkit visual release <library> --shipped` adds",
    "each one; nothing changes an entry once it is added.",
)


class ShippedError(Exception):
    """A library's record that cannot be read as the record of its released versions."""


class HistoryRefused(Exception):
    """The history at hand cannot answer: the message says why."""


class HistoryMissing(HistoryRefused):
    """The history is not at hand: the message says what is missing, and the way out."""


class Released:
    """A released version of a library the capability ships: its version, its place, and its
    entry in the library's record, `{released: true, hash: <fingerprint>}`."""

    def __init__(self, folder: Path, name: str, version: Version, entry: Mapping[str, Any]) -> None:
        self.folder = folder
        self.name = name
        self.version = version
        self.entry = entry

    @property
    def label(self) -> str:
        return f"{self.name}@{self.version}"

    @property
    def said(self) -> str:
        """The version as a message names it, by its name and its place too (`said`)."""
        return said(Shipped(self.folder, self.name), self.version)

    @property
    def place(self) -> Path:
        """The released version's folder, `releases/<library>/<version>/`."""
        return place_of(self.folder, self.name, self.version)

    @property
    def hash(self) -> Mapping[str, Any]:
        """The fingerprint the record keeps of it."""
        return self.entry["hash"]

    def files(self) -> list[Path]:
        """Every file of its place (`files_of`)."""
        return files_of(self.folder, self.name, self.version)

    def hash_changes(self) -> list[str]:
        """What no longer matches the hash the record keeps, each file of the version named
        with the version by its place too (`said`); empty when it verifies."""
        if not self.place.is_dir():
            return ["the capability no longer holds its place"]
        named = self.said
        return fingerprint.verify(
            self.hash,
            "library-version",
            said=lambda _, __: named,
            library=self.name,
            version=str(self.version),
            folder=self.place,
            files=self.files(),
        )


class Shipped:
    """A library the capability ships, in the capability's folder `folder`."""

    def __init__(self, folder: Path, name: str) -> None:
        self.folder = folder
        self.name = name

    @property
    def built(self) -> Path:
        """The place of the version being built, `libraries/<library>/`."""
        return self.folder / BEING_BUILT / self.name

    @property
    def releases(self) -> Path:
        """The folder of its released places and its record, `releases/<library>/`."""
        return self.folder / RELEASES / self.name

    @property
    def record(self) -> Path:
        """Its record, `releases/<library>/releases.yaml`, which it holds only once a
        version is released."""
        return self.releases / RECORD

    def being_built(self) -> Library:
        """The version being built, read. Raises LibraryError."""
        return read_library(self.built)

    @cached_property
    def _entry(self) -> Mapping[str, Any] | None:
        """The library's entry in its record, or None where it has no record. Raises
        ShippedError where the record cannot be read as the record of this library."""
        if not self.record.is_file():
            return None
        shown = self.record.relative_to(self.folder).as_posix()
        try:
            data = records.read(self.record, "libraries")
        except records.RecordError as exc:
            raise ShippedError(str(exc)) from exc
        libraries = data.get("libraries")
        if not isinstance(libraries, Mapping) or list(libraries) != [self.name]:
            raise ShippedError(f"{shown} does not hold `{self.name}` alone under `libraries`")
        library = libraries[self.name]
        if not isinstance(library, Mapping):
            raise ShippedError(f"{shown} gives `{self.name}` no entry")
        return library

    @cached_property
    def place(self) -> places.Place | None:
        """The place it lies at in a project's library folder, under `standard`, as its record
        names it (DEC-084 point 2); None where it has no record yet, or a record that names
        none, an optional field, so the place its first release names holds
        (`project_place`). Raises ShippedError where the record cannot be read, or names a
        place not under `standard`."""
        library = self._entry
        if library is None or "place" not in library:
            return None
        place = places.Place.parse(library.get("place"))
        if place is None or place.owners != (places.STANDARD,):
            shown = self.record.relative_to(self.folder).as_posix()
            raise ShippedError(
                f"{shown} names a place of `{self.name}` that is not under "
                f"`{places.STANDARD}`, such as `{places.STANDARD}/{places.PARTS}`"
            )
        return place

    def project_place(self) -> places.Place:
        """The place a copy of it lies at in a project's library folder: the one its record
        names, or, where it names none, as with no release yet, the one its first release
        names (`first_place`).
        Raises ShippedError where the record cannot be read, and LibraryError where the
        version being built cannot."""
        named = self.place
        return named if named is not None else first_place(self.name, self.being_built().kind)

    @cached_property
    def released(self) -> tuple[Released, ...]:
        """Each released version the record lists, the newest first; none where it has no
        record. Raises ShippedError where the record cannot be read as the record of this
        library's released versions."""
        library = self._entry
        if library is None:
            return ()
        shown = self.record.relative_to(self.folder).as_posix()
        source = library.get("source")
        if source != {"kind": "shipped"}:
            raise ShippedError(f"{shown} does not name the source `shipped` of {said(self)}")
        versions = library.get("versions")
        if not isinstance(versions, Mapping) or not versions:
            raise ShippedError(
                f"{shown} lists no released version of {said(self)}, and a library with "
                f"none has no record"
            )
        found = []
        for text, entry in versions.items():
            try:
                version = Version.parse(text)
            except ValueError as exc:
                raise ShippedError(f"{shown}: {exc}") from exc
            if (
                not isinstance(entry, Mapping)
                or entry.get("released") is not True
                or not isinstance(entry.get("hash"), Mapping)
            ):
                raise ShippedError(
                    f"{shown} lists {said(self, version)} otherwise than as released, with its hash"
                )
            found.append(Released(self.folder, self.name, version, entry))
        return tuple(sorted(found, key=lambda each: each.version, reverse=True))

    def newest(self) -> Released | None:
        """The newest released version, or None where none is released."""
        return self.released[0] if self.released else None

    def newest_of_majors(self) -> dict[int, Released]:
        """The newest released version of each major, by major."""
        found: dict[int, Released] = {}
        for each in self.released:
            found.setdefault(each.version.major, each)
        return found

    def places(self) -> list[str]:
        """The name of each folder under `releases/<library>/`, each a released place where
        the record lists it, as git lists the files."""
        return sorted({rel.split("/")[0] for rel in self._listed() if "/" in rel})

    def _listed(self) -> list[str]:
        """Every file under `releases/<library>/`, relative to it, as git lists them."""
        rel = self.releases.relative_to(self.folder).as_posix()
        return [each[len(rel) + 1 :] for each in location.files(self.folder, rel)]

    def problems(self) -> list[str]:
        """What does not match the layout: a record that cannot be read, or names a place
        not under `standard`, a version it lists whose place is missing, a place it does not
        list, and a file beside them that is neither."""
        try:
            listed = {str(each.version) for each in self.released}
            _ = self.place
        except ShippedError as exc:
            return [str(exc)]
        found = []
        shown = self.releases.relative_to(self.folder).as_posix()
        for version in sorted(listed - set(self.places())):
            found.append(
                f"{shown}/{RECORD} lists {said(self, version)}, whose place {shown}/{version}/ "
                f"is missing"
            )
        for version in sorted(set(self.places()) - listed):
            found.append(
                f"{shown}/{version}/ is no released version {shown}/{RECORD} lists: list it, "
                f"or take the folder out"
            )
        for rel in self._listed():
            if "/" not in rel and rel != RECORD:
                found.append(f"{shown}/{rel} is neither a released place nor the record")
        return found


def read(folder: Path = SHIPPED) -> list[Shipped]:
    """Each library the capability whose folder is `folder` ships, in name order: each with
    a version being built (`libraries.shipped_names`)."""
    return [Shipped(folder, name) for name in shipped_names(folder / BEING_BUILT)]


def named(every: Sequence[Shipped], text: str) -> Shipped | None:
    """The library of `every` that `text` names, by its name or by its place in a project's
    library folder (DEC-084 point 4), or None. Raises places.Unresolved where `text` is no
    library's name or place."""
    reference = places.library_reference(text)
    for library in every:
        if reference.name == library.name:
            return library
        if reference.place is not None and _place_or_none(library) == reference.place:
            return library
    return None


def said(library: Shipped, version: object = None) -> str:
    """The shipped library, or its version `version`, as a message names it: by its name and
    the place a copy of it lies at in a project's library folder, where that can be read
    (`places.said`, DEC-084 point 4)."""
    label = library.name if version is None else f"{library.name}@{version}"
    return places.said(label, _place_or_none(library))


def _place_or_none(library: Shipped) -> places.Place | None:
    try:
        return library.project_place()
    except (ShippedError, LibraryError):
        return None


def strays(folder: Path = SHIPPED) -> list[str]:
    """What `releases/` holds for no library the capability ships: each entry whose name is
    no library with a version being built."""
    shipped = set(shipped_names(folder / BEING_BUILT))
    named = {rel.split("/")[1] for rel in location.files(folder, RELEASES)}
    return [
        f"{RELEASES}/{name} names no library the capability builds: a released version lies "
        f"beside its library's version being built"
        for name in sorted(named - shipped)
    ]


def first_place(name: str, kind: str) -> places.Place:
    """The place the first release of the shipped library `name`, of `kind`, names in its
    record: under `standard`, at the word of its kind (DEC-084 point 2)."""
    return places.Place((places.STANDARD,), places.word_of(kind, name))


def place_of(folder: Path, name: str, version: Version) -> Path:
    """The place of a released version, `releases/<library>/<version>/`."""
    return folder / RELEASES / name / str(version)


def files_of(folder: Path, name: str, version: Version) -> list[Path]:
    """Every file of a released version's place, listed as a location's version is: as git
    sees them, tracked and untracked but not ignored; walked outside a repository."""
    return files_in(folder, place_of(folder, name, version))


def entry_of(folder: Path, name: str, version: Version) -> dict[str, Any]:
    """A released version's entry, as the location's list and the library's record keep
    it: `released: true`, and its hash, the fingerprint, form 1, over every file of its
    place, the release it needs included."""
    place = place_of(folder, name, version)
    inputs = fingerprint.library_version_inputs(
        library=name, version=str(version), folder=place, files=files_of(folder, name, version)
    )
    return {"released": True, "hash": fingerprint.fingerprint(inputs)}


# --- a release ----------------------------------------------------------------------------------


@dataclass(frozen=True)
class Release:
    """A release of the version being built of a library the capability ships, worked out
    and not yet written: the library, its version, each file of its released place by its
    path within it, as a file to copy or the bytes to write, its entry in the record, and
    the record's text once it lists the version."""

    library: Shipped
    version: Version
    files: Mapping[str, Path | bytes]
    entry: Mapping[str, Any]
    record_text: str

    @property
    def place(self) -> Path:
        return place_of(self.library.folder, self.library.name, self.version)


def current_version(folder: Path = SHIPPED) -> str:
    """The capability's current version: the version its `package.yaml`, in the
    capability's folder `folder`, carries (DEC-013 point 1). Raises ShippedError where it
    cannot be read."""
    path = folder / "package.yaml"
    try:
        version = read_yaml(path)["component"]["version"]
        release_of(version)
    except (ReadError, KeyError, TypeError, ValueError) as exc:
        raise ShippedError(f"{path} gives no version of the capability: {exc}") from exc
    return str(version)


def needs_written(path: Path, needs: str) -> bytes:
    """The `library.yaml` at `path` with the release it needs, `needs-release`, set to
    `needs`, every other byte kept (`records.with_value`). Raises ShippedError where the
    file cannot take it as text."""
    try:
        text = path.read_bytes().decode("utf-8")
        return records.with_value(text, [], "needs-release", needs, each="key").encode("utf-8")
    except (OSError, UnicodeDecodeError, records.RecordError) as exc:
        raise ShippedError(f"{path} cannot take the release it needs as text: {exc}") from exc


def plan_release(library: Shipped, built: Library, needs: str) -> Release:
    """The release of `built`, the version being built of `library`, as it stands, naming
    `needs`, the capability's current version, as the release it needs (DEC-013 point 3):
    every file of the version being built for its place, its `library.yaml` with that
    release written; the entry's hash over them; and the record's text with the entry
    added, or written whole where the library has no record yet. Writes nothing. Raises
    ShippedError where a file cannot take what the release writes."""
    name, version = library.name, built.version
    found = files_in(library.folder, library.built)
    written = {"library.yaml": needs_written(library.built / "library.yaml", needs)}
    sources: dict[str, Path | bytes] = {
        path.relative_to(library.built).as_posix(): path for path in found
    }
    sources.update(written)
    inputs = fingerprint.library_version_inputs(
        library=name, version=str(version), folder=library.built, files=found, data=written
    )
    entry = {"released": True, "hash": fingerprint.fingerprint(inputs)}
    if library.record.is_file():
        try:
            text = records.with_entry(
                library.record.read_bytes().decode("utf-8"),
                ["libraries", name, "versions"],
                str(version),
                entry,
                each="version",
            )
        except (OSError, UnicodeDecodeError, records.RecordError) as exc:
            shown = library.record.relative_to(library.folder).as_posix()
            raise ShippedError(
                f"{shown} cannot take {said(library, version)} as text: {exc}"
            ) from exc
    else:
        place = first_place(name, built.kind)
        whole = {
            "pkit_schema": schema_of("libraries"),
            "schema_version": FORMAT,
            "libraries": {
                name: {
                    "place": str(place),
                    "source": {"kind": "shipped"},
                    "versions": {str(version): entry},
                }
            },
        }
        text = records.text(whole, RECORD_HEADER)
    return Release(library, version, sources, entry, text)


def write_release(planned: Release, change: Change) -> None:
    """Add a planned release to `change`, as its next steps: the released place, whole,
    then the record. Nothing else of the capability's folder is written."""
    change.add_folder(planned.place, planned.files)
    change.write(planned.library.record, planned.record_text.encode("utf-8"))


def files_in(folder: Path, place: Path) -> list[Path]:
    """Every file of `place`, within the capability's folder `folder`, as a location's
    version is listed: as git sees them, tracked and untracked but not ignored."""
    rel = place.relative_to(folder).as_posix()
    return [folder / each for each in location.files(folder, rel)]


def synced_copy(root: Path, path: str) -> bool:
    """Whether `path`, relative to `root`, arrives in the repository at `root` as a synced
    copy, by the methodology's own answer: `is_synced_copy` of the tree's ownership module,
    loaded by path as the backbone loads it, writing no bytecode beside it. Raises
    ShippedError where the tree holds no such module, so the question has no answer."""
    module = root / OWNERSHIP
    spec = importlib.util.spec_from_file_location("pkit_lifecycle_ownership", module)
    if not module.is_file() or spec is None or spec.loader is None:
        raise ShippedError(
            f"the tree holds no {OWNERSHIP}, so whether {path} is a synced copy has no "
            f"answer: sync the methodology first"
        )
    loaded = importlib.util.module_from_spec(spec)
    before = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(loaded)
    finally:
        sys.dont_write_bytecode = before
    return bool(loaded.is_synced_copy(root, path))


# --- the history --------------------------------------------------------------------------------


def release_change(
    root: Path, version: str, *, changelog: str = CHANGELOG, head: str = "HEAD"
) -> str:
    """The release step's change that wrote `version` of the capability, in the repository
    at `root`: the last change on `head`'s first-parent line that added the changelog's
    entry tagged `**visual-communication <version>**`, a merge read against its first
    parent. Raises HistoryMissing where the history is not at hand, and HistoryRefused
    where it records no release of that version."""
    _whole(root)
    tag = f"**{CAPABILITY} {version}**"
    changed = _lines(
        root,
        "log",
        "--first-parent",
        "--diff-merges=first-parent",
        "--no-patch",
        "--format=%H",
        "-S",
        tag,
        head,
        "--",
        changelog,
    )
    found, held = None, False
    for change in reversed(changed):
        holds = tag in _show(root, change, changelog)
        if holds and not held:
            found = change
        held = holds
    if found is None:
        raise HistoryRefused(
            f"the history records no release of {CAPABILITY} {version}: no change on {head}'s "
            f"first-parent line adds the entry `{tag}` to {changelog}"
        )
    return found


def changes_to(root: Path, place: str, since: str, until: str = "HEAD") -> list[str]:
    """Each change to `place`, a path relative to `root`, after the change `since` up to the
    change `until`, that change included, newest first: `git log --full-history
    <since>..<until> -- <place>`. Raises HistoryMissing where the history is not at hand,
    and HistoryRefused where `since` does not lead to `until`."""
    _whole(root)
    for change in (since, until):
        if _git(root, "rev-parse", "--verify", "--quiet", f"{change}^{{commit}}").returncode:
            raise HistoryMissing(f"the change {change} is not in the history at hand")
    if _git(root, "merge-base", "--is-ancestor", since, until).returncode:
        raise HistoryRefused(f"the change {since} does not lead to the change {until}")
    return _lines(root, "log", "--full-history", "--format=%H", f"{since}..{until}", "--", place)


def brought_in(root: Path, place: str, head: str = "HEAD") -> str | None:
    """The change that brings the released place `place`, a path relative to `root`, in:
    the last change on `head`'s first-parent line that added its `library.yaml`, a merge
    read against its first parent; None where no change on that line added it. Raises
    HistoryMissing where the history is not at hand."""
    _whole(root)
    added = _lines(
        root,
        "log",
        "--first-parent",
        "--diff-merges=first-parent",
        "--no-patch",
        "--no-renames",
        "--diff-filter=A",
        "--format=%H",
        head,
        "--",
        f"{place}/library.yaml",
    )
    return added[0] if added else None


def numbers_carried(
    root: Path, place: str, *, changelog: str = CHANGELOG, head: str = "HEAD"
) -> list[tuple[str, Version]]:
    """The number the version being built at `place`, a path relative to `root`, carried at
    each release: each change on `head`'s first-parent line that wrote the changelog, a
    merge read against its first parent, newest first, with the version its `library.yaml`
    gives there. A change whose tree holds no such version is left out. Raises
    HistoryMissing where the history is not at hand."""
    _whole(root)
    changes = _lines(
        root,
        "log",
        "--first-parent",
        "--diff-merges=first-parent",
        "--no-patch",
        "--format=%H",
        head,
        "--",
        changelog,
    )
    found = []
    for change in changes:
        try:
            data = load_yaml(_show(root, change, f"{place}/library.yaml"))
            version = Version.parse(data.get("version") if isinstance(data, Mapping) else None)
        except (ReadError, ValueError):
            continue
        found.append((change, version))
    return found


def held_at(root: Path, change: str, path: str) -> bool:
    """Whether the tree at the change `change` holds the file `path`, relative to `root`."""
    return _git(root, "cat-file", "-e", f"{change}:{path}").returncode == 0


def uncommitted(root: Path, place: str) -> list[str]:
    """Each path under `place`, relative to `root`, that the working tree or the index
    changes since HEAD, an untracked file included, as git's short status shows it. Raises
    HistoryMissing where git cannot read the repository."""
    proc = _git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--", place)
    if proc.returncode:
        detail = [line for line in proc.stderr.splitlines() if line]
        said = detail[-1] if detail else f"git exited {proc.returncode}"
        raise HistoryMissing(f"git status could not read the repository: {said}")
    entries = proc.stdout.split("\0")
    found, skip = [], False
    for entry in entries:
        if skip or not entry:
            skip = False
            continue
        found.append(entry[3:])
        skip = entry[0] in "RC"
    return found


def _whole(root: Path) -> None:
    """Raise HistoryMissing unless `root` lies in a repository whose whole history is at
    hand."""
    proc = _git(root, "rev-parse", "--is-shallow-repository")
    if proc.returncode:
        detail = [line for line in proc.stderr.splitlines() if line]
        said = detail[-1] if detail else f"git exited {proc.returncode}"
        raise HistoryMissing(f"{root} holds no history git can read: {said}")
    if proc.stdout.strip() == "true":
        raise HistoryMissing(
            "the clone is shallow, so the history is not at hand: fetch it whole, as a "
            "checkout with `fetch-depth: 0` does"
        )


def _show(root: Path, change: str, path: str) -> str:
    """The file at `path` as the change `change` holds it; empty where it holds none."""
    proc = _git(root, "show", f"{change}:{path}")
    return proc.stdout if proc.returncode == 0 else ""


def _lines(root: Path, *args: str) -> list[str]:
    proc = _git(root, *args)
    if proc.returncode:
        detail = [line for line in proc.stderr.splitlines() if line]
        said = detail[-1] if detail else f"git exited {proc.returncode}"
        raise HistoryMissing(f"git {args[0]} could not read the history: {said}")
    return [line for line in proc.stdout.splitlines() if line]


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            ["git", *args],
            cwd=root,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except OSError as exc:
        raise HistoryMissing(f"git could not be run ({exc})") from exc
