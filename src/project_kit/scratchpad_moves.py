"""How a scratchpad note's file moves between its state folders, with the folder
beside it (COR-086 point 5).

A note `<name>.md` may have a folder `<name>/` beside it, which is part of the
note. The two move as one: a move that fails puts back what it moved, and one cut
off after the folder went is finished by running it again.
"""

from __future__ import annotations

import contextlib
import os
from collections.abc import Iterable, Iterator
from pathlib import Path

import click


def folder_of(note: Path) -> Path:
    """Where the folder beside `note` lies, whether or not there is one."""
    return note.with_name(note.stem)


def refuse_blocked(src: Path, dst: Path) -> None:
    """Refuse to move the note `src` to `dst` where a note is there already, or
    where a folder of its name lies on both sides."""
    if dst.exists():
        raise click.ClickException(f"target already exists at {_shown(dst)}.")
    here, there = folder_of(src), folder_of(dst)
    if here.is_dir() and there.exists():
        raise click.ClickException(
            f"the note's folder lies on both sides of the move: {_shown(here)} and "
            f"{_shown(there)}. Bring them into one, then run the command again."
        )


def move_note(src: Path, dst: Path, content: str) -> None:
    """Move the note `src` to `dst`, written as `content`, with the folder beside it.

    The folder goes first. So a run cut off before the note is written leaves the
    note where it was, and the next run, finding the folder gone ahead, goes on.
    """
    refuse_blocked(src, dst)
    here, there = folder_of(src), folder_of(dst)
    carried = here.is_dir()
    try:
        dst.parent.mkdir(parents=True, exist_ok=True)
        if carried:
            here.rename(there)
    except OSError as exc:
        _remove_reported_dir_if_empty(dst.parent)
        raise click.ClickException(
            f"could not move {_shown(src)} to {_shown(dst)}: {exc}. Nothing was moved."
        ) from exc
    try:
        write_whole(dst, content)
        src.unlink(missing_ok=True)
    except OSError as exc:
        raise click.ClickException(
            f"could not move {_shown(src)} to {_shown(dst)}: {exc}. {_put_back(src, dst, carried)}"
        ) from exc
    _remove_reported_dir_if_empty(src.parent)


def write_whole(path: Path, content: str) -> None:
    """Write `content` to `path` by a rename, so the file is never half written."""
    scratch = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        scratch.write_text(content, encoding="utf-8")
        os.replace(scratch, path)
    finally:
        scratch.unlink(missing_ok=True)


def folders_apart(notes: Iterable[Path], states: Iterable[Path]) -> Iterator[tuple[Path, Path]]:
    """Each folder in one of `states` that bears the name of a note lying only in
    others, with that note."""
    by_name: dict[str, list[Path]] = {}
    for note in notes:
        by_name.setdefault(note.stem, []).append(note)
    state_folders = tuple(states)
    for name, held in sorted(by_name.items()):
        homes = {note.parent for note in held}
        for state in state_folders:
            if state not in homes and (state / name).is_dir():
                yield state / name, held[0]


def _put_back(src: Path, dst: Path, carried: bool) -> str:
    """Undo a move whose note could not be moved, and say what came of it."""
    left: list[str] = []
    try:
        if src.exists():  # never the only copy
            dst.unlink(missing_ok=True)
    except OSError:
        left.append(f"a copy of the note at {_shown(dst)}")
    if carried:
        try:
            folder_of(dst).rename(folder_of(src))
        except OSError:
            left.append(f"the note's folder at {_shown(folder_of(dst))}")
    _remove_reported_dir_if_empty(dst.parent)
    if left:
        return f"The move could not be undone, and left {' and '.join(left)}."
    return "The note and its folder are where they were." if carried else "The note is as it was."


def _remove_reported_dir_if_empty(directory: Path) -> None:
    """Drop a now-empty `reported/` — the directory is lazy (COR-043): created
    when the first note enters, removed when it empties. Best-effort (a stray
    non-note file simply keeps the directory)."""
    if directory.name != "reported":
        return
    with contextlib.suppress(OSError):
        directory.rmdir()


def _shown(path: Path) -> str:
    """A path in a state folder as a person reads it, from the project's root."""
    return path.relative_to(path.parents[3]).as_posix()
