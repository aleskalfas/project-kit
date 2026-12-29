"""Whether a change of the last two hours keeps a worktree (ADR-121 point 3; ADR-127 point
1): any change in it, or, once its merge is recorded, only one to a file of its agent
workspace after the merge, since a merged worktree is in use only while that goes on.
"""

from __future__ import annotations


def why_kept(
    *,
    latest: float | None,
    workspace_latest: float,
    merged_at: float | None,
    now: float,
    window: int,
) -> str | None:
    """Why a change within the last `window` seconds keeps the worktree, or None. `latest`
    is the latest change in it, `workspace_latest` that of its workspace's files, and
    `merged_at` when its merge was recorded, None where none was."""
    if merged_at is None:
        if latest is not None and now - latest < window:
            return "something in it changed within the last two hours"
        return None
    if workspace_latest > merged_at and now - workspace_latest < window:
        return "a file of its workspace changed after the merge, within the last two hours"
    return None
