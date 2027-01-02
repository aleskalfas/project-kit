"""The pictures and the drawings a piece shows from the asset folders a project names
(visual-communication DEC-101 points 2, 4 and 5).

`assets` finds a file by its name. Here it is read, by the rules of its own kind: a picture's
encodings (`pictures`, DEC-025 point 5), and what a drawing's file may hold (`svg_drawings`,
DEC-097 point 3). A 3D model is `models`'.

- **Judged as the piece's own files are** (`AssetFiles.judge`, `AssetFiles.drawing`), each once. A
  finding fails where the piece names the file, since the file itself may serve other work. A final
  piece's take none (DEC-002 point 7).
- **Its kind is its extension's,** in capitals or not, as its owner named it.
- **An input under the name the piece gives it** (`AssetFiles.hashes`): the hash of the file's own
  bytes, and where there are none to read, of why. So a file that appears, or comes out of a
  large-file store, changes the input too.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from _lib import assets, drawing_files, pictures, svg_drawings
from _lib import location as loc
from _lib.findings import FAILS, Finding
from _lib.reading import canonical_bytes, sha256


@dataclass(frozen=True)
class Unread:
    """Why an asset cannot be read as what the piece shows: the label of its finding, why, and
    what mends it."""

    code: str
    why: str
    fix: str


class AssetFiles:
    """The asset folders of the project at `root`, whose work lies in `location`, as one piece
    reads them; `final` where that piece is. Each folder is listed once, and each file judged
    once."""

    def __init__(self, root: Path, location: str, *, final: bool = False) -> None:
        self.root = root
        self.location = location
        self.final = final
        #: Each name the piece's scenes asked for, whether or not it found a file.
        self.asked: set[str] = set()
        self._listed = cache(loc.listed)
        self._pictures: dict[str, pictures.Picture | Unread] = {}
        self._drawings: dict[str, svg_drawings.Drawing | Unread] = {}

    def judge(self, name: str, *, named: str, file: str, where: str) -> pictures.Judged:
        """The picture `name` names, which `named` gives in words, at `where` in `file`."""
        self.asked.add(name)
        if name not in self._pictures:
            self._pictures[name] = self._picture(name)
        held = self._pictures[name]
        if isinstance(held, Unread):
            return pictures.Judged(None, self._findings([held], name, named, file, where))
        return pictures.Judged(held)

    def drawing(self, name: str, *, named: str, file: str, where: str) -> drawing_files.Judged:
        """The drawing `name` names, as `judge` takes a picture's."""
        self.asked.add(name)
        if name not in self._drawings:
            self._drawings[name] = self._drawing(name)
        held = self._drawings[name]
        if isinstance(held, Unread):
            return drawing_files.Judged(None, self._findings([held], name, named, file, where))
        broken = [Unread(each.code, f"it {each.message}", each.fix) for each in held.problems]
        return drawing_files.Judged(held, self._findings(broken, name, named, file, where))

    def file(self, name: str) -> Path:
        """Where the file `name` names lies. Raises ValueError for a name that finds none, which
        `judge` and `drawing` say first."""
        found = self._find(name)
        if isinstance(found, Unread):
            raise ValueError(f"`{name}` finds no file: {found.why}")
        return self.root / found

    def hashes(self, names: Iterable[str]) -> dict[str, str]:
        """The hash of what each of `names` gives now, by the name."""
        return {name: self._hash(name) for name in names}

    def _hash(self, name: str) -> str:
        data = self._bytes(name)
        if isinstance(data, Unread):
            return sha256(canonical_bytes({"unread": data.why}))
        return sha256(data)

    def _picture(self, name: str) -> pictures.Picture | Unread:
        extension = name.rpartition(".")[2].lower()
        if extension == svg_drawings.EXTENSION:
            return Unread(
                assets.NAME,
                "it is a drawing's name, and content names a picture, a PNG or a JPEG",
                "show the drawing by the `file` of an image in a component of the piece",
            )
        if extension not in pictures.EXTENSIONS:
            return Unread(
                assets.NAME,
                "it is no picture's name, which ends in `.png`, `.jpg` or `.jpeg`",
                "name a PNG or a JPEG",
            )
        data = self._bytes(name)
        if isinstance(data, Unread):
            return data
        try:
            return pictures.read(data, name)
        except pictures.Refused as refused:
            return Unread(refused.code, refused.message, refused.fix)

    def _drawing(self, name: str) -> svg_drawings.Drawing | Unread:
        data = self._bytes(name)
        if isinstance(data, Unread):
            return data
        try:
            return svg_drawings.read(data)
        except svg_drawings.Unreadable as unreadable:
            problem = unreadable.problem
            return Unread(problem.code, f"it {problem.message}", problem.fix)

    def _bytes(self, name: str) -> bytes | Unread:
        """The bytes of the file `name` names, or why there are none to read: a large-file store
        keeps them, which the engine does not read, for now."""
        path = self._find(name)
        if isinstance(path, Unread):
            return path
        try:
            stored = bool(loc.in_store(self.root, [path]))
            data = pictures.plain_bytes(self.root / path)
        except loc.GitFailed as exc:
            return Unread(assets.UNLISTED, f"git cannot say who keeps `{path}`: {exc}", "")
        except OSError as exc:
            why = f"`{path}` cannot be read: {exc.strerror or exc}"
            return Unread(pictures.UNREADABLE, why, "make it a file the check can read")
        if stored or pictures.is_pointer(data):
            return Unread(
                pictures.STORED,
                f"a large-file store keeps `{path}`, so its own bytes are not committed, and the "
                "engine reads no store",
                f"take `{path}` out of the store, and commit its own bytes",
            )
        return data

    def _find(self, name: str) -> str | Unread:
        """The path of the file `name` names, from the repository's top, or why there is none."""
        try:
            found = assets.find(self.root, self.location, name, listed=self._listed)
        except loc.LocationRefused as exc:
            return Unread(assets.FOLDER, str(exc), "")
        if isinstance(found, assets.Missing):
            return Unread(found.code, found.why, found.fix)
        return found.path

    def _findings(
        self, held: Iterable[Unread], name: str, named: str, file: str, where: str
    ) -> tuple[Finding, ...]:
        if self.final:
            return ()
        return tuple(
            Finding(
                each.code,
                FAILS,
                f"{named} names the asset `{name}`: {each.why}",
                file=file,
                where=where,
                fix=each.fix,
            )
            for each in held
        )
