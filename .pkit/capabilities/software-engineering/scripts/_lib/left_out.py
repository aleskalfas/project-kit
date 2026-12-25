"""Which of a commit's files a copy leaves out: those at a path a confined session may not
write, wherever it lies in the project.

Claude Code's sandbox refuses every command a write to these paths, a copy's in the agent
workspace included, whatever the session's settings allow. They set up the harness, an
editor, a shell or git. A copy leaves them out inside the sandbox and outside it alike, so
both give one answer. It holds each one the command reads (`_lib.workspace`), itself or
through a link (`led_to`), and such a file still cannot be copied inside the sandbox.
"""

from __future__ import annotations

import os
from collections.abc import Collection, Iterable
from pathlib import Path

#: The folders, with everything in them, and the files, as Claude Code 2.1.358 has them.
PLACES = (
    ".claude/agents",
    ".claude/commands",
    ".idea",
    ".vscode",
    ".bash_profile",
    ".bashrc",
    ".gitconfig",
    ".gitmodules",
    ".mcp.json",
    ".profile",
    ".ripgreprc",
    ".zprofile",
    ".zshrc",
)


def left_out(paths: Iterable[str], read: Collection[str]) -> list[str]:
    """Those of the commit's `paths` a copy leaves out, for a command that reads `read`."""
    return [path for path in paths if path not in read and _at_a_refused_place(path)]


def led_to(copy: Path, read: Iterable[str], unwritten: Iterable[str]) -> list[str]:
    """Those of `unwritten`, the paths the folder `copy` does not hold yet, that a link among
    `read` leads to or through there. One of them may be a link itself, so where it leads
    shows only once it is written."""
    place = os.path.realpath(copy)
    ends = {
        os.path.relpath(os.path.realpath(copy / path), place)
        for path in read
        if (copy / path).is_symlink()
    }
    return [path for path in unwritten if any(_on_one_way(path, end) for end in ends)]


def _on_one_way(path: str, end: str) -> bool:
    return f"{path}/".startswith(f"{end}/") or f"{end}/".startswith(f"{path}/")


def _at_a_refused_place(path: str) -> bool:
    return any(f"/{place}/" in f"/{path}/" for place in PLACES)
