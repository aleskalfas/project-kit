"""The main working tree a linked git worktree belongs to.

A clone's identity lies in its main working tree, and a linked worktree with
none of its own shares it (`_lib/instance_identity`). This module finds that
main working tree from a path inside a linked worktree, as git records it:

- the worktree's root and git's common directory come from git
  (:func:`_lib.session_guard.work_tree_and_common_dir`);
- the main working tree is the common directory's parent, where that directory
  is a ``.git`` of a repository that is not bare;
- git's own record of the worktree, in the common directory, must name the
  worktree back.

A path in a main working tree, outside git, in a worktree of a bare repository,
or in a clone made with ``--separate-git-dir``, whose main working tree git
does not record, has none. So has one where git cannot run.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from _lib import session_guard


def main_work_tree(path: Path) -> tuple[Path, Path] | None:
    """For ``path`` inside a linked worktree, the worktree's root and its main
    working tree's root, both resolved; None where there is no such pair.

    A path whose nearest ``.git`` is a folder lies in a main working tree, which
    is told with no call to git."""
    try:
        start = path.resolve()
    except OSError:
        return None
    if not _behind_a_git_file(start):
        return None
    layout = session_guard.work_tree_and_common_dir(start)
    if layout is None:
        return None
    work_tree, common_dir = layout
    main = common_dir.parent
    if common_dir.name != ".git" or main == work_tree or _is_bare(common_dir):
        return None
    if not _recorded_in(common_dir, work_tree):
        return None
    return work_tree, main


def _behind_a_git_file(start: Path) -> bool:
    """Whether the nearest ``.git`` at or above ``start`` is a file, as a linked
    worktree's is."""
    for folder in (start, *start.parents):
        marker = folder / ".git"
        if marker.exists():
            return marker.is_file()
    return False


def _recorded_in(common_dir: Path, work_tree: Path) -> bool:
    """Whether git's record of a worktree in ``common_dir`` names ``work_tree``.

    The worktree's ``.git`` file, which any command that writes the worktree can
    rewrite, points at its folder among ``common_dir``'s ``worktrees``. That
    folder's ``gitdir`` file, which git writes when it adds the worktree, must
    name the worktree's ``.git`` file back. So a pointer rewritten to another
    repository leads nowhere in it, unless that repository records the worktree
    too.
    """
    pointer = work_tree / ".git"
    try:
        first = pointer.read_text(encoding="utf-8").splitlines()[0]
    except (OSError, UnicodeDecodeError, IndexError):
        return False
    prefix = "gitdir:"
    if not first.startswith(prefix):
        return False
    try:
        own = _anchored(Path(first[len(prefix) :].strip()), work_tree).resolve()
        if own.parent != (common_dir / "worktrees").resolve():
            return False
        named = (own / "gitdir").read_text(encoding="utf-8").strip()
        return _anchored(Path(named), own).resolve() == pointer.resolve()
    except (OSError, UnicodeDecodeError):
        return False


def _anchored(path: Path, base: Path) -> Path:
    """``path``, read relative to ``base`` where it is not absolute, as git reads
    the paths in a worktree's pointer files."""
    return path if path.is_absolute() else base / path


def _is_bare(common_dir: Path) -> bool:
    """Whether the repository whose common directory is ``common_dir`` is bare.

    ``core.bare`` is read as the main working tree reads it, from its
    ``config.worktree`` too where ``extensions.worktreeConfig`` moved it there.
    An unset key is not bare, as git reads a ``.git`` directory. A git that
    errs or cannot run reads as bare, so no main working tree is found.
    """
    try:
        proc = subprocess.run(
            ["git", "--git-dir", str(common_dir), "config", "--bool", "core.bare"],
            capture_output=True,
            text=True,
            check=False,
            timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired):
        return True
    value = proc.stdout.strip()
    if proc.returncode == 1 and not value:
        return False
    return proc.returncode != 0 or value != "false"
