"""A location's owners as a tree (visual-communication DEC-084 point 6): every owner of the
library folder, nested ones under their parents, each with its libraries, by kind word, their
places, names and versions, and the base each brand builds on. The places are the layout
model's (`places`), read from the folders as `Held` reads them.

- **An owner** is listed under the owner that holds it, the top ones under the library folder,
  each in name order. Its libraries come first, in the order of the kind words, then the
  owners it holds. An owner that holds owners alone is listed too.
- **A library** shows its kind word, its name and its place, as every message names a library
  (`places.said`), then its versions, the newest first, each released or not, or that it
  cannot be read.
- **A brand** shows its base, by its name, its place and the major its versions name, or no
  base. Where its versions name different bases, as a released version keeps the base it was
  released with, each base is shown with the versions that name it.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from _lib import places
from _lib.libraries import FOLDER, BuildsOn, Held, LibraryError, Version
from _lib.places import BRAND, KIND_WORDS

#: The indent of each level of the tree.
INDENT = "  "


@dataclass
class _Owner:
    """An owner: the libraries it holds, by kind word, and the owners it holds, by name."""

    libraries: dict[str, str] = field(default_factory=dict)
    owners: dict[str, _Owner] = field(default_factory=dict)


def tree(held: Held) -> list[str]:
    """The lines of the tree of the owners of the library folder `held` reads: the folder,
    then each owner it holds, a level deeper for each owner nested."""
    top = _Owner()
    for name, place in held.places.items():
        owner = top
        for each in place.owners:
            owner = owner.owners.setdefault(each, _Owner())
        owner.libraries[place.word] = name
    lines = [f"{held.location}/{FOLDER}"]
    if not top.owners:
        return [*lines, f"{INDENT}no owner holds a library at a place"]
    lines.extend(_owners(held, top, 1))
    return lines


def _owners(held: Held, owner: _Owner, depth: int) -> list[str]:
    lines = []
    for name, held_owner in sorted(owner.owners.items()):
        lines.append(f"{INDENT * depth}{name}")
        for word in KIND_WORDS:
            if word in held_owner.libraries:
                library = held_owner.libraries[word]
                lines.append(f"{INDENT * (depth + 1)}{word}: {_library(held, library)}")
        lines.extend(_owners(held, held_owner, depth + 1))
    return lines


def _library(held: Held, name: str) -> str:
    """A library in words: its name and place, its versions, and for a brand its base."""
    place = held.place(name)
    versions = ", ".join(_version(held, name, version) for version in held.versions(name))
    said = f"{held.said(name)}: {versions}"
    if place is not None and place.word == BRAND:
        said += f"; {_bases(held, name)}"
    return said


def _version(held: Held, name: str, version: Version) -> str:
    if held.file_fault(name, version) is not None:
        return f"{version} cannot be read"
    return f"{version} {'released' if held.released(name, version) else 'not released'}"


def _bases(held: Held, name: str) -> str:
    """The base each version of the brand `name` names, with the versions that name it where
    they name more than one."""
    named: dict[BuildsOn | None, list[Version]] = {}
    for version in held.versions(name):
        if held.file_fault(name, version) is not None:
            continue
        try:
            base = held.library(name, version).base
        except LibraryError:
            continue
        named.setdefault(base, []).append(version)
    if not named:
        return "its base cannot be read"
    if len(named) == 1:
        return f"builds on {_base(held, next(iter(named)))}"
    shown = [
        f"{_base(held, base)}, in {', '.join(map(str, versions))}"
        for base, versions in named.items()
    ]
    return f"builds on {'; on '.join(shown)}"


def _base(held: Held, base: BuildsOn | None) -> str:
    if base is None:
        return "no brand"
    return f"{places.said(base.name, held.place(base.name))}, major {base.major}"
