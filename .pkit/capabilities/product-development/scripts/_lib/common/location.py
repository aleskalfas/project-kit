"""The location: the one folder that holds a project's principles and products,
`product-development/` at the repository's top until the configuration records another (DEC-002
point 1). A location must lie inside the repository, below its top, outside `.pkit/` and any hidden
folder, reached through no link, and be a folder where it exists; one that does not exist yet holds
nothing, which is no fault."""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from _lib.common import config

#: The location's default, at the repository's top.
DEFAULT = "product-development"


@dataclass(frozen=True)
class Location:
    """The location in use, relative to the project root, and whether the configuration records it
    or it is the default, not recorded yet."""

    path: str
    recorded: bool


def shape_problem(rel: str) -> str | None:
    """Why the repository-relative path `rel` cannot be the location, from its text alone, or
    None."""
    if rel in ("", "."):
        return "is the repository's top itself: name a folder within it"
    if any(unicodedata.category(char) == "Cc" for char in rel):
        return "holds a control character, such as a line feed or a tab"
    if "\\" in rel:
        return "holds a `\\`: write the path with `/`"
    if PurePosixPath(rel).is_absolute():
        return "is absolute: give a path relative to the repository's top"
    parts = rel.split("/")
    if "" in parts:
        return "has an empty segment, such as a trailing or a doubled `/`"
    if ".." in parts:
        return "lies outside the repository"
    if parts[0] == ".pkit":
        return "lies under `.pkit/`, the methodology's own folder"
    if any(part.startswith(".") for part in parts):
        return "lies under a hidden folder"
    return None


def problem(root: Path, rel: str) -> str | None:
    """Why `rel` cannot be the location, from its text and from what lies there, or None."""
    found = shape_problem(rel)
    if found is not None:
        return found
    target = root / rel
    for step in (target, *target.parents):
        if step == root:
            break
        if step.is_symlink():
            return f"is reached through the link {step.relative_to(root).as_posix()}"
    if target.exists() and not target.is_dir():
        return "is not a folder"
    return None


def recorded(root: Path) -> str | None:
    """The location the configuration records, or None. Raises config.ConfigRefused where the
    configuration cannot be read or records a location the rules refuse."""
    path = config.read(root).location
    if path is None:
        return None
    found = problem(root, path)
    if found is not None:
        raise config.ConfigRefused(f"{config.CONFIG} records the location `{path}`, which {found}")
    return path


def for_reading(root: Path) -> Location | None:
    """The location the check and the reading commands read: the recorded one, else the default;
    None where nothing is recorded and the default cannot be one, such as a file of that name.
    Raises config.ConfigRefused."""
    path = recorded(root)
    if path is not None:
        return Location(path, recorded=True)
    if problem(root, DEFAULT) is not None:
        return None
    return Location(DEFAULT, recorded=False)
