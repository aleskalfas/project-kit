"""Writing a file into a copy of a commit's files, never through one of its links.

A copy holds each link as the commit does (`_lib.workspace`), and a link may lead out of the
copy, or to another of its files. A write that followed one would change what it leads to.
"""

from __future__ import annotations

from pathlib import Path, PurePosixPath


def place_for(tree: Path, path: str) -> Path:
    """Where to write the file `path` in the copy `tree`: each link on the way there, one at
    `path` itself included, is removed from the copy, and the folders are made."""
    place = tree
    for part in PurePosixPath(path).parts:
        place = place / part
        if place.is_symlink():
            place.unlink()
    place.parent.mkdir(parents=True, exist_ok=True)
    return place
