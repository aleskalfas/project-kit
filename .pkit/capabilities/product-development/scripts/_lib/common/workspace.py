"""What an agent hands a command, in product-development's folder of the agent workspace: read from
the one folder kept for it, and through no link, so no command reads or removes a file an agent
names elsewhere."""

from __future__ import annotations

from pathlib import Path

from _lib.common.writes import Refused


def inside(root: Path, folder_rel: str, given: Path, what: str) -> Path:
    """The path `given`, relative to the working directory where it is not absolute, which must lie
    in the folder `folder_rel` of the project at `root`, a folder of product-development's in the
    agent workspace, and be reached through no link. Raises Refused where it does not, saying that
    `what` is read only from there."""
    folder = root / folder_rel
    path = given if given.is_absolute() else Path.cwd() / given
    steps = (folder.parent.parent, folder.parent, folder, path)
    if any(step.is_symlink() for step in steps) or not path.resolve().is_relative_to(
        folder.resolve()
    ):
        raise Refused(f"`{given}` lies outside `{folder_rel}/`, and {what} is read only from there")
    return path
