"""Where a library lies in a location's library folder: its place, by owner and kind
(visual-communication DEC-084 points 1 to 3 and 5). Every library path a command reads or
writes is worked out here, so no other module computes one again.

- **The library folder** is `libraries/` in the location, and its list
  `libraries/libraries.yaml` (DEC-003 point 4).
- **An owner** is a folder of the library folder that holds libraries, other owners, or
  both, to any depth. **A kind word** is one of four fixed words, each holding one library
  of the matching kind: `foundations` and `parts` a component library, `brand` a brand and
  `notation` a notation (`KIND_WORDS`). A place's owners end at its first kind word.
- **A library's place** is its owners, then its kind word, joined by `/`, such as
  `standard/parts` or `boardgame/chess/brand` (`Place`). Each of its versions lies in a
  folder of its own at it, `<place>/<version>/` (`version_path`). A path within the library
  folder is read by `lies`, which finds the place, the version and the path within the
  version; a version that lies at no place is read by no command.
- **The reserved words.** No owner takes a kind word, nor `piece`, the word by which `use`
  names the piece itself. `standard` is the capability's: the one owner the capability's
  own libraries lie under, alone (DEC-084 point 2).
- **The base the folders give a brand** (`folder_bases`, DEC-084 point 3): the nearest
  brand above it, the brand of its parent owner or, where that owner holds none, of the
  nearest owner above it that does. The topmost brand of a chain, at any depth, builds on
  `standard/brand` or on none.

A place is found by the folders alone: the location's list records none, so a command
finds a library by the name in each version's `library.yaml` (DEC-084 point 5).

Standard library only.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from _lib.names import PIECE, is_name

#: The library folder, within the location.
FOLDER = "libraries"

#: The list of the project's libraries, within the location.
LIST = f"{FOLDER}/libraries.yaml"

#: The kind words (DEC-084 point 1), each with the kind of library its folder holds, as
#: the library's own file declares it.
FOUNDATIONS = "foundations"
BRAND = "brand"
NOTATION = "notation"
PARTS = "parts"
KIND_WORDS = {FOUNDATIONS: "components", BRAND: "brand", NOTATION: "notation", PARTS: "components"}

#: The owner the capability's own libraries lie under (DEC-084 point 2).
STANDARD = "standard"

#: The words no owner of a project's takes: the kind words, the piece's own word for
#: `use`, and the capability's owner.
RESERVED = (*KIND_WORDS, PIECE, STANDARD)


@dataclass(frozen=True, order=True)
class Place:
    """A library's place: its owners, outermost first, and its kind word."""

    owners: tuple[str, ...]
    word: str

    def __str__(self) -> str:
        return "/".join((*self.owners, self.word))

    @property
    def kind(self) -> str:
        """The kind of library its folder holds, as the library's own file declares it."""
        return KIND_WORDS[self.word]

    @classmethod
    def parse(cls, text: object) -> Place | None:
        """The place `text` spells, or None: at least one owner, then a kind word, each a
        name, and no owner a reserved word, save `standard` as the one owner."""
        if not isinstance(text, str):
            return None
        return _place(text.split("/"))


#: The capability's brand, which a brand under a top owner builds on, or on none.
STANDARD_BRAND = Place((STANDARD,), BRAND)


def _place(parts: Sequence[str]) -> Place | None:
    """The place `parts` spell, owners then a kind word, or None."""
    if len(parts) < 2 or parts[-1] not in KIND_WORDS:
        return None
    owners = tuple(parts[:-1])
    projects = all(is_name(owner) and owner not in RESERVED for owner in owners)
    if not projects and owners != (STANDARD,):
        return None
    return Place(owners, parts[-1])


@dataclass(frozen=True)
class Lies:
    """Where a path within the library folder lies: the place, the segment that names the
    version's folder, as it is spelt, and the path within that folder."""

    place: Place
    version: str
    within: tuple[str, ...]


def lies(parts: Sequence[str]) -> Lies | None:
    """Where the path whose segments within the library folder are `parts` lies, or None
    where it lies at no place: its owners end at its first kind word, which is no first
    segment, and a segment that names a version's folder follows it."""
    first = next((index for index, part in enumerate(parts) if part in KIND_WORDS), None)
    if first is None or first == 0 or len(parts) < first + 2:
        return None
    place = _place(parts[: first + 1])
    if place is None:
        return None
    return Lies(place, parts[first + 1], tuple(parts[first + 2 :]))


def library_path(location: str, place: Place) -> str:
    """The folder of the library at `place`, relative to the project root."""
    return f"{location}/{FOLDER}/{place}"


def version_path(location: str, place: Place, version: object) -> str:
    """The folder of a version of the library at `place`, relative to the project root."""
    return f"{library_path(location, place)}/{version}"


def word_of(kind: str, name: str) -> str:
    """The kind word a library of `kind`, as its file declares it, lies under: `foundations`
    for the capability's foundations, `parts` for any other component library."""
    if kind == "components":
        return FOUNDATIONS if name == FOUNDATIONS else PARTS
    return kind


def folder_bases(place: Place, brands: Iterable[Place]) -> tuple[Place | None, ...]:
    """The bases the folders give the brand at `place`, `brands` being the places that hold
    a brand: the nearest brand above it, alone, where one is; else, for the topmost brand of
    a chain, at any depth, `standard/brand` or none. The capability's own brand builds on
    none."""
    if place == STANDARD_BRAND:
        return (None,)
    held = set(brands)
    for depth in range(len(place.owners) - 1, 0, -1):
        above = Place(place.owners[:depth], BRAND)
        if above in held:
            return (above,)
    return (STANDARD_BRAND, None)
