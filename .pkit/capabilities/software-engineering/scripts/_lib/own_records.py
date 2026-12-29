"""The decision records a project keeps as its own, as the working tree holds them: the
files a check of the project's records reads.

A record is a Markdown file directly in a folder of records, its README left out, as the
decision-record specification has it: the methodology's two folders, each capability's, and
the architecture records' folder, the first entry of `adr-records` in the agents' overlay.
A record that arrives as a synced copy is checked where it is authored, so it is left out
(`_lib.reach`).
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from _lib import tree_module
from _lib.conventions import OVERLAY, OVERLAY_READER
from _lib.reach import OWNERSHIP, Reach

ARCHITECTURE_CATEGORY = "adr-records"

_FOLDERS = (
    ".pkit/decisions/core",
    ".pkit/decisions/project",
    ".pkit/capabilities/*/decisions",
)


class FolderUntold(Exception):
    """Which folder holds the architecture records cannot be told; the message says why."""


def paths(root: Path) -> list[str]:
    """Each record of the project's own, relative to `root`, outside its architecture
    records."""
    folders = [folder for pattern in _FOLDERS for folder in sorted(root.glob(pattern))]
    reach = Reach(root)
    records = [path for folder in folders for path in _records(root, folder)]
    return [path for path in records if not reach.out_of_reach(path)]


def architecture_paths(root: Path) -> list[str]:
    """Each architecture record, relative to `root`: none where the overlay names no folder
    for them. Raises `FolderUntold` where the overlay, or what reads it, cannot answer."""
    try:
        reader = tree_module.load(root, OVERLAY_READER, "_agents_overlay_values")
        rule = tree_module.load(root, OWNERSHIP, "_lifecycle_ownership").repository_path
    except Exception as exc:  # any failure to load is no answer
        raise FolderUntold(f"what reads {OVERLAY} cannot be loaded here ({exc})") from exc
    try:
        named = reader.read_file(root / OVERLAY).top_level(ARCHITECTURE_CATEGORY).values
    except (reader.DoesNotRead, OSError, UnicodeDecodeError) as exc:
        raise FolderUntold(f"{OVERLAY} does not read: {exc}") from exc
    folder = rule(root, named[0]) if named else None
    return [] if folder is None else list(_records(root, root / folder))


def _records(root: Path, folder: Path) -> Iterator[str]:
    for path in sorted(folder.glob("*.md")):
        if path.name != "README.md" and path.is_file():
            yield path.relative_to(root).as_posix()
