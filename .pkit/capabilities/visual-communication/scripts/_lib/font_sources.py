"""The two sources a font is staged from, and the checks each font passes there
(visual-communication DEC-088 points 1 and 2).

- **The Google Fonts repository** (`from_google`), a family named by its folder, such as
  `ofl/inter`, read at its default branch's head through GitHub's API (`google_fonts`). It
  is staged only where three things a machine reads agree: the licence folder the repository
  files it in, the `license:` field of its metadata file, `METADATA.pb`, and what each face
  says of itself in its name table (`font_licences`). Its licence file comes with it, and an
  Apache family's `NOTICE` too, where one lies there.
- **A font the project already commits** (`from_copy`): a font file and its licence file,
  in one folder of a library's version, that HEAD holds as they lie. The version is a copy of
  a library the capability ships or a released version, in the location, or a library in the
  capability's own folder. The font says of itself that it is under one of the same
  licences.
- **Static faces only.** Each face is a font with no `fvar` table, and the face the caller
  names is staged; a family held only as variable fonts goes to the person.

Each source gives the family's folder name and its files, unchanged, each with the address
it came from (`Family`). Nothing is written here.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from _lib import font_files, font_licences, google_fonts, location, shipped
from _lib.font_licences import Licence
from _lib.libraries import SHIPPED_SOURCE, Held
from _lib.root import CAPABILITY_DIR

#: The metadata file of a family in the Google Fonts repository.
METADATA = "METADATA.pb"

#: The shape of a family's folder name in the Google Fonts repository.
_FAMILY = re.compile(r"^[a-z0-9][a-z0-9_-]*$")

#: The suffixes of a font's file, which a family's listing names its faces by.
_FONT_SUFFIXES = (".ttf", ".otf")

#: The folders of the capability's own folder that hold a library's fonts: each library's
#: version being built, and each released version.
_CAPABILITY_LIBRARIES = (f"{CAPABILITY_DIR}/libraries/", f"{CAPABILITY_DIR}/releases/")


class SourceRefused(Exception):
    """A font the command does not stage: the message says why, and that the person adds
    it, where no other source would do."""


@dataclass(frozen=True)
class SourceFile:
    """A file staged unchanged: its name, its bytes and the address it came from."""

    name: str
    data: bytes
    address: str


@dataclass(frozen=True)
class Family:
    """What a source gives: the folder the family takes, its licence, and its files, the
    faces first, then the licence file and any notice."""

    folder: str
    licence: Licence
    files: tuple[SourceFile, ...]


# --- the Google Fonts repository -----------------------------------------------------------------


def from_google(named: str, faces: Sequence[str]) -> Family:
    """The family `named`, `<licence folder>/<family>`, and the faces `faces` of it, by
    their file names, at the default branch's head. Raises SourceRefused, and
    google_fonts.Unreachable where GitHub's API gives no answer."""
    folder, _, family = named.partition("/")
    licence = font_licences.by_folder(folder)
    if licence is None or not _FAMILY.match(family):
        folders = ", ".join(f"`{each.folder}/`" for each in font_licences.LICENCES)
        raise SourceRefused(
            f"`{named}` names no family of the Google Fonts repository by its folder, "
            f"`<licence folder>/<family>`, such as `ofl/inter`: a font of another folder than "
            f"{folders} is under no open-font licence the command stages, so ask the person "
            f"to add it"
        )
    repository = google_fonts.pinned()
    listing = repository.listing(named)
    if listing is None:
        raise SourceRefused(
            f"the Google Fonts repository holds no family `{named}` at its default branch's "
            f"head, {repository.commit}"
        )
    metadata = _entry(listing, METADATA, named)
    word = font_licences.by_metadata(repository.blob(metadata).decode("utf-8", "replace"))
    if word != licence.metadata:
        said = f"`{word}`" if word else "no licence"
        raise SourceRefused(
            f"the metadata file of `{named}` gives {said}, but the repository files it under "
            f"`{folder}/`, the {licence.name}: the two disagree, so the command does not "
            f"stage it; ask the person to add it"
        )
    _named_faces(named, listing, faces)
    staged = []
    for face in faces:
        entry = listing[face]
        data = repository.blob(entry)
        _check_face(f"`{face}` of `{named}`", data, licence)
        staged.append(SourceFile(face, data, repository.address(entry.path)))
    extras = [licence.file]
    if licence is font_licences.APACHE and font_licences.NOTICE in listing:
        extras.append(font_licences.NOTICE)
    for name in extras:
        entry = _entry(listing, name, named)
        staged.append(SourceFile(name, repository.blob(entry), repository.address(entry.path)))
    return Family(family, licence, tuple(staged))


def _entry(listing: dict[str, google_fonts.Entry], name: str, named: str) -> google_fonts.Entry:
    """The file `name` of the family's folder. Raises SourceRefused where it holds none."""
    entry = listing.get(name)
    if entry is None:
        raise SourceRefused(
            f"the folder of `{named}` in the Google Fonts repository holds no `{name}`, so the "
            f"command cannot check its licence: ask the person to add it"
        )
    return entry


