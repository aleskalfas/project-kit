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

- **A reference** (`Reference`, DEC-084 point 4) is how a person names a library in a piece
  or to a command: by its name or by its place, told apart by its segments. A component
  is `<library>/<component>`, two segments, by the library's name, or `<place>/<component>`,
  three or more, by its place, whose owners end at its first kind word (`component_reference`).
  A brand, a notation or a library named alone is a name where it is one segment, and a
  place where it holds a `/` (`library_reference`). No component takes a kind word as its
  name. Which library a place holds the location's versions say (`libraries.Held.name_of`).
- **A message names a library by both** (`said`): its name, and its place where it lies at
  one.
- **A library a project starts or moves** lies at a place of its own (`own_place`): no
  owner `standard`, nor any other reserved word, and no `foundations`; an owner it moves
  goes under owners of its own the same way (`own_owners`). A library's name is proposed
  from its place (`name_from`), such as `boardgame-chess-brand` (DEC-084 points 4 and 6).

Standard library only.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Sequence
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

#: The capability's foundations, which only `standard` holds.
STANDARD_FOUNDATIONS = Place((STANDARD,), FOUNDATIONS)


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


def own_place(text: str) -> Place:
    """The place `text` gives a library of a project's own, which a person starts or moves
    there (DEC-084 points 1, 2 and 6): at least one owner, then a kind word, no owner a
    reserved word, and a kind word other than `foundations`, which only `standard` holds.
    Raises Unresolved, saying which of these it breaks."""
    parts = text.split("/")
    if len(parts) < 2 or parts[-1] not in KIND_WORDS:
        raise Unresolved(
            f"`{text}` is no library's place: a place is its owners, then a kind word, "
            f"{_words(KIND_WORDS)}, such as `acme/brand` or `boardgame/chess/parts`",
            "name the owners, then the kind word of the library",
        )
    owners, word = _own_owners(parts[:-1], text), parts[-1]
    if word == FOUNDATIONS:
        raise Unresolved(
            f"`{text}` lies under the kind word `{FOUNDATIONS}`, which only `{STANDARD}` holds: "
            f"the foundations are the capability's own",
            f"name a component library of the project's at `{Place(owners, PARTS)}`",
        )
    return Place(owners, word)


def own_owners(text: str) -> tuple[str, ...]:
    """The owners `text` names, outermost first, for an owner of a project's own, which a
    person moves there (DEC-084 points 1 and 6): each a name, and none a reserved word, so
    neither `standard` nor a kind word. Raises Unresolved, saying which of these it breaks."""
    return _own_owners(text.split("/"), text)


def _own_owners(owners: Sequence[str], text: str) -> tuple[str, ...]:
    """`owners`, which `text` names, where each is an owner of a project's own. Raises
    Unresolved."""
    for owner in owners:
        if owner == STANDARD:
            raise Unresolved(
                f"`{text}` lies under `{STANDARD}`, which holds the capability's own libraries "
                f"alone",
                "name an owner of the project's",
            )
        if owner in RESERVED:
            raise Unresolved(
                f"`{text}` names the owner `{owner}`, a reserved word, which no owner takes: "
                f"the kind words name libraries' folders, and `{PIECE}` names the piece itself",
                "name the owner with a name that is no reserved word",
            )
        if not is_name(owner):
            raise Unresolved(
                f"`{text}` names the owner `{owner}`, which is no name of lower-case words "
                f"joined by hyphens",
                "name each owner with lower-case words of letters and digits",
            )
    return tuple(owners)


def name_from(place: Place) -> str:
    """The name a library started at `place` is proposed (DEC-084 point 4): its owners, then
    its kind word, joined by hyphens, such as `boardgame-chess-brand`."""
    return "-".join((*place.owners, place.word))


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


# --- references ---------------------------------------------------------------------------------


def said(label: str, place: Place | None) -> str:
    """A library as a message names it (DEC-084 point 4): `label`, its name or
    `<name>@<version>`, then its place where it lies at one."""
    return f"`{label}` (at `{place}`)" if place is not None else f"`{label}`"


