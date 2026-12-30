"""The permission hook's guard on `.pkit-local/guarded/` (ADR-130 point 2): no file tool
writes there, in any mode and from any checkout.

The clones that judge a change lie in that folder. The harness's file tools run outside the
sandbox, and the native deny beside this guard is anchored at the folder a session starts in,
so in a session started in a linked worktree this guard stands alone.

A path lies in the folder by its names, in any checkout of any project, or because one of the
folders above it is the main checkout's own, whatever path leads there. The one part left open
is a run's own clone, to the session started in it. A file that shares its storage with one
inside is not told apart (ADR-095 point 7).

Standard library only, and Python 3.9's, as the hook.
"""

from __future__ import annotations

import os
from pathlib import Path

#: The folder, by its names from a checkout's root.
GUARDED = (".pkit-local", "guarded")

#: The harness's tools that write a file, each with the input that names the file.
WRITERS = {
    "Edit": "file_path",
    "MultiEdit": "file_path",
    "NotebookEdit": "notebook_path",
    "Write": "file_path",
}


def deny_reason(payload: object, session_folder: str) -> str | None:
    """Why the call `payload` describes is denied, or None where the guard has nothing to
    say. `session_folder` is the folder the session started in."""
    target = _target(payload, session_folder)
    if target is None:
        return None
    start = Path(os.path.realpath(session_folder))
    known = _known_folders(start)
    own = _own_clone(start)
    # The path as it is written, and where the links on it lead: the harness may read a
    # `..` behind a link either way, so the guard reads both.
    written = os.path.normpath(target)
    for path in dict.fromkeys((written, os.path.realpath(written), os.path.realpath(target))):
        if _held(Path(path), known, own):
            return (
                f"{path} lies in `{'/'.join(GUARDED)}/`, which holds the clones that judge a "
                f"change, so no file tool writes there, in any mode. Write in your own "
                f"checkout (ADR-130 point 2)"
            )
    return None


def _target(payload: object, session_folder: str) -> str | None:
    """The path a file tool's call writes, made absolute as the harness makes it, or None
    for any other call."""
    if not isinstance(payload, dict):
        return None
    named = WRITERS.get(str(payload.get("tool_name")))
    given = payload.get("tool_input")
    path = given.get(named) if named and isinstance(given, dict) else None
    if not isinstance(path, str) or not path.strip():
        return None
    cwd = payload.get("cwd")
    base = cwd if isinstance(cwd, str) and cwd else session_folder
    return os.path.join(base, os.path.expanduser(path.strip()))


def _held(path: Path, known: list[Path], own: Path | None) -> bool:
    """Whether `path` is a guarded folder or lies in one, read from `path` upwards, so a
    run's own clone is reached before the guarded folder that holds it."""
    for folder in (path, *path.parents):
        if own is not None and _same(folder, own):
            return False
        if _named_guarded(folder) or any(_same(folder, guarded) for guarded in known):
            return True
    return False


def _named_guarded(folder: Path) -> bool:
    """Whether `folder`'s last names are the guarded folder's, in any case, since a file
    system may take one case for another."""
    names = (folder.parent.name.casefold(), folder.name.casefold())
    return names == GUARDED


def _same(folder: Path, other: Path) -> bool:
    if folder == other:
        return True
    try:
        return os.path.samefile(folder, other)
    except OSError:  # one of them is not there, or cannot be read
        return False


def _known_folders(start: Path) -> list[Path]:
    """The guarded folders the guard knows by place: the main checkout's, and one that holds
    `start`, as it does in a session started in a run's clone."""
    main = _main_checkout(start)
    known = [main.joinpath(*GUARDED)] if main is not None else []
    return known + [folder for folder in start.parents if _named_guarded(folder)]


def _checkout(start: Path) -> Path | None:
    """The checkout `start` lies in: the nearest folder that holds a `.git`."""
    return next((f for f in (start, *start.parents) if os.path.lexists(f / ".git")), None)


def _main_checkout(start: Path) -> Path | None:
    """The main checkout of the project `start` lies in, or None where it cannot be told. A
    linked worktree's `.git` is a file that names its entry in the main one's git folder."""
    checkout = _checkout(start)
    if checkout is None or (checkout / ".git").is_dir():
        return checkout
    try:
        entry = checkout / (checkout / ".git").read_text(encoding="utf-8")[len("gitdir:") :].strip()
        shared = entry / (entry / "commondir").read_text(encoding="utf-8").strip()
    except (OSError, ValueError):
        return None
    return Path(os.path.realpath(shared)).parent


def _own_clone(start: Path) -> Path | None:
    """The run's clone the session started in, where it lies in a guarded folder: only a
    clone, whose `.git` is a folder, never a linked worktree or the guarded folder itself."""
    checkout = _checkout(start)
    if checkout is None or not (checkout / ".git").is_dir():
        return None
    return checkout if any(_named_guarded(folder) for folder in checkout.parents) else None
