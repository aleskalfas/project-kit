"""Where a staged font is written, and what the command says of each file it stages
(visual-communication DEC-088 points 3 and 4).

- **The version** (`target`): the newest version the location holds of a brand of the
  project's own, from the source `project`, not released, that no final piece's lock names
  and no export kept in a piece's record of exports was made under. A brand the capability
  ships, or another repository's, is never written.
- **The folder** (`plan`): `fonts/<family>/` in the version's folder, one for each family,
  each file under its source's name. A file already there with the same bytes is left as it
  is; one of other bytes refuses the run.
- **Uncommitted.** It writes the files in the working tree, and stages and commits nothing.
- **Its provenance** (`provenance`): for each file, its path, its sha256, its licence and the
  address it came from, a block the designer hands the person word for word.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from _lib import copies, current_copy, fingerprint, places, records
from _lib.files import Change, FileError, refuse_links
from _lib.font_sources import Family, SourceFile
from _lib.libraries import PROJECT_SOURCE, SHIPPED_SOURCE, Held, LibraryError, Version

#: The folder of a brand's version that holds its fonts, one folder for each family.
FOLDER = "fonts"


class StageRefused(Exception):
    """A run that writes nothing: the message says why, and the way out."""


@dataclass(frozen=True)
class Target:
    """The version a font is staged into: its library, its version, its folder and how a
    message names it."""

    name: str
    version: Version
    folder: Path
    said: str


@dataclass(frozen=True)
class Placed:
    """A file of the family at the path it takes, relative to the project root, and whether
    the version holds it already, with the same bytes."""

    path: str
    file: SourceFile
    there: bool


@dataclass(frozen=True)
class Planned:
    """What one run stages: the family, into the version, each file where it goes."""

    target: Target
    family: Family
    placed: tuple[Placed, ...]


def target(root: Path, held: Held, brand: str) -> Target:
    """The version of the brand `brand`, by its name or its place, a font is staged into.
    Raises StageRefused."""
    try:
        name = held.name_of(places.library_reference(brand))
    except places.Unresolved as exc:
        raise StageRefused(f"{exc}: {exc.fix}") from exc
    source = held.source(name)
    if source == SHIPPED_SOURCE:
        raise StageRefused(
            f"{held.said(name)} is a library the capability ships, whose fonts reach every "
            f"project and are its maintainers' to add: stage a font only into a brand of the "
            f"project's own"
        )
    if source != PROJECT_SOURCE:
        raise StageRefused(
            f"{held.list_path} names {held.said(name)} from no source `project`: stage a font "
            f"only into a brand of the project's own"
        )
    versions = held.versions(name)
    if not versions:
        raise StageRefused(f"the library folder holds no version of {held.said(name)}")
    version = versions[0]
    said = held.said(name, version)
    try:
        kind = held.library(name, version).kind
    except LibraryError as exc:
        raise StageRefused(f"{said} cannot be read: {exc}") from exc
    if kind != "brand":
        raise StageRefused(f"{said} is no brand, so it takes no font: name a brand")
    if held.released(name, version):
        raise StageRefused(
            f"{said}, the newest version the library folder holds, is released, and a released "
            f"version never changes: start its next version, not released, and stage the font "
            f"there"
        )
    gone = _gone_out(root, held.location, name, version)
    if gone:
        raise StageRefused(
            f"{said} may have gone out, so no font is staged into it: " + "; ".join(gone)
        )
    return Target(name, version, held.folders[name][version], said)


def _gone_out(root: Path, location: str, name: str, version: Version) -> list[str]:
    """Why the version may have gone out, each reason a piece gives: a final piece's lock
    names it, an export kept in a piece's record of exports was made under it, or a piece's
    lock or record that cannot be read may do either."""
    found = []
    for lock in copies.locks(root, location, name):
        if lock.kind != copies.PIECE:
            continue
        if lock.versions is None:
            found.append(f"the lock of {lock.file} cannot be read, so it may name it")
            continue
        folder = (root / lock.file).parent
        try:
            data = records.read(root / lock.file, "piece")
        except records.RecordError as exc:
            found.append(f"{lock.file} cannot be read, so it may be final: {exc}")
            continue
        if lock.names(name, version) and copies.final(data, folder):
            found.append(f"the lock of `{lock.name}`, a final piece, names it")
        found.extend(_exported_under(folder, lock.name, name, version))
    return found


def _exported_under(folder: Path, piece: str, name: str, version: Version) -> list[str]:
    """Each export kept in the record of exports of the piece in `folder` that was made under
    `version` of `name`, or the record that cannot be read."""
    path = folder / copies.EXPORTS_FILE
    if not path.exists() and not path.is_symlink():
        return []
    try:
        kept = records.read(path, "exports").get("versions", [])
    except records.RecordError as exc:
        return [f"the record of exports of `{piece}` cannot be read: {exc}"]
    found = []
    if not isinstance(kept, list):
        return [f"the record of exports of `{piece}` keeps no list of versions"]
    for each in kept:
        try:
            if not isinstance(each, Mapping):
                raise fingerprint.UnreadableFingerprint("it keeps no version")
            lock = current_copy.version_lock(each)
        except fingerprint.UnreadableFingerprint:
            found.append(f"an export of `{piece}` gives no lock it was made under")
            continue
        if lock.get(name) == str(version):
            found.append(f"version {each.get('version')} of `{piece}` was exported under it")
    return found


def plan(root: Path, into: Target, family: Family) -> Planned:
    """Each file of `family` at its path in the version's folder. Raises StageRefused where a
    file there holds other bytes, a name is no plain file name, or a path is reached through
    a link."""
    folder = into.folder / FOLDER / _plain(family.folder)
    placed = []
    for file in family.files:
        path = folder / _plain(file.name)
        rel = path.relative_to(root).as_posix()
        try:
            refuse_links(root, path)
        except FileError as exc:
            raise StageRefused(str(exc)) from exc
        there = path.exists()
        if there and (not path.is_file() or path.read_bytes() != file.data):
            raise StageRefused(
                f"{rel} holds a file of other bytes than the one staged from {file.address}: "
                f"the command writes over no file, so ask the person which stays"
            )
        placed.append(Placed(rel, file, there))
    return Planned(into, family, tuple(placed))


def _plain(name: str) -> str:
    """`name`, where it is a plain file or folder name. Raises StageRefused otherwise."""
    if not name or name in (".", "..") or "/" in name or "\\" in name or name.startswith("."):
        raise StageRefused(f"`{name}` is no plain file name, so the command writes no file of it")
    return name


def write(root: Path, planned: Planned, change: Change) -> None:
    """Each file the version does not hold yet, into `change`."""
    for each in planned.placed:
        if not each.there:
            change.write(root / each.path, each.file.data)


def provenance(planned: Planned) -> list[str]:
    """For each file, a block: its path, its sha256, its licence and the address it came
    from; then what the person does with them."""
    lines = []
    for each in planned.placed:
        lines += [
            f"{'already staged, unchanged' if each.there else 'staged'}: {each.path}",
            f"  sha256: {hashlib.sha256(each.file.data).hexdigest()}",
            f"  licence: {planned.family.licence.name}",
            f"  from: {each.file.address}",
        ]
    lines.append(
        f"Not committed: the person commits or declines each file above, judging its licence. "
        f"The release refuses {planned.target.said} while it holds a font not committed."
    )
    return lines
