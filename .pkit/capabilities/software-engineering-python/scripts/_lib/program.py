"""The command's interpreter: the program's files in the tree under check, which a tool that
reads the whole program reads: the finder its `.py` files
([software-engineering-python:DEC-002-duplicate-code-check] point 1), and pyright its `.py`
and `.pyi` files ([software-engineering-python:DEC-001-python-floor] point 2).

- **In a checkout** of the repository, one of the input's `checkouts`: the files git tracks
  there, and the untracked files it does not ignore. So the program leaves out an ignored
  `.venv`, and the copies of the base the floor's check writes in the agent workspace.
- **In a copy of a commit,** which holds only the commit's files: every such file in it, less
  git's own folder's.
- **A virtual environment** is told by a file any change can add, so on its word no file
  leaves the program that git tracks, nor one that lies where a project keeps its own code.
  What leaves it is only an untracked file in the environment's `site-packages`, where an
  installer puts packages.

The packages a project's files name are read by another rule, `outside_environments`: every
file of an environment is left out, and `environments` names each one a commit holds.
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

#: The folder of an environment that holds its installed packages.
PACKAGES = "site-packages"


def files(tree: Path, checkouts: list[str], suffixes: tuple[str, ...] = (SUFFIX,)) -> list[str]:
    """The program's files in `tree` that end with one of `suffixes`, relative to it, in
    order (module docstring)."""
    if _is_checkout(tree, checkouts):
        untracked = _listed(tree, "--others", "--exclude-standard")
        listed = [*_listed(tree, "--cached"), *_less_installed(tree, untracked)]
    else:
        listed = _walked(tree)
    return sorted(f for f in set(listed) if f.endswith(suffixes) and (tree / f).is_file())


def environments(tree: Path, checkouts: list[str]) -> list[str]:
    """The file that marks each environment in `tree`, less those of a checkout that git does
    not track."""
    listed = _listed(tree, "--cached") if _is_checkout(tree, checkouts) else _walked(tree)
    return sorted(f for f in listed if PurePosixPath(f).name == ENVIRONMENT and "/" in f)


def outside_environments(tree: Path, listed: list[str]) -> list[str]:
    """Those of `listed` in no environment. The tree's root is the project's own, whatever it
    holds."""

    @cache
    def inside(folder: PurePosixPath) -> bool:
        return folder.name != "" and (_is_environment(tree / folder) or inside(folder.parent))

    return [f for f in listed if not inside(PurePosixPath(f).parent)]


def _is_checkout(tree: Path, checkouts: list[str]) -> bool:
    return tree.resolve() in {Path(c).resolve() for c in checkouts}


def _listed(tree: Path, *which: str) -> list[str]:
    proc = tools.run(["git", "ls-files", "-z", *which], tree)
    if proc.returncode != 0:
        raise tools.failed("git ls-files", proc)
    return [f for f in proc.stdout.split("\0") if f]


def _less_installed(tree: Path, listed: list[str]) -> list[str]:
    """Those of `listed` that lie in no environment's `site-packages`."""
    is_environment = cache(_is_environment)

    def installed(file: str) -> bool:
        folders = PurePosixPath(file).parents
        packages = [folder for folder in folders if folder.name == PACKAGES]
        return any(is_environment(tree / above) for f in packages for above in f.parents)

    return [f for f in listed if not installed(f)]


def _is_environment(folder: Path) -> bool:
    return (folder / ENVIRONMENT).is_file()


def _walked(tree: Path) -> list[str]:
    """Every file under `tree`, less those of git's own folder."""
    found: list[str] = []
    for folder, folders, names in os.walk(tree):
        here = Path(folder).relative_to(tree)
        folders[:] = [f for f in folders if f != GIT]
        found.extend((here / name).as_posix() for name in names)
    return found
