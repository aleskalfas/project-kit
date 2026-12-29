"""The states of the location a comparison of a change reads: the change's head, the default
branch, and the default branch where the change left it (visual-communication DEC-085
point 6).

- **A state** (`State`) is the working tree, which is the change's head as a clone holds it,
  or a commit, as the default branch is. It lists the location's files and reads one of them
  as bytes, as git sees them, so each state is read alike.
- **Its series** (`Side.series`): each YAML file directly in the location's `series/`, by
  its name, read as a series, or None where it cannot be read as one, and its bytes, which
  tell whether a change touched it (`Side.texts`).
- **Its pieces** (`Side.pieces`): the name of each folder of `pieces/` that holds a file.
- **What a piece hands out** (`Side.handed`): whether it is final, by its state or by a version
  its record of exports names as handed out, the version, the position that version carries,
  and its files in `handed-out/`, by name, read only where asked (`Side.handed_files`). A
  record of exports that cannot be read makes a piece final with no version, as it makes it
  final to every command (`copies.why_final`).

Reads the location's files alone, through git for a commit.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from _lib import copies, records, series_pins
from _lib import location as loc
from _lib import series as sr
from _lib.files import FileError, load_bound
from _lib.fingerprint import HANDED_OUT
from _lib.reading import ReadError


class State:
    """A state of the repository at `root`, read through git: the working tree, or a commit.
    `said` names it in a message."""

    def __init__(self, root: Path, commit: str | None, said: str) -> None:
        self.root = root
        self.commit = commit
        self.said = said

    def files(self, folder: str) -> list[str]:
        """The files under `folder`, relative to the root, in path order. Raises
        location.GitFailed."""
        if self.commit is None:
            return loc.files(self.root, folder)
        return loc.files_at(self.root, self.commit, folder)

    def blob(self, rel: str) -> bytes:
        """The bytes of the file `rel`, one `files` lists. Raises location.GitFailed, and
        OSError for the working tree."""
        if self.commit is None:
            return (self.root / rel).read_bytes()
        return loc.file_at(self.root, self.commit, rel)


@dataclass(frozen=True)
class Handed:
    """What a piece hands out at a state: whether it is final, the version handed out, and
    the position that version carries, each None where there is none or it cannot be read."""

    final: bool = False
    version: int | None = None
    position: int | None = None


#: A piece that is not final.
NOT_FINAL = Handed()

#: A piece final with no version this reading can name: by its state alone, or by a record
#: of exports that cannot be read.
FINAL_UNNAMED = Handed(final=True)


@dataclass
class Side:
    """What the comparison reads of the location at one state."""

    state: State
    location: str
    series: dict[str, sr.Series | None]
    texts: dict[str, bytes]
    pieces: frozenset[str]
    listed: frozenset[str]
    _handed: dict[str, Handed] = field(default_factory=dict)

    @classmethod
    def read(cls, state: State, location: str) -> Side:
        """The location `location` at `state`. Raises location.GitFailed and OSError."""
        listed = frozenset(state.files(location))
        folder = f"{location}/{sr.FOLDER}/"
        texts: dict[str, bytes] = {}
        series: dict[str, sr.Series | None] = {}
        for rel in sorted(listed):
            rest = rel[len(folder) :] if rel.startswith(folder) else ""
            if not rest or "/" in rest or not rest.endswith(".yaml"):
                continue
            name = rest[: -len(".yaml")]
            texts[name] = state.blob(rel)
            series[name] = sr.parse(name, rel, texts[name])
        pieces = f"{location}/{copies.PIECES}/"
        held = frozenset(
            rel[len(pieces) :].split("/")[0] for rel in listed if rel.startswith(pieces)
        )
        return cls(state, location, series, texts, held, listed)

    def file(self, piece: str, name: str) -> str:
        """The path of the file `name` in the piece `piece`'s folder."""
        return f"{self.location}/{copies.PIECES}/{piece}/{name}"

    def handed(self, piece: str) -> Handed:
        """What the piece `piece` hands out here; not final where the location lacks it."""
        if piece not in self._handed:
            self._handed[piece] = self._read_handed(piece) if piece in self.pieces else NOT_FINAL
        return self._handed[piece]

    def handed_files(self, piece: str) -> dict[str, bytes]:
        """The piece `piece`'s files in `handed-out/`, by their names there, with their
        bytes."""
        folder = self.file(piece, f"{HANDED_OUT}/")
        return {
            rel[len(folder) :]: self.state.blob(rel)
            for rel in sorted(self.listed)
            if rel.startswith(folder)
        }

    def _read_handed(self, piece: str) -> Handed:
        by_state = self._bound(self.file(piece, copies.PIECE_FILE), "piece").get("state")
        record_file = self.file(piece, copies.EXPORTS_FILE)
        if record_file not in self.listed:
            return FINAL_UNNAMED if by_state == copies.FINAL else NOT_FINAL
        try:
            record = load_bound(self.state.blob(record_file), record_file, "exports")
            number = copies.handed_out_in(record, record_file)
        except (ReadError, FileError, records.RecordError):
            return FINAL_UNNAMED
        if number is None:
            return FINAL_UNNAMED if by_state == copies.FINAL else NOT_FINAL
        made = series_pins.final_of(record, number)
        return Handed(True, number, None if made is None else made.made.position)

    def _bound(self, rel: str, kind: str) -> Mapping[str, Any]:
        """The value of the file `rel` of `kind`, or nothing where it is missing or cannot be
        read."""
        if rel not in self.listed:
            return {}
        try:
            return load_bound(self.state.blob(rel), rel, kind)
        except (ReadError, FileError):
            return {}
