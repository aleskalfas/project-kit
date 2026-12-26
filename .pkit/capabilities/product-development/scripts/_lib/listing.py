"""The files the capability reads, as git sees them: those it tracks, and those it does not track
but does not ignore, which is the listing the backbone's data validation reads too (ADR-057 point
2); outside a git repository, as in a test's copy, the files as they lie. A link is passed over
either way, and a tracked file the working tree no longer holds is no file."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path, PurePosixPath


class ListingFailed(Exception):
    """git could not list the files."""


def files(root: Path, folder: str = "") -> list[str]:
    """The files under `folder`, or all of `root`'s where it is empty, relative to `root`, in path
    order, none reached through a link. Raises ListingFailed where git fails."""
    found = _from_git(root, folder) if _in_repository(root) else _walked(root, folder)
    return sorted(rel for rel in found if _plain_file(root, rel))


def left_out(root: Path, rel: str) -> bool:
    """Whether git leaves the path `rel` out of what it would commit, as it does everything where
    there is no repository. Raises ListingFailed where git does not say."""
    if not _in_repository(root):
        return True
    argv = ["git", "check-ignore", "--quiet", "--", rel]
    try:
        done = subprocess.run(argv, cwd=root, capture_output=True, check=False)
    except OSError as exc:
        raise ListingFailed(f"git could not be run ({exc})") from exc
    if done.returncode not in (0, 1):
        said = done.stderr.decode("utf-8", "replace").strip()
        raise ListingFailed(said or f"git check-ignore exited {done.returncode}")
    return done.returncode == 0


def hidden(rel: str) -> bool:
    """Whether the path `rel` names a hidden file or lies in a hidden folder."""
    return any(part.startswith(".") for part in PurePosixPath(rel).parts)


def _in_repository(root: Path) -> bool:
    return any((folder / ".git").exists() for folder in (root, *root.parents))


def _from_git(root: Path, folder: str) -> set[str]:
    argv = ["git", "--literal-pathspecs", "ls-files", "-z", "--cached", "--others"]
    argv += ["--exclude-standard", "--", folder or "."]
    try:
        done = subprocess.run(argv, cwd=root, capture_output=True, check=False)
    except OSError as exc:
        raise ListingFailed(f"git could not be run ({exc})") from exc
    if done.returncode != 0:
        said = [line for line in done.stderr.decode("utf-8", "replace").splitlines() if line]
        raise ListingFailed(said[-1] if said else f"git ls-files exited {done.returncode}")
    return {entry for entry in done.stdout.decode("utf-8").split("\0") if entry}


def _walked(root: Path, folder: str) -> set[str]:
    top = root / folder if folder else root
    if top.is_symlink() or not top.is_dir():
        return set()
    found: set[str] = set()
    for here, folders, names in os.walk(top, followlinks=False):
        folders[:] = [name for name in folders if not Path(here, name).is_symlink()]
        found.update(Path(here, name).relative_to(root).as_posix() for name in names)
    return found


def _plain_file(root: Path, rel: str) -> bool:
    path = root / rel
    if path.is_symlink() or not path.is_file():
        return False
    parts = PurePosixPath(rel).parts
    return not any(root.joinpath(*parts[:depth]).is_symlink() for depth in range(1, len(parts)))