class Unresolved(ValueError):
    """A reference that names no library: the message says why, and `fix` how to correct it."""

    def __init__(self, message: str, fix: str) -> None:
        super().__init__(message)
        self.fix = fix


@dataclass(frozen=True)
class Reference:
    """A library as a person names it (DEC-084 point 4): by its name, or by its place.
    `text` is the reference as written, a component's whole `use` where it names one;
    `name` is the library's name where it names one, and `place` its place where it names
    one."""

    text: str
    name: str | None = None
    place: Place | None = None


def library_reference(text: object, words: Collection[str] = tuple(KIND_WORDS)) -> Reference:
    """The library `text` names alone, such as a piece's brand or a notation, or a library a
    person types to a command: by its name where it is one segment, by its place where it
    holds a `/`, the place's kind word one of `words`. Raises Unresolved for another shape."""
    if not isinstance(text, str):
        raise Unresolved(f"`{text}` names no library", "name a library by its name or its place")
    if "/" not in text:
        if not is_name(text):
            raise Unresolved(
                f"`{text}` is no library's name: lower-case words of letters and digits joined "
                f"by hyphens",
                "name a library by its name, such as `starter`, or by its place, such as "
                "`standard/parts`",
            )
        return Reference(text, name=text)
    place = Place.parse(text)
    if place is None:
        raise Unresolved(
            f"`{text}` is no library's place: a place is its owners, then a kind word, "
            f"{_words(KIND_WORDS)}, such as `standard/parts` or `boardgame/chess/brand`",
            "name the library's place, or its name",
        )
    if place.word not in words:
        raise Unresolved(
            f"`{text}` is a place under the kind word `{place.word}`, and what it names lies "
            f"under {_words(words)}",
            f"name the place under the same owners with that word, such as "
            f"`{Place(place.owners, sorted(words)[0])}`",
        )
    return Reference(text, place=place)


def component_reference(text: object) -> tuple[Reference, str]:
    """The library and the component a `use` names (DEC-084 point 4): `<library>/<component>`,
    two segments, by the library's name, or `piece/<component>` for a component of the piece
    itself; else `<place>/<component>`, three segments or more, by the library's place, whose
    owners end at its first kind word. Raises Unresolved for another shape, and for a
    component named with a kind word, which no component takes."""
    if not isinstance(text, str):
        raise Unresolved(f"`{text}` names no component", "name it as `<library>/<component>`")
    parts = text.split("/")
    if len(parts) < 2:
        raise Unresolved(
            f"`{text}` is no component: it is `<library>/<component>` or `<place>/<component>`",
            "name the component's library, or its place, before it",
        )
    component = parts[-1]
    if component in KIND_WORDS:
        raise Unresolved(
            f"`{text}` ends in the kind word `{component}`, and no component takes a kind word "
            f"as its name",
            f"name the component after the place, as `{text}/<component>`",
        )
    if not is_name(component):
        raise Unresolved(
            f"`{text}` names the component `{component}`, which is no name of lower-case words",
            "name the component by its name",
        )
    if len(parts) == 2:
        if not is_name(parts[0]):
            raise Unresolved(
                f"`{text}` is not `<library>/<component>`: `{parts[0]}` is no library's name",
                "name the library by its name, or by its place",
            )
        return Reference(text, name=parts[0]), component
    place = _place(parts[:-1])
    if place is None:
        shown = "/".join(parts[:-1])
        raise Unresolved(
            f"`{text}` names `{shown}`, which is no library's place: a place is its owners, "
            f"then a kind word, {_words(KIND_WORDS)}, and its owners end at its first kind word",
            "name the component as `<owners>/<kind word>/<component>`, such as "
            "`standard/parts/card`, or as `<library>/<component>`",
        )
    return Reference(text, place=place), component


def _words(words: Iterable[str]) -> str:
    return ", ".join(f"`{word}`" for word in words)