def _named_faces(named: str, listing: dict[str, google_fonts.Entry], faces: Sequence[str]) -> None:
    """Refuse where no face is named, or one the family's folder does not hold, naming the
    font files it holds."""
    held = sorted(name for name in listing if name.lower().endswith(_FONT_SUFFIXES))
    static = [name for name in held if "[" not in name]
    if not held:
        holds = "no font file"
    elif not static:
        holds = f"only variable fonts, {_listed(held)}, which the command does not stage"
    else:
        holds = _listed(held)
    if not faces:
        raise SourceRefused(
            f"name each face of `{named}` to stage, by its file, with `--face`: its folder "
            f"holds {holds}"
        )
    missing = [face for face in faces if face not in held]
    if missing:
        raise SourceRefused(
            f"the folder of `{named}` holds no face {_listed(missing)}: it holds {holds}"
        )


def _listed(names: Sequence[str]) -> str:
    return ", ".join(f"`{name}`" for name in names)


# --- a font the project already commits ---------------------------------------------------------


def from_copy(root: Path, held: Held, font: str, licence_file: str) -> Family:
    """The font file `font` and its licence file `licence_file`, paths relative to `root`,
    copied from a library's version the project commits. Raises SourceRefused."""
    font, licence_file = _path(font), _path(licence_file)
    if PurePosixPath(font).parent != PurePosixPath(licence_file).parent:
        raise SourceRefused(
            f"`{licence_file}` does not lie in the folder of `{font}`, so it is not that font's "
            f"licence as the library commits it: name the licence file beside the font"
        )
    _in_a_library(held, font)
    for rel in (font, licence_file):
        _committed(root, rel)
    data = (root / font).read_bytes()
    licence = _check_face(f"`{font}`", data, None)
    name = PurePosixPath(font).name
    return Family(
        PurePosixPath(font).stem,
        licence,
        (
            SourceFile(name, data, font),
            SourceFile(
                PurePosixPath(licence_file).name, (root / licence_file).read_bytes(), licence_file
            ),
        ),
    )


def _path(given: str) -> str:
    """`given` as a path relative to the project root. Raises SourceRefused for an absolute
    path, or one that climbs out of the folder it starts in."""
    posix = PurePosixPath(given.replace("\\", "/"))
    if posix.is_absolute() or ".." in posix.parts or not posix.parts:
        raise SourceRefused(
            f"`{given}` is no path within the project: name the committed file by its path "
            f"from the project's top"
        )
    return posix.as_posix()


def _in_a_library(held: Held, rel: str) -> None:
    """Refuse where `rel` lies in no library version the project commits as it was given:
    a copy of a library the capability ships or a released version, in the location, or a
    library in the capability's own folder."""
    if rel.startswith(_CAPABILITY_LIBRARIES):
        return
    found = held.holding(rel)
    if found is not None:
        name, version = found
        if held.source(name) == SHIPPED_SOURCE or held.released(name, version):
            return
        raise SourceRefused(
            f"`{rel}` lies in {held.said(name, version)}, a version not yet released, whose "
            f"fonts no one has judged yet: copy a font from a released version or a library "
            f"the capability ships"
        )
    raise SourceRefused(
        f"`{rel}` lies in no library's version: the command copies a font only from a copy of "
        f"a library the capability ships, a released version, or the capability's own "
        f"libraries; ask the person to add any other"
    )


def _committed(root: Path, rel: str) -> None:
    """Refuse where HEAD does not hold the file `rel` as it lies."""
    if not (root / rel).is_file() or (root / rel).is_symlink():
        raise SourceRefused(f"`{rel}` is no file the project holds")
    try:
        held = location.in_repository(root) and shipped.held_at(root, "HEAD", rel)
        changed = shipped.uncommitted(root, rel) if held else []
    except shipped.HistoryMissing as exc:
        raise SourceRefused(f"whether `{rel}` is committed cannot be read: {exc}") from exc
    if not held or changed:
        raise SourceRefused(
            f"`{rel}` is not committed as it lies, so no one has judged its licence: copy only "
            f"a font the project commits, with its licence"
        )


# --- each face --------------------------------------------------------------------------------


def _check_face(said: str, data: bytes, licence: Licence | None) -> Licence:
    """The licence the face `data` is under: one of the open-font licences, by its name
    table, and `licence` where one is given. Raises SourceRefused for a file that is no
    font, a variable font, and a font under another licence."""
    if not font_files.is_font(data):
        raise SourceRefused(f"{said} is no font file")
    try:
        if font_licences.is_variable(data):
            raise SourceRefused(
                f"{said} is a variable font: the engine measures a font at its default weight "
                f"alone, so the command stages a static face only; name a static face, or ask "
                f"the person for the family"
            )
        found, why = font_licences.said_by_font(data)
    except font_licences.FontUnreadable as exc:
        raise SourceRefused(f"{said}: {exc}") from exc
    if found is None:
        raise SourceRefused(
            f"{said} is not staged: {why}, so a machine cannot tell its licence; ask the "
            f"person to add it"
        )
    if licence is not None and found is not licence:
        raise SourceRefused(
            f"{said} says of itself that it is under the {found.name}, but the repository files "
            f"it under the {licence.name}: the two disagree, so the command does not stage it; "
            f"ask the person to add it"
        )
    return found
