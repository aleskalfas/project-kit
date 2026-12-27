"""The command's interpreter: the program's files in the tree under check, which a tool that
reads the whole program reads: the finder its `.py` files
([software-engineering-python:DEC-002-duplicate-code-check] point 1), and pyright its `.py`
and `.pyi` files ([software-engineering-python:DEC-001-python-floor] point 2).

- **In a checkout** of the repository, one of the input's `checkouts`: the files git tracks
  there, and the untracked files it does not ignore. So the program leaves out an ignored
  `.venv`, and the copies of the base the floor's check writes in the agent workspace.
- **In a copy of a commit,** which holds only the commit's files: every such file in it.
- **In both, less an environment's files and git's own folder's,** none of which is the
  program's. An environment the commit holds is named by `environments`, since its files are
  left out on the word of one file a change can add.
"""

from __future__ import annotations

import os
from functools import cache
from pathlib import Path, PurePosixPath

from _lib import tools

#: The files the finder reads.
SUFFIX = ".py"

#: Git's own folder.
GIT = ".git"

#: The file that marks a folder as a virtual environment (PEP 405).
ENVIRONMENT = "pyvenv.cfg"


def files(tree: Path, checkouts: list[str], suffixes: tuple[str, ...] = (SUFFIX,)) -> list[str]:
    """The program's files in `tree` that end with one of `suffixes`, relative to it, in
    order (module docstring)."""
    if _is_checkout(tree, checkouts):
        listed = _less_apart(tree, _listed(tree, "--cached", "--others", "--exclude-standard"))
    else:
        listed, _ = _walked(tree)
    return sorted(f for f in set(listed) if f.endswith(suffixes) and (tree / f).is_file())


def environments(tree: Path, checkouts: list[str]) -> list[str]:
    """The file that marks each environment left out of `tree`, less those of a checkout that
    git does not track."""
    if not _is_checkout(tree, checkouts):
        return sorted(_walked(tree)[1])
    tracked = _listed(tree, "--cached")
    return sorted(f for f in tracked if PurePosixPath(f).name == ENVIRONMENT and "/" in f)


def _is_checkout(tree: Path, checkouts: list[str]) -> bool:
    return tree.resolve() in {Path(c).resolve() for c in checkouts}


def _listed(tree: Path, *which: str) -> list[str]:
    proc = tools.run(["git", "ls-files", "-z", *which], tree)
    if proc.returncode != 0:
        raise tools.failed("git ls-files", proc)
    return [f for f in proc.stdout.split("\0") if f]


def _less_apart(tree: Path, listed: list[str]) -> list[str]:
    """Those of `listed` in no folder set apart. The tree's root is the program's whatever it
    holds."""

    @cache
    def apart(folder: PurePosixPath) -> bool:
        return folder.name != "" and (_set_apart(tree / folder) or apart(folder.parent))

    return [f for f in listed if not apart(PurePosixPath(f).parent)]


def _set_apart(folder: Path) -> bool:
    return folder.name == GIT or (folder / ENVIRONMENT).is_file()


def _walked(tree: Path) -> tuple[list[str], list[str]]:
    """The files under `tree` in no folder set apart, and the marker of each environment."""
    found: list[str] = []
    markers: list[str] = []
    for folder, folders, names in os.walk(tree):
        here = Path(folder).relative_to(tree)
        apart = {f for f in folders if _set_apart(Path(folder) / f)}
        markers.extend((here / f / ENVIRONMENT).as_posix() for f in apart if f != GIT)
        folders[:] = [f for f in folders if f not in apart]
        found.extend((here / name).as_posix() for name in names)
    return found, markers
