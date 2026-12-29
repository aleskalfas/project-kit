"""Every write of the location's files, alike (DEC-002 points 1, 2 and 12): built (`Files`), each
file whole in the one layout and only where its content changes; held to the check and the data
validation (`holding`); then written (`commit`), each file beside its place first and moved into it,
through no link, a new folder put together beside its place and moved in whole, the pictures before
the record that places them, a file whose record is renamed, or that a record places no longer,
taken away once every other stands, with an undo that takes every step back where one fails. Until a
location is recorded, a write goes to the default and records it, running the command being the
consent, unless the default holds files of another kind (COR-049 point 5)."""

from __future__ import annotations

import os
import secrets
import shutil
import tempfile
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

from _lib.common import config, emitting, layout, listing
from _lib.common import location as locations
from _lib.common.reading import ReadError, load_yaml
from _lib.common.root import CONFIG

#: The evidence file a folder starts with: the evidence capability's shape, with no record yet
#: (DEC-002 point 8).
EMPTY_EVIDENCE = "schema_version: 1\nrecords: []\n"


class Refused(Exception):
    """A command that writes nothing, and why."""


@dataclass(frozen=True)
class Target:
    """The location a write goes to, and whether the write records it."""

    path: str
    record: bool


def for_writing(root: Path) -> Target:
    """The location a command writes into: the recorded one, else the default, which the write
    records. Raises Refused where the configuration cannot be read, or nothing is recorded and the
    default is refused or holds files of another kind."""
    try:
        recorded = locations.recorded(root)
    except config.ConfigRefused as exc:
        raise Refused(str(exc)) from exc
    if recorded is not None:
        return Target(recorded, record=False)
    found = locations.problem(root, locations.DEFAULT) or _another_kind(root, locations.DEFAULT)
    if found is not None:
        raise Refused(
            f"nothing records where the principles and products live, and the default, "
            f"`{locations.DEFAULT}/`, {found}: record the folder first, "
            f"`pkit product set-location <path>`"
        )
    return Target(locations.DEFAULT, record=True)


def recorded_alone(root: Path, saves: str) -> Target:
    """The location a command recorded, for `saves`, such as a researcher's save, which nobody is
    present at to consent to recording one. Raises Refused where none is recorded."""
    try:
        recorded = locations.recorded(root)
    except config.ConfigRefused as exc:
        raise Refused(str(exc)) from exc
    if recorded is None:
        raise Refused(
            f"no command recorded where the principles and products live yet, and {saves} records "
            f"none: a person's first write records it, such as `pkit product new-principle`, or "
            f"`pkit product set-location <path>`"
        )
    return Target(recorded, record=False)


def _another_kind(root: Path, folder: str) -> str | None:
    """Why `folder` cannot take the capability's files unasked: it holds a file that names no schema
    of the capability's and is no folder's evidence file, nor one of the files that are no
    record."""
    if not (root / folder).is_dir():
        return None
    try:
        held = listing.files(root, folder)
    except listing.ListingFailed as exc:
        return f"cannot be listed: {exc}"
    for rel in held:
        if listing.hidden(PurePosixPath(rel).relative_to(folder).as_posix()):
            continue
        if PurePosixPath(rel).name == layout.EVIDENCE or _no_record_of_ours(root, rel):
            continue
        if layout.schema_named(root, rel) is None:
            return f"holds `{rel}`, a file of another kind"
    return None


def _no_record_of_ours(root: Path, rel: str) -> bool:
    """Whether `rel` is a file of the capability's that names no schema: the Markdown copy of one
    that does, or a file a product keeps that is no record."""
    if layout.is_no_record(rel):
        return True
    if not rel.endswith(layout.COPY_SUFFIX):
        return False
    record = f"{rel.removesuffix(layout.COPY_SUFFIX)}{layout.SUFFIX}"
    return layout.schema_named(root, record) is not None


# --- built ------------------------------------------------------------------------------------


