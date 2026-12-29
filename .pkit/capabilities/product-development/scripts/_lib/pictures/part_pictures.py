"""The pictures one part of an exploration had looked at, kept on this computer until its report is
saved (DEC-010 points 5 and 6): a folder of the part's own in product-development's folder of the
agent workspace, which version control leaves out, with each picture's file and one file, the
ledger, of how many pages and looks the part has used, the last number it gave, and the pictures.

- **Counted before it is spent.** A look takes its pages and its looks first (`Ledger.take`), so
  calls at once never pass a count together, and one cut short has used what it took. The look at a
  picture that ended by time, or that could not start, is given back afterwards, once for each
  picture (`Ledger.give_back`), and so is one whose picture was not taken.
- **A number is never given again.** Once the report is saved, the ledger says so and gives none.

Whoever reads a ledger to change it holds the capability's lock."""

from __future__ import annotations

import json
import re
from collections.abc import Collection, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from _lib.common import ids, listing, writes
from _lib.common.writes import Refused
from _lib.pictures import field_pictures
from _lib.pictures.picture_limits import LookLimits

#: The folder of the agent workspace the pictures are kept in, relative to the project root.
WORKSPACE = ".agent-workspace/product-development/pictures"

#: Within it, where each site's turn is kept (`site_turns`).
TURNS = ".turns"

LEDGER = "ledger.json"
_VERSION = 1

#: How the file of a picture is named.
_PICTURE_FILE = re.compile(rf"{ids.PICTURE_CODE}\.(?:jpg|png)")


def refuse_unless_left_out(root: Path, folder: str = WORKSPACE) -> None:
    """Raise Refused where version control would take in the pictures `folder` holds."""
    try:
        left_out = listing.left_out(root, f"{folder}/{LEDGER}")
    except listing.ListingFailed as exc:
        raise Refused(f"it cannot be told whether git leaves the pictures out: {exc}") from exc
    if not left_out:
        raise Refused(
            f"git does not leave `{folder}/` out, so a commit could take in "
            f"pictures the person has not seen: `pkit sync` leaves the agent workspace out"
        )


@dataclass
class Ledger:
    """How many pages were asked for and looks used, the last number given, the pictures by their
    codes, the codes of those a look was given back for, and the report the pictures were saved
    with, None until then."""

    pages: int = 0
    looks: int = 0
    last: int = 0
    pictures: dict[str, Any] = field(default_factory=dict)
    given_back: list[str] = field(default_factory=list)
    report: str | None = None

    def take(self, keep: int, pages: int, looks: int, limits: LookLimits) -> None:
        """Count `pages` and `looks` as used, for a part that may keep `keep` pictures. Raises
        Refused, counting nothing, past either count."""
        for what, used, asked, most in (
            ("pages", self.pages, pages, keep * limits.pages),
            ("looks", self.looks, looks, keep * limits.looks),
        ):
            if used + asked > most:
                raise Refused(
                    f"this part has {most - used} of its {most} {what} left, and this asks for "
                    f"{asked}: it may keep {keep}, on the person's yes"
                )
        self.pages += pages
        self.looks += looks

    def next_code(self) -> str:
        """The code of one more picture, never given again."""
        self.last += 1
        return ids.picture_code(self.last)

    def give_back(self, code: str, most: int) -> None:
        """Take one look at the picture `code` off the count: once for each picture, and for `most`
        pictures of the part at the most."""
        if code not in self.given_back and len(self.given_back) < most:
            self.given_back.append(code)
            self.looks -= 1


@dataclass(frozen=True)
class PartPictures:
    """The folder of the pictures of the part `part` of `exploration`, in the project at `root`."""

    root: Path
    exploration: str
    part: str

    @property
    def rel(self) -> str:
        """The folder, relative to the project root."""
        return f"{WORKSPACE}/{self.exploration}/{self.part}"

    @property
    def folder(self) -> Path:
        return self.root / self.rel

    def file(self, code: str, picture: Mapping[str, Any]) -> Path:
        """Where the file of the picture whose code is `code` lies."""
        kind = picture[field_pictures.FILE][field_pictures.KIND]
        return self.folder / field_pictures.file_name(code, kind)

    def kept(self, ledger: Ledger, code: str) -> Mapping[str, Any]:
        """The picture `ledger` holds under `code`. Raises Refused where it holds none, or where the
        picture's file no longer holds what was kept."""
        picture = ledger.pictures.get(code)
        if picture is None:
            raise Refused(f"no look for the part `{self.part}` kept a picture `{code}`")
        try:
            image = self.file(code, picture).read_bytes()
        except OSError:
            image = b""
        if field_pictures.digest(image) != picture[field_pictures.FILE][field_pictures.SHA256]:
            raise Refused(
                f"the file of the picture `{code}` is gone or was changed since it was kept"
            )
        return picture

    def read(self) -> Ledger:
        """The ledger, a new one where none was written. Raises Refused where it cannot be read,
        since nothing then says what the part has used."""
        path = self.folder / LEDGER
        if not path.exists():
            return Ledger()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if data.pop("version") != _VERSION:
                raise ValueError("a version this command does not know")
            return Ledger(**data)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            raise Refused(
                f"`{path.relative_to(self.root)}`, which counts what the part has looked at, "
                f"cannot be read: {exc}"
            ) from exc

    def write(self, ledger: Ledger) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        text = json.dumps({"version": _VERSION, **vars(ledger)}, ensure_ascii=False, indent=1)
        writes.write_whole(self.folder / LEDGER, text.encode("utf-8"))

    def saved_with(self, report: str, codes: Collection[str]) -> int:
        """Keep the pictures `codes` alone, as those of `report`, and remove every other file of a
        picture. Returns how many files it removed; nothing where the part has no folder."""
        if not self.folder.is_dir():
            return 0
        ledger = self.read()
        ledger.report = report
        ledger.pictures = {code: ledger.pictures[code] for code in codes}
        self.write(ledger)
        kept = {self.file(code, picture).name for code, picture in ledger.pictures.items()}
        others = [
            path
            for path in self.folder.iterdir()
            if _PICTURE_FILE.fullmatch(path.name) and path.name not in kept
        ]
        for path in others:
            path.unlink(missing_ok=True)
        return len(others)
