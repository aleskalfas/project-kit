"""The asset folders a project names, and how a file in one is found (visual-communication
DEC-101 points 1, 2 and 5).

- **The folders** (`folders`) are those the configuration names under `assets:`, each by a name,
  with `shared` always among them: `assets` in the location where the configuration gives it no
  folder. Two names may give one folder. What breaks the rule of where a folder may lie is a
  finding on the configuration (`folder_findings`).
- **An asset's name** is its folder's name and its path there, as `shared/ship/ship.glb`
  (`is_asset`). It is compared as it is written, before any path is made of it, with what a path in
  content may hold (DEC-056 point 2), so no name leads out of its folder.
- **Found** (`find`) as a picture file is: by its exact name, among the files version control
  lists, and never through a link.

Nothing here knows what kind of file an asset is, so each kind reads its own.
"""

from __future__ import annotations

import unicodedata
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path

from _lib import grant
from _lib import location as loc
from _lib.findings import ATTENTION, FAILS, Finding
from _lib.names import name_problem
from _lib.reading import ReadError, read_yaml
from _lib.root import CONFIG

#: The configuration's key that names the folders.
KEY = "assets"

#: The name that is always there, and the folder in the location it gives where the project gives
#: it none. The designer and the command that saves a model write only in its folder.
SHARED = "shared"
DEFAULT = "assets"

#: The location's folders for other files, in which no asset folder lies.
OTHERS = ("libraries", "pieces", "series", "code", "fonts")

#: The labels of the findings: on a folder; on a name; on one that finds no file, or a link; on a
#: file version control cannot list; and on the designer's grant.
FOLDER = "asset-folder"
NAME = "asset-name"
MISSING = "asset-missing"
LINK = "asset-link"
UNLISTED = "asset-unlisted"
NOT_GRANTED = "asset-folder-not-granted"

#: The characters no path in content holds, beside those of `_REFUSED_CATEGORIES`.
_REFUSED = frozenset("\\*?[")

#: The kinds of character no name holds: a control character, and a lone surrogate, which no
#: output can be written with.
_REFUSED_CATEGORIES = frozenset({"Cc", "Cs"})


@dataclass(frozen=True)
class Found:
    """An asset's file: the name the piece gives it, and its path from the repository's top."""

    name: str
    path: str


@dataclass(frozen=True)
class Missing:
    """Why a name finds no file: the label of its finding, why, and what mends it."""

    code: str
    why: str
    fix: str


def is_asset(name: object) -> bool:
    """Whether `name` names a file in an asset folder, rather than one of the piece's own."""
    return isinstance(name, str) and "/" in name


def given(root: Path) -> Mapping[object, object]:
    """What the configuration names under `assets:`, as written. Raises LocationRefused where the
    configuration cannot be read, or names them in no mapping."""
    target = root / CONFIG
    try:
        data = read_yaml(target) if target.is_file() else None
    except ReadError as exc:
        raise loc.LocationRefused(f"{CONFIG} cannot be read: {exc}") from exc
    held = data.get(KEY) if isinstance(data, Mapping) else None
    if held is None:
        return {}
    if not isinstance(held, Mapping):
        raise loc.LocationRefused(
            f"{CONFIG} gives `{KEY}:` no mapping of each name to its folder, as "
            f"`{KEY}: {{product: src/assets}}`"
        )
    return held


def folders(root: Path, location: str) -> dict[str, str]:
    """Each asset folder that may be read, by its name, relative to the repository's top: those
    whose place breaks a rule are left out, which `folder_findings` says. Raises
    LocationRefused."""
    held = {SHARED: f"{location}/{DEFAULT}", **given(root)}
    return {
        str(name): str(folder)
        for name, folder in held.items()
        if name_problem(name, "a folder's") is None and _misplaced(root, location, folder) is None
    }


def _misplaced(root: Path, location: str, folder: object) -> str | None:
    """Why `folder` cannot be an asset folder, or None."""
    if not isinstance(folder, str):
        return "is no folder's path"
    problem = loc.problem(root, folder)
    if problem is not None:
        return problem
    if grant.covers(folder, location):
        return f"holds the location `{location}`, whose files are no assets"
    within = folder.removeprefix(f"{location}/")
    if within != folder and within.split("/")[0] in OTHERS:
        return f"lies in `{location}/{within.split('/')[0]}/`, which holds other files"
    return None


