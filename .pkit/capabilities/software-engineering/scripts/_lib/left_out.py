"""Which of a commit's files a copy leaves out: those at a path a confined session may not
write, wherever it lies in the project.

Claude Code's sandbox refuses every command a write to these paths, a copy's in the agent
workspace included, whatever the session's settings allow. They set up the harness, an
editor, a shell or git. A copy leaves them out inside the sandbox and outside it alike, so
both give one answer. It holds each one the command reads (`_lib.workspace`), and such a
file still cannot be copied inside the sandbox.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable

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


def _at_a_refused_place(path: str) -> bool:
    return any(f"/{place}/" in f"/{path}/" for place in PLACES)
