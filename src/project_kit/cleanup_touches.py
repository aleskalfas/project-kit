"""The changes the cleanup itself made in worktrees it left standing, so that they count as
no touch (COR-084 point 3; ADR-127 point 3).

Deleting a folder changes the one that held it, and nobody can set a status-change time
back. So for each folder the cleanup changed, a file in the clone's common git directory
keeps the status-change time its own change left, and when the folder had last changed
before. While that time still stands, the folder reads as changed when it did before. A
change by anyone else moves it, and then the folder reads as it is.
"""

from __future__ import annotations

import contextlib
import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from project_kit.clone_files import read_json, write_json

#: The file's name in the common git directory, and its version.
TOUCHES = "pkit-cleanup-touches.json"
_VERSION = 1


@dataclass(frozen=True)
class Touch:
    """The status-change time the cleanup's change left on a folder, and when the folder
    had last changed before it."""

    left: int
    before: float

    def stands(self, info: os.stat_result) -> bool:
        """Whether nobody changed the folder since."""
        return info.st_ctime_ns == self.left


def of_worktree(common: Path, name: str) -> dict[str, Touch]:
    """The cleanup's changes in the worktree `name`, by folder, relative to its top. What
    does not read gives none, so the folder reads as newly changed and is kept longer."""
    found: dict[str, Touch] = {}
    for folder, touch in _recorded(common).get(name, {}).items():
        with contextlib.suppress(KeyError, TypeError, ValueError):
            found[folder] = Touch(int(touch["left"]), float(touch["before"]))
    return found


def record(common: Path, name: str, touches: Mapping[str, Touch]) -> None:
    """Add `touches` to those kept of the worktree `name`, and drop those of worktrees git
    no longer registers. Raises `OSError` where the file cannot be written."""
    kept = {
        other: folders
        for other, folders in _recorded(common).items()
        if (common / "worktrees" / other).is_dir()
    }
    kept[name] = {
        **kept.get(name, {}),
        **{folder: {"left": t.left, "before": t.before} for folder, t in touches.items()},
    }
    write_json(common / TOUCHES, {"schema_version": _VERSION, "worktrees": kept})


def _recorded(common: Path) -> dict[str, dict[str, Any]]:
    with contextlib.suppress(OSError, ValueError):
        found = read_json(common / TOUCHES)
        if isinstance(found, dict):
            document = cast(dict[str, Any], found)
            worktrees = document.get("worktrees")
            if document.get("schema_version") == _VERSION and isinstance(worktrees, dict):
                return {
                    name: cast(dict[str, Any], folders)
                    for name, folders in cast(dict[str, object], worktrees).items()
                    if isinstance(folders, dict)
                }
    return {}
