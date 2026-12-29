"""The folder a variant's specification is written into, and what it holds
(lean-business DEC-007 point 3).

- **The default** (`default`): `handoff/<idea>--<variant>/` at the repository's root, the
  same folder for every version, so none needs naming and a reader finds the latest in one
  place.
- **Only on ground the project owns outright** (`problem`). A folder named with `--to` is
  read against the repository's root, and refused, as the default is: outside the
  repository; the repository's top; under `.pkit/`, which sync overwrites; hidden; holding
  a control character; reached through a link; in the ideas' location, which holds only
  what a person wrote or decided; in a documentation root the backbone's configuration
  records, or its default, `docs/`, where none is (COR-049); and in a working folder another
  installed capability records in its configuration as its `location`. A person who wants
  the specification elsewhere copies the folder, as their own act.
- **The command's own folder** (`read`): one that does not exist yet, holds nothing but
  hidden files, or holds a specification's `.json` file of this variant. One whose `.json`
  file names another idea or variant is refused, naming whose it is; one that holds files
  but no specification's `.json` file is refused too. In its own folder, the command writes
  only the specification's files and removes those it wrote for another version of the
  variant (`versioned`), and leaves every other file as it is.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

from _lib import handoff_files, layout, listing
from _lib import location as locations
from _lib.editing import Refused
from _lib.reading import ReadError, as_mapping, read_yaml
from _lib.root import CAPABILITIES_DIR, CAPABILITY

#: The folder that holds each variant's specification by default, at the repository's root.
DEFAULT_PARENT = "handoff"

#: The backbone's configuration, which records the documentation roots (COR-049).
BACKBONE_CONFIG = ".pkit/project/config.yaml"

#: A documentation root where the configuration records none.
DEFAULT_DOCS = "docs"

#: The key of a capability's configuration that records the folder it works in.
LOCATION_KEY = "location"


def default(variant: str) -> str:
    """The folder a variant's specification is written into where none is named."""
    return f"{DEFAULT_PARENT}/{variant}"


def _normal(rel: str) -> str:
    """A folder as a path relative to the repository's root, with no leading `./` or trailing
    `/`."""
    trimmed = rel.strip()
    while trimmed.startswith("./"):
        trimmed = trimmed[2:]
    return trimmed.rstrip("/")


def _inside(rel: str, folder: str) -> bool:
    return rel == folder or PurePosixPath(rel).is_relative_to(folder)


def _docs_roots(root: Path) -> list[str]:
    """The documentation roots the backbone's configuration records, each its default where
    it records none or one that does not read (COR-049 point 7)."""
    try:
        data = as_mapping(read_yaml(root / BACKBONE_CONFIG))
    except ReadError:
        data = {}
    docs = as_mapping(data.get("docs"))
    found = []
    for audience in ("user", "internal"):
        given = docs.get(audience)
        found.append(_normal(given) if isinstance(given, str) and _normal(given) else DEFAULT_DOCS)
    return list(dict.fromkeys(found))


def _working_folders(root: Path) -> list[tuple[str, str]]:
    """Each folder another installed capability records as its `location`, with the
    capability's name."""
    found: list[tuple[str, str]] = []
    folder = root / CAPABILITIES_DIR
    if not folder.is_dir():
        return found
    for config in sorted(folder.glob("*/project/config.yaml")):
        name = config.parent.parent.name
        if name == CAPABILITY:
            continue
        try:
            given = as_mapping(read_yaml(config)).get(LOCATION_KEY)
        except ReadError:
            continue
        if isinstance(given, str) and _normal(given):
            found.append((_normal(given), name))
    return found


def problem(root: Path, rel: str, ideas: str) -> str | None:
    """Why the folder `rel`, relative to the repository's root, cannot take a specification,
    where the ideas live in `ideas`; or None."""
    folder = _normal(rel)
    found = locations.problem(root, folder)
    if found is not None:
        return found
    if _inside(folder, ideas):
        return f"lies in the ideas' location, `{ideas}/`, which holds only what a person wrote"
    for docs in _docs_roots(root):
        if _inside(folder, docs):
            return f"lies in the documentation root `{docs}/`, whose rules bind its files"
    for working, owner in _working_folders(root):
        if _inside(folder, working):
            return f"lies in `{working}/`, the folder the {owner} capability works in"
    return None


def chosen(root: Path, given: str | None, variant: str, ideas: str) -> str:
    """The folder a hand-off of `variant` writes into: `given`, or the default. Raises
    Refused where it cannot take the specification."""
    folder = _normal(given) if given is not None else default(variant)
    found = problem(root, folder, ideas)
    if found is not None:
        raise Refused(
            f"the folder `{given if given is not None else folder}` {found}. A specification "
            f"is written only inside this repository, on ground the project owns outright; "
            f"to have it elsewhere, copy the folder there yourself"
        )
    return folder


@dataclass
class Folder:
    """What a variant's folder holds: the specification's `.json` file of the variant it
    held last, the version it holds and its data, and the name of each file it holds of any
    version of the variant's specification."""

    rel: str
    held: Mapping[str, Any] | None = None
    held_version: int | None = None
    held_unread: str | None = None
    versioned: list[str] = field(default_factory=list)


def read(root: Path, rel: str, variant: str) -> Folder:
    """What the folder `rel` holds of `variant`'s specification. Raises Refused where it is
    another's: it holds another variant's specification, or files but no specification's
    `.json` file."""
    found = Folder(rel)
    target = root / rel
    if not target.is_dir():
        return found
    names = sorted(path.name for path in target.iterdir() if not listing.hidden(path.name))
    ours: list[tuple[int, str, Mapping[str, Any] | None]] = []
    for name in names:
        stem, dot, suffix = name.rpartition(".")
        if dot and f".{suffix}" in handoff_files.SUFFIXES:
            version = layout.hand_off_version(stem, variant)
            if version is not None:
                found.versioned.append(name)
        if not name.endswith(handoff_files.JSON) or (target / name).is_symlink():
            continue
        data = _read_json(target / name)
        whose = handoff_files.whose(data)
        if whose is None:
            continue
        if whose != variant:
            named = f"`{whose}`" if whose else "no variant"
            raise Refused(
                f"the folder `{rel}` holds `{name}`, the specification of {named}: hand each "
                f"variant over into a folder of its own"
            )
        version = handoff_files.version_of(data)
        ours.append((version or 0, name, data))
    if not ours and names:
        raise Refused(
            f"the folder `{rel}` holds files and no specification of `{variant}`: name an "
            f"empty folder, or one that holds the variant's specification, with `--to`"
        )
    if ours:
        version, name, data = max(ours, key=lambda each: each[0])
        found.held = data
        found.held_version = version or None
        if not version:
            found.held_unread = f"its `{name}` gives no version that can be read"
    return found


def _read_json(path: Path) -> object:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
