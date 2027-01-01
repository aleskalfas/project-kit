"""A brand's house style, `house-style.yaml` in the brand's folder, beside its version folders
(visual-communication DEC-096 points 1 and 3): the brand's finish, the person's wishes about
the look of the brand or of one piece, and how the brand draws.

It is the project's own file, for any brand it draws in, the capability's own under `standard`
among them, so each finding on it is the project's to correct. No command draws from it.

- `house-style-place` fails a file of that name that lies anywhere but in the folder of a
  brand the location holds a version of: whoever draws reads it nowhere else, so what it holds
  would be lost in silence.
- `wish-piece` asks the project for attention: a wish names a piece the location does not hold,
  such as one renamed since.

Its binding is judged with every other file's (`checks.kind_of`), and its shape by the core's
data validation, so what neither takes is read no further here.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Mapping
from typing import Any

from _lib.files import FileError, read_bound
from _lib.findings import ATTENTION, FAILS, PROJECT, Finding
from _lib.libraries import FOLDER, Held
from _lib.places import BRAND, Lies, library_path, lies
from _lib.reading import ReadError

#: The kind of file, which names its schema.
KIND = "house-style"

#: The file, in a brand's folder.
FILE = "house-style.yaml"


def is_at(place: Lies) -> bool:
    """Whether a path of the library folder is a brand's house style: the file itself, where a
    brand's folder holds its versions."""
    return place.place.word == BRAND and place.version == FILE and not place.within


def is_named(rel: str) -> bool:
    """Whether the path `rel` ends in a house style's file name."""
    return rel.rpartition("/")[2] == FILE


def findings(held: Held, named: Iterable[str], pieces: Collection[str]) -> list[Finding]:
    """What the check finds on the files `named`, each a path relative to the project root that
    ends in a house style's name and that no other kind of file takes; `pieces` are the names of
    the pieces the location holds."""
    found: list[Finding] = []
    for rel in named:
        misplaced = _misplaced(held, rel)
        if misplaced is not None:
            found.append(misplaced)
            continue
        found.extend(_absent(rel, piece, at) for at, piece in _wishes_of(held, rel, pieces))
    return found


def _misplaced(held: Held, rel: str) -> Finding | None:
    """The finding on a house style that lies in no brand's folder, or None."""
    prefix = f"{held.location}/{FOLDER}/"
    at = lies(rel[len(prefix) :].split("/")) if rel.startswith(prefix) else None
    if at is not None and is_at(at):
        if at.place in held.named_at:
            return None
        why = f"`{library_path(held.location, at.place)}` holds no version of a brand"
    else:
        why = "it lies in no brand's folder"
    version = held.holding(rel)
    return Finding(
        "house-style-place",
        FAILS,
        f"`{rel}` is read by nobody who draws, since {why}: a brand's house style lies beside "
        f"the brand's version folders",
        file=rel,
        fix=f"move it to the folder of the brand it is of, `{prefix}<owner>/{BRAND}/{FILE}`, or, "
        f"where that brand keeps one, bring what it says into it",
        library=f"{version[0]}@{version[1]}" if version is not None else "",
    )


def _wishes_of(held: Held, rel: str, pieces: Collection[str]) -> list[tuple[int, str]]:
    """Each wish of the house style at `rel` whose piece is none of `pieces`: its place in the
    list, from 1, and the piece it names."""
    try:
        data = read_bound(held.root / rel, KIND)
    except (ReadError, FileError):
        return []
    wishes: Any = data.get("wishes")
    if not isinstance(wishes, list):
        return []
    return [
        (at, wish["piece"])
        for at, wish in enumerate(wishes, 1)
        if isinstance(wish, Mapping)
        and isinstance(wish.get("piece"), str)
        and wish["piece"] not in pieces
    ]


def _absent(rel: str, piece: str, at: int) -> Finding:
    return Finding(
        "wish-piece",
        ATTENTION,
        f"a wish names the piece `{piece}`, which the location does not hold, so no drawing "
        f"follows it",
        file=rel,
        where=f"wishes#{at}",
        fix="where the piece was renamed, name it by its new name; where it is gone, ask the "
        "person whose wish it is before you take the wish out",
        who=PROJECT,
    )
