"""Which files of an unfinished worktree's agent workspace its parked copy takes (ADR-127
point 1): every file and link, save those of a nested repository, which goes or keeps the
worktree by itself (`inner_checkouts`), and of a folder a tool rebuilds.
"""

from __future__ import annotations

from pathlib import Path

from project_kit import visibility
from project_kit.workspace import WORKSPACE_DIR
from project_kit.workspace_walk import Counted, Walked, under, walk


def files_to_park(walked: Walked) -> list[tuple[str, int]]:
    """The files to park of the workspace `walked` read, each with its size."""
    left_out = walked.rebuilt() | set(walked.nested)
    return [(rel, size) for rel, size, _ in walked.workspace_files if not under(rel, left_out)]


def files_now(checkout: Path) -> list[str]:
    """The files to park of the workspace of `checkout`, as it stands now."""
    if (checkout / WORKSPACE_DIR).is_symlink():
        return []
    names = dict(visibility.cleanup_declarations(checkout).rebuilt)
    walked = walk(checkout, Counted(), rebuilt_names=names, workspace=True)
    return [rel for rel, _ in files_to_park(walked)]