@dataclass
class Files:
    """What a command writes: each file's text as it would stand, by its path relative to the
    project root, the new folders among them that are moved in whole, each picture's bytes by its
    path, the files it renames, each new path by the old, those it takes away, and the values it
    records in the configuration."""

    root: Path
    target: Target
    texts: dict[str, str] = field(default_factory=dict)
    folders: list[str] = field(default_factory=list)
    images: dict[str, bytes] = field(default_factory=dict)
    moved: dict[str, str] = field(default_factory=dict)
    taken_away: list[str] = field(default_factory=list)
    settings: dict[str, Any] = field(default_factory=dict)

    @property
    def location(self) -> str:
        return self.target.path

    def value(self, rel: str) -> Any:
        """The value of the file `rel` as this write leaves it so far, None where none stands.
        Raises Refused where it cannot be read."""
        if rel in self.texts:
            return load_yaml(self.texts[rel], rel)
        path = self.root / rel
        if not path.is_file():
            return None
        try:
            return load_yaml(path.read_bytes().decode("utf-8"), rel)
        except (OSError, UnicodeDecodeError, ReadError) as exc:
            raise Refused(f"`{rel}` cannot be read: {exc}") from exc

    def put(self, rel: str, data: Mapping[str, Any]) -> bool:
        """Write the file `rel` as `data`, in the one layout, unless it holds that content already.
        Returns whether it changes."""
        if (self.root / rel).is_file() or rel in self.texts:
            try:
                if self.value(rel) == data:
                    return False
            except Refused:
                pass
        self.texts[rel] = emitting.text(data)
        return True

    def put_new(self, rel: str, data: Mapping[str, Any]) -> None:
        """Write a new record's file `rel` as `data`. Raises Refused where a file lies there
        already."""
        if (self.root / rel).exists() or rel in self.texts:
            raise Refused(f"`{rel}` exists already, and holds another record: move it")
        self.texts[rel] = emitting.text(data)

    def put_folder(self, held: Mapping[str, str | Mapping[str, Any]]) -> None:
        """Write a new folder that holds the files `held` names, each its text, or a record's data.
        It is moved into its place whole, so nothing cut short leaves a part of it. Raises Refused
        where something lies there already."""
        [folder] = {PurePosixPath(rel).parent.as_posix() for rel in held}
        if os.path.lexists(self.root / folder):
            raise Refused(f"`{folder}/` exists already, and is no place for a new record: move it")
        for rel, content in held.items():
            self.texts[rel] = content if isinstance(content, str) else emitting.text(content)
        self.folders.append(folder)

    def move(self, rel: str, to: str, data: Mapping[str, Any]) -> None:
        """Write the record of the file `rel` as `data` in the file `to`, and take `rel` away.
        Raises Refused where another file lies at `to`."""
        if to == rel:
            self.put(rel, data)
            return
        self.put_new(to, data)
        self.moved[rel] = to

    def move_text(self, rel: str, to: str) -> None:
        """Write the text of the file `rel` as it stands in the file `to`, such as the page of a
        record that is renamed, and take `rel` away. Raises Refused where another file lies at `to`,
        or `rel` cannot be read."""
        if to == rel:
            return
        try:
            text = (self.root / rel).read_bytes().decode("utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise Refused(f"`{rel}` cannot be read: {exc}") from exc
        self.put_new_text(to, text)
        self.moved[rel] = to

    def put_new_text(self, rel: str, text: str) -> None:
        """Write a new file `rel` as the text `text`. Raises Refused where a file lies there
        already."""
        if os.path.lexists(self.root / rel) or rel in self.texts:
            raise Refused(f"`{rel}` exists already, and holds something else: move it")
        self.texts[rel] = text

    def put_text(self, rel: str, text: str) -> bool:
        """Write the file `rel` as the text `text`, such as a Markdown copy, unless it holds that
        text already. Returns whether it changes."""
        path = self.root / rel
        if rel not in self.texts and path.is_file():
            try:
                if path.read_bytes().decode("utf-8") == text:
                    return False
            except (OSError, UnicodeDecodeError):
                pass
        self.texts[rel] = text
        return True

    def start(self, rel: str, text: str) -> None:
        """Start the file `rel` as `text` where none stands: a file whose shape is another
        capability's, such as a folder's evidence file."""
        if not (self.root / rel).exists():
            self.texts[rel] = text

    def take_away(self, rel: str) -> None:
        """Take the file `rel` away, where one lies there."""
        if (self.root / rel).is_file():
            self.taken_away.append(rel)

    @property
    def gone(self) -> list[str]:
        """Each file the write takes away, one it renames among them."""
        return [*self.moved, *self.taken_away]

    def record(self, key: str, value: Any) -> None:
        """Record `value` under `key` in the configuration."""
        self.settings[key] = value

    def written(self) -> dict[str, str]:
        """Every file of text the write changes, the configuration last where it records a
        value."""
        values: dict[str, Any] = dict(self.settings)
        if self.target.record:
            values[config.LOCATION] = self.location
        out = dict(self.texts)
        if values:
            path = self.root / CONFIG
            existing = path.read_text(encoding="utf-8") if path.is_file() else None
            try:
                out[CONFIG] = config.with_values(existing, values)
            except config.ConfigRefused as exc:
                raise Refused(str(exc)) from exc
        return out


# --- written, and undone ----------------------------------------------------------------------


class Undo:
    """What a write changed, so it can be taken back: each file's bytes from before, None where the
    write created it, and each folder it created."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.saved: list[tuple[Path, bytes | None]] = []
        self.made: list[Path] = []

    def __call__(self) -> list[str]:
        """Take every step back, the last first. Returns each file it could not put back."""
        left: list[str] = []
        for path, before in reversed(self.saved):
            try:
                if before is None:
                    path.unlink(missing_ok=True)
                else:
                    write_whole(path, before)
            except OSError:
                left.append(path.relative_to(self.root).as_posix())
        for folder in reversed(self.made):
            if folder.is_dir() and not any(folder.iterdir()):
                folder.rmdir()
        self.saved.clear()
        self.made.clear()
        return left


def commit(
    root: Path,
    written: Mapping[str, str],
    gone: Iterable[str] = (),
    folders: Iterable[str] = (),
    images: Mapping[str, bytes] | None = None,
) -> Undo:
    """Write each picture of `images`, then each file of `written`, whole, in its order, each new
    folder of `folders` moved in whole where its first file stands in that order, then take away
    each file `gone` names. Returns how to take the write back. Raises Refused, with every step
    taken back, where a path is not below `root`, is reached through a link, or a step fails."""
    undo = Undo(root)
    whole: dict[str, dict[str, str]] = {folder: {} for folder in folders}
    for rel, text in written.items():
        folder, _, name = rel.rpartition("/")
        if folder in whole:
            whole[folder][name] = text
    try:
        for rel, image in (images or {}).items():
            _write_file(root, rel, image, undo)
        for rel, text in written.items():
            folder = rel.rpartition("/")[0]
            if folder in whole:
                if whole[folder]:
                    _move_in(root, folder, whole[folder], undo)
                    whole[folder] = {}
                continue
            _write_file(root, rel, text.encode("utf-8"), undo)
        for rel in gone:
            path = _writable(root, rel)
            undo.saved.append((path, path.read_bytes()))
            path.unlink()
    except OSError as exc:
        left = undo()
        unrestored = f"; these could not be put back: {', '.join(left)}" if left else ""
        raise Refused(f"the write failed and was taken back: {exc}{unrestored}") from exc
    except BaseException:
        undo()
        raise
    return undo


def _write_file(root: Path, rel: str, data: bytes, undo: Undo) -> None:
    path = _writable(root, rel)
    _make_folders(root, path.parent, undo)
    undo.saved.append((path, path.read_bytes() if path.is_file() else None))
    write_whole(path, data)


def _move_in(root: Path, folder: str, held: Mapping[str, str], undo: Undo) -> None:
    """Put the new folder `folder` together, with the files `held` names, in a hidden one beside its
    place, which no command reads, then move it in. Only the folder's own path is looked at for a
    link: it is made here, and what `held` names stands right in it."""
    path = _writable(root, folder)
    _make_folders(root, path.parent, undo)
    staged = path.with_name(f".{path.name}.{secrets.token_hex(4)}")
    staged.mkdir()
    try:
        for name, text in held.items():
            (staged / name).write_bytes(text.encode("utf-8"))
        staged.rename(path)
    except BaseException:
        shutil.rmtree(staged, ignore_errors=True)
        raise
    undo.made.append(path)
    undo.saved += [(path / name, None) for name in held]


def _writable(root: Path, rel: str) -> Path:
    """The path `rel` names below `root`. Raises Refused where it is none, or is reached through a
    link."""
    relative = Path(rel)
    if relative.anchor or not relative.parts or ".." in relative.parts:
        raise Refused(
            f"`{rel}` is no path below the project's root, and a command writes only there"
        )
    path = root / relative
    for step in (path, *path.parents):
        if step == root:
            break
        if step.is_symlink():
            raise Refused(
                f"`{rel}` is reached through a link, and a command writes no file through one"
            )
    return path


def _make_folders(root: Path, folder: Path, undo: Undo) -> None:
    missing: list[Path] = []
    while folder != root and not folder.exists():
        missing.append(folder)
        folder = folder.parent
    for each in reversed(missing):
        each.mkdir()
        undo.made.append(each)


def write_whole(path: Path, data: bytes) -> None:
    """Write `data` to `path` whole: to a file beside it first, then moved into place."""
    handle, staged = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(data)
        os.replace(staged, path)
    except BaseException:
        Path(staged).unlink(missing_ok=True)
        raise
