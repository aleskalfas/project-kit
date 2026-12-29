"""The owner summaries a clone's commands could not write, kept for its next
command to retry ([pkit:ADR-108] point 5).

Where the topology records where owner summaries live, a summary write that
fails says so, names the issue and never fails the command that made it. Only
that command knows that it failed, so it lists the issue here, in the clone's
runtime folder, beside its identity (``project/instance/``, git-ignored by the
capability's ``runtime_ignore``). The clone's next command that writes retries
each entry before its own writes, and writes what the issue's comments say then,
never what failed (``instance_claims.retry_summaries``).

An entry names the issue, and, for a seat's take's clear, the seat whose summary
the take clears. While a take's clear stays listed, the commands that take work
refuse (DEC-086 point 6).

What the list steers
--------------------
The folder lies where a sandboxed command writes, so the list decides only
whether a command writes the summary of an issue it names. What it writes comes
from that issue's comments, read on GitHub. The list and its lock are written
and read as regular files inside the folder, following no link: the list
replaced whole by a rename, the lock made by an exclusive create. A list that
cannot be read so raises :class:`Unreadable`, whose message names the file and
echoes nothing of it.
"""

from __future__ import annotations

import contextlib
import json
import os
import stat
import time
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

#: The list and its lock, relative to the capability root, each named so the
#: capability's ``runtime_ignore`` glob keeps it out of version control.
LIST_RELATIVE = "project/instance/summaries.json"
LOCK_RELATIVE = "project/instance/summaries-lock.json"

#: The list's version: another is a list this code cannot read.
VERSION = 1

#: How long a command waits for the lock, and how old a lock is that no
#: command can still hold, since each holds it for a read and a rename.
LOCK_WAIT_SECONDS = 5.0
STALE_LOCK_SECONDS = 120.0

#: The largest list read, in bytes.
LIST_LIMIT_BYTES = 1024 * 1024

_READ_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
_NEW_FLAGS = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW


@dataclass(frozen=True)
class Entry:
    """One summary to retry: the issue, and the seat whose summary a take's
    clear clears, or None for a write at a change of owner."""

    issue: int
    clear: str | None = None

    @property
    def take_clear(self) -> bool:
        return self.clear is not None


class Unreadable(Exception):
    """The list is there and cannot be read as this code writes it. The
    message names the file, and echoes nothing of it."""


def list_path(capability_root: Path) -> Path:
    return capability_root / LIST_RELATIVE


def read(capability_root: Path) -> tuple[Entry, ...]:
    """The entries the list holds, in order: none where there is no list.
    Raises :class:`Unreadable` where it cannot be read."""
    path = list_path(capability_root)
    _folder(path.parent, create=False)
    try:
        fd = os.open(path, _READ_FLAGS)
    except FileNotFoundError:
        return ()
    except OSError as exc:
        raise Unreadable(f"{LIST_RELATIVE} cannot be opened as a regular file") from exc
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > LIST_LIMIT_BYTES:
            raise Unreadable(f"{LIST_RELATIVE} is no regular file of the size this code writes")
        with os.fdopen(fd, "rb") as handle:
            fd = -1
            raw = handle.read(LIST_LIMIT_BYTES + 1)
    finally:
        if fd >= 0:
            os.close(fd)
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise Unreadable(f"{LIST_RELATIVE} is not the JSON this code writes") from exc
    return _entries(data)


def _entries(data: object) -> tuple[Entry, ...]:
    if not isinstance(data, dict) or data.get("schema_version") != VERSION:
        raise Unreadable(f"{LIST_RELATIVE} is not of the version this code writes")
    raw = data.get("entries")
    if not isinstance(raw, list):
        raise Unreadable(f"{LIST_RELATIVE} holds no list of entries")
    out: list[Entry] = []
    for item in raw:
        issue = item.get("issue") if isinstance(item, dict) else None
        clear = item.get("clear") if isinstance(item, dict) else None
        if (
            not isinstance(issue, int)
            or isinstance(issue, bool)
            or issue < 1
            or (clear is not None and (not isinstance(clear, str) or not clear))
        ):
            raise Unreadable(f"{LIST_RELATIVE} holds an entry this code does not write")
        out.append(Entry(issue, clear))
    return tuple(dict.fromkeys(out))


def add(capability_root: Path, entries: Iterable[Entry]) -> None:
    """Add ``entries`` to the list, under its lock. Raises :class:`Unreadable`
    where the list there cannot be read, and OSError where it cannot be
    written."""
    new = tuple(entries)
    if not new:
        return
    with _locked(capability_root):
        current = read(capability_root)
        _write(capability_root, tuple(dict.fromkeys((*current, *new))))


def remove(capability_root: Path, entries: Iterable[Entry]) -> None:
    """Remove ``entries`` from the list, under its lock, and the list itself
    where it is then empty."""
    gone = frozenset(entries)
    if not gone:
        return
    with _locked(capability_root):
        current = read(capability_root)
        _write(capability_root, tuple(e for e in current if e not in gone))


def _write(capability_root: Path, entries: tuple[Entry, ...]) -> None:
    """Replace the list whole, by a rename, or remove it where it is empty."""
    path = list_path(capability_root)
    if not entries:
        with contextlib.suppress(FileNotFoundError):
            path.unlink()
        return
    document = {
        "schema_version": VERSION,
        "entries": [{"issue": e.issue, "clear": e.clear} for e in entries],
    }
    temporary = path.with_name(f".summaries-{os.getpid()}.json")
    fd = os.open(temporary, _NEW_FLAGS, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(document, handle)
            handle.write("\n")
        os.replace(temporary, path)
    except BaseException:
        with contextlib.suppress(OSError):
            temporary.unlink()
        raise


@contextlib.contextmanager
def _locked(capability_root: Path) -> Iterator[None]:
    """Hold the list's lock, made by an exclusive create, for the block."""
    lock = capability_root / LOCK_RELATIVE
    _folder(lock.parent, create=True)
    deadline = time.monotonic() + LOCK_WAIT_SECONDS
    while True:
        try:
            fd = os.open(lock, _NEW_FLAGS, 0o600)
            os.close(fd)
            break
        except FileExistsError:
            _break_stale(lock)
            if time.monotonic() > deadline:
                raise OSError(f"{LOCK_RELATIVE} is held by another command") from None
            time.sleep(0.05)
    try:
        yield
    finally:
        with contextlib.suppress(OSError):
            lock.unlink()


def _break_stale(lock: Path) -> None:
    """Remove a lock no command can still hold, left by one that stopped."""
    try:
        info = os.lstat(lock)
    except FileNotFoundError:
        return
    if stat.S_ISREG(info.st_mode) and time.time() - info.st_mtime > STALE_LOCK_SECONDS:
        with contextlib.suppress(OSError):
            lock.unlink()


def _folder(folder: Path, *, create: bool) -> None:
    """Refuse a runtime folder that is a link, or no folder; make it where
    ``create`` says and it is not there."""
    try:
        info = os.lstat(folder)
    except FileNotFoundError:
        if create:
            folder.mkdir(parents=True, exist_ok=True)
        return
    if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
        raise Unreadable(f"{Path(LIST_RELATIVE).parent} is no folder of this clone")