def folder_findings(root: Path, location: str) -> Iterator[Finding]:
    """What is wrong with the folders the configuration names (DEC-101 point 1). One that lies
    where none may fails, as does one inside another. One named `shared` outside the location,
    where the designer's grant does not reach it, asks for attention, with the line to add.
    Raises LocationRefused."""
    readable = folders(root, location)
    for name, folder in given(root).items():
        why = name_problem(name, "an asset folder's")
        if why is None:
            problem = _misplaced(root, location, folder) or _nested(str(folder), readable)
            why = None if problem is None else f"the folder `{folder}` {problem}"
        if why is not None:
            yield Finding(
                FOLDER,
                FAILS,
                f"the asset folder `{name}`: {why}",
                file=CONFIG,
                where=f"{KEY}.{name}",
                fix="name a folder in the repository, outside `.pkit/` and hidden folders, and "
                f"outside `{location}/` or in a folder of its own there",
            )
    yield from _not_granted(root, location, readable.get(SHARED))


def _nested(folder: str, readable: Mapping[str, str]) -> str | None:
    """Why `folder` lies inside another of the folders `readable`, or None. Two names may give one
    folder."""
    for name, other in readable.items():
        if other != folder and grant.covers(other, folder):
            return f"lies inside `{other}`, the folder named `{name}`"
    return None


def _not_granted(root: Path, location: str, shared: str | None) -> Iterator[Finding]:
    if shared is None or grant.covers(location, shared):
        return
    try:
        held = grant.granted(root)
        paths = [grant.relative(root, path) for path in held.paths or ()] if held else []
    except ReadError:
        return  # the check of the grant says it
    if held is None or any(path and grant.covers(path, shared) for path in paths):
        return
    yield Finding(
        NOT_GRANTED,
        ATTENTION,
        f"the folder named `{SHARED}`, `{shared}`, lies outside the location, and the designer's "
        f"grant does not name it, so the designer can put no asset there",
        file=grant.OVERLAY,
        where=held.key,
        fix=f"add the line `- {shared}` to {held.line}",
        who="whoever keeps the agents overlay",
    )


def find(
    root: Path,
    location: str,
    name: str,
    *,
    listed: Callable[[Path, str], list[str]] = loc.listed,
) -> Found | Missing:
    """The file the asset's name `name` finds, or why it finds none. `listed` gives a folder's
    files as version control lists them, for a caller that keeps each listing. Raises
    LocationRefused."""
    problem = name_shape(name)
    if problem is not None:
        return Missing(NAME, problem, "name the folder, then the file's path in it")
    folder, _, within = name.partition("/")
    held = folders(root, location)
    if folder not in held:
        known = ", ".join(f"`{each}`" for each in sorted(held))
        return Missing(
            NAME,
            f"the configuration names no asset folder `{folder}` (it names {known})",
            f"name one of them, or name `{folder}` under `{KEY}:` in {CONFIG}",
        )
    path = f"{held[folder]}/{within}"
    try:
        files = listed(root, held[folder])
        why = None if path in files else _why_missing(root, path, files)
    except loc.GitFailed as exc:
        return Missing(UNLISTED, f"git cannot list the files of `{held[folder]}/`: {exc}", "")
    if why is not None:
        return Missing(MISSING, why, f"add `{path}`, or name another")
    if (root / path).is_symlink():
        return Missing(
            LINK,
            f"`{path}` is a symbolic link, which another clone may lack",
            f"put the file itself at `{path}`",
        )
    return Found(name, path)


def _why_missing(root: Path, path: str, listed: list[str]) -> str:
    alike = next((each for each in listed if each.lower() == path.lower()), None)
    if alike is not None:
        return f"there is no `{path}`, and a name finds a file by its exact case: `{alike}`"
    if not (root / path).is_file():
        return f"there is no `{path}`"
    if loc.ignored(root, [path]):
        return f"`{path}` lies there, and git ignores it, so no clone holds it"
    return (
        f"`{path}` lies there, and git lists no file by that exact path: a folder of it may differ "
        "in case, or belong to another repository"
    )


def name_shape(name: str) -> str | None:
    """Why `name` is no asset's name, read from its text alone, or None: it holds what no path in
    content may (DEC-056 point 2)."""
    if name.startswith("/"):
        return "it starts with `/`, and an asset is named by its folder's name first"
    if any(part == "" for part in name.split("/")):
        return "it holds an empty name, such as a doubled or a trailing `/`"
    if any(part in (".", "..") for part in name.split("/")):
        return "it holds `.` or `..`"
    held = sorted(
        {
            each
            for each in name
            if each in _REFUSED or unicodedata.category(each) in _REFUSED_CATEGORIES
        }
    )
    if held:
        return f"it holds {', '.join(repr(each) for each in held)}"
    return None
