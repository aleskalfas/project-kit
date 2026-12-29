"""Deleting the folders a tool rebuilds from a worktree that stays (ADR-127 point 3).

Only what the reading judged as rebuilt goes: the ignored files and folders inside a tagged
cache or a declared folder, never a tracked file, and none that holds a checkout. The
deletion is no touch, so the folders it changed are recorded as the cleanup's own
(`cleanup_touches`).
"""

from __future__ import annotations

import os
import shutil
import stat
from dataclasses import asdict, dataclass
from pathlib import Path

from project_kit import cleanup_touches
from project_kit import workspace_usage as usage
from project_kit.cleanup_touches import Touch
from project_kit.workspace_walk import CACHEDIR_TAG, touched_at

#: What says that a folder is a cache, or has git ignore it. It goes last, so that a
#: deletion cut short leaves a folder that still reads as one a tool rebuilds.
_LAST = (CACHEDIR_TAG, ".gitignore")


@dataclass(frozen=True)
class Cleared:
    """What was deleted of a worktree's rebuilt folders: their size, and why some stayed,
    empty where none did."""

    item: str
    size: int
    why: str = ""

    def as_json(self) -> dict[str, object]:
        return asdict(self)


def clear(tree: usage.Worktree, common: Path) -> Cleared:
    """Delete the rebuilt folders of `tree`, judged already, and count them out of it."""
    own = cleanup_touches.of_worktree(common, tree.name)
    before: dict[str, float] = {}
    freed = 0
    left: list[tuple[str, int]] = []
    problems: list[str] = []
    for rel, size in sorted(tree.disposed.rebuilt, key=lambda row: Path(row[0]).name in _LAST):
        holder = os.path.dirname(rel)
        try:
            if holder not in before:
                before[holder] = touched_at(holder, os.lstat(tree.path / holder), own)
            _delete(tree.path / rel)
        except OSError as exc:
            left.append((rel, size))
            problems.append(f"{rel} could not be deleted: {exc.strerror or exc}")
        else:
            freed += size
    try:
        _record(tree, common, before)
    except OSError as exc:
        problems.append(f"its age starts again, since that could not be recorded: {exc}")
    tree.disposed.rebuilt = left
    tree.rebuildable = sum(size for _, size in left)
    tree.size = max(0, tree.size - freed)
    return Cleared(tree.name, freed, "; ".join(problems))


def _record(tree: usage.Worktree, common: Path, before: dict[str, float]) -> None:
    touches: dict[str, Touch] = {}
    for folder, moment in before.items():
        path = tree.path / folder
        if os.path.lexists(path):
            touches[folder] = Touch(os.lstat(path).st_ctime_ns, moment)
    cleanup_touches.record(common, tree.name, touches)


def _delete(path: Path) -> None:
    """Delete the file, link or folder at `path`, following no link."""
    if not stat.S_ISDIR(os.lstat(path).st_mode):
        path.unlink()
        return
    for child in sorted(os.scandir(path), key=lambda entry: entry.name in _LAST):
        if child.is_dir(follow_symlinks=False):
            shutil.rmtree(child.path)
        else:
            os.unlink(child.path)
    path.rmdir()
