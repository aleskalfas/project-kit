"""The command's interpreter: the program's files in the tree under check, which a tool that
reads the whole program reads: the finder its `.py` files
([software-engineering-python:DEC-002-duplicate-code-check] point 1), and pyright its `.py`
and `.pyi` files ([software-engineering-python:DEC-001-python-floor] point 2).

- **In a checkout** of the repository, one of the input's `checkouts`: the files git tracks
  there, and the untracked files it does not ignore. So the program leaves out a `.venv`,
  and the copies of the base the floor's check writes in the agent workspace.
- **In a copy of a commit,** which holds only the commit's files: every such file in it.
"""

from __future__ import annotations

import os
from pathlib import Path

from _lib import tools

#: The files the finder reads.
SUFFIX = ".py"


def files(tree: Path, checkouts: list[str], suffixes: tuple[str, ...] = (SUFFIX,)) -> list[str]:
    """The program's files in `tree` that end with one of `suffixes`, relative to it, in
    order (module docstring)."""
    if tree.resolve() in {Path(c).resolve() for c in checkouts}:
        listed = _tracked(tree)
    else:
        listed = _walked(tree)
    return sorted(f for f in set(listed) if f.endswith(suffixes) and (tree / f).is_file())


def _tracked(tree: Path) -> list[str]:
    proc = tools.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"], tree)
    if proc.returncode != 0:
        raise tools.failed("git ls-files", proc)
    return [f for f in proc.stdout.split("\0") if f]


def _walked(tree: Path) -> list[str]:
    found: list[str] = []
    for folder, _, names in os.walk(tree):
        here = Path(folder).relative_to(tree)
        found.extend((here / name).as_posix() for name in names)
    return found
