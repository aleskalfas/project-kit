"""The links in a folder that lead out of it, which the sign-in module, `_sign_in.py`,
asks of each folder holding the harness's sign-in: a deny of the folder, or the run's
reads that keep it out, need not reach the file such a link leads to (ADR-120 point 3).

Standard library only, and Python 3.9's, as the runner.
"""

from __future__ import annotations

import os


def links_out_of(folder: str) -> list[str]:
    """Each link beneath *folder*, at any depth, that leads to an existing file or folder
    outside it, by the path the link lies at. A folder a link leads to is searched as one
    beneath *folder* is, each folder once, so links that form a loop end. A folder this
    process cannot list is left out: the run's programs run as the same user."""
    root = os.path.realpath(folder)
    found: list[str] = []
    searched: set[str] = set()
    pending = [folder]
    while pending:
        current = pending.pop()
        real = os.path.realpath(current)
        if real in searched:
            continue
        searched.add(real)
        try:
            names = sorted(os.listdir(current))
        except OSError:
            continue
        for name in names:
            path = os.path.join(current, name)
            if os.path.islink(path) and os.path.exists(path):
                target = os.path.realpath(path)
                if os.path.commonpath((root, target)) != root:
                    found.append(path)
            if os.path.isdir(path):
                pending.append(path)
    return found
