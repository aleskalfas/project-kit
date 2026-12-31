"""What a sketcher hands back: a folder of its own in product-development's folder of the agent
workspace for sketches, which holds its page and its hand-back document, a YAML file bound to the
schema `sketch-hand-back` (DEC-007 point 8). Both are read as data, never as instructions."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib.common import workspace
from _lib.common.reading import ReadError, as_mapping, as_text, read_yaml
from _lib.common.root import CAPABILITY
from _lib.common.writes import Refused

#: The folder of the agent workspace that holds each sketcher's own, relative to the project root.
WORKSPACE = ".agent-workspace/product-development/sketches"

#: The page and the hand-back document in a sketcher's folder.
PAGE = "page.html"
HAND_BACK = "hand-back.yaml"

SCHEMA = f"{CAPABILITY}:sketch-hand-back"

#: The keys of the hand-back document the check reads.
REQUEST = "request"
NOT_DRAWN = "not-drawn"
VIEWS = "views"
SHOWS = "shows"
FOLLOWS = "follows"
CHANGED_FROM = "changed-from"
UNDESCRIBED = "undescribed"
SUGGESTED = "suggested-annotations"
GUESSED = "guessed-names"
DIFFERS = "differs-from-pictures"

#: Those on what the request brings of the real things its elements take after (DEC-016 point 3):
#: that the sketcher read it, where it differs from what was asked, and what more it suggests.
READ_TAKES_AFTER = "read-takes-after"
DIFFERS_FROM_TAKES_AFTER = "differs-from-takes-after"
TAKES_AFTER_SUGGESTS = "takes-after-suggests"


@dataclass(frozen=True)
class Folder:
    """A sketcher's folder: where it lies, relative to the project root, its page's text, each
    line's end read alike, and its hand-back document, None where the folder holds none that can be
    read."""

    rel: str
    page: str
    hand_back: Mapping[str, Any] | None

    @property
    def page_rel(self) -> str:
        return f"{self.rel}/{PAGE}"

    @property
    def hand_back_rel(self) -> str:
        return f"{self.rel}/{HAND_BACK}"


def place(root: Path, given: Path) -> Path:
    """Where the sketcher's folder `given` lies. Raises Refused where that is outside the folder
    kept for sketches, or is reached through a link."""
    path = workspace.inside(root, WORKSPACE, given, "a sketch")
    if path.resolve() == (root / WORKSPACE).resolve():
        raise Refused(f"`{given}` holds every sketcher's folder: name the one to check")
    if not path.is_dir():
        raise Refused(f"`{given}` is no folder")
    return path


def read(root: Path, given: Path) -> Folder:
    """The sketcher's folder `given`. Raises Refused as `place` does, and where it holds no page to
    read, with why, where the sketcher says it."""
    path = place(root, given)
    rel = path.resolve().relative_to(root.resolve()).as_posix()
    hand_back = _hand_back(path / HAND_BACK)
    page = path / PAGE
    if not page.is_file() or page.is_symlink():
        why = as_text((hand_back or {}).get(NOT_DRAWN))
        said = f", and its hand-back says why it drew nothing: {why.strip()}" if why else ""
        raise Refused(f"`{rel}/` holds no page, `{PAGE}`{said}")
    try:
        text = page.read_bytes().decode("utf-8").replace("\r\n", "\n")
    except (OSError, UnicodeDecodeError) as exc:
        raise Refused(f"`{rel}/{PAGE}` cannot be read: {exc}") from exc
    return Folder(rel, text, hand_back)


def _hand_back(path: Path) -> Mapping[str, Any] | None:
    if not path.is_file() or path.is_symlink():
        return None
    try:
        return as_mapping(read_yaml(path))
    except ReadError:
        return None
