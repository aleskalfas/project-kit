"""The files of a clone's register of runs, read, written and removed inside its runtime
folder alone ([pkit:ADR-100] point 5, "Regular files, and no link").

The runtime folder lies where a sandboxed command writes, and a command outside the
sandbox acts on it. So each file here is a regular file of the folder, reached through no
link: the folder is opened step by step from the working tree's root, that root taken by
its real path, and every file by its name in the folder so opened. A file is replaced
whole, by a rename inside the folder. A lock is made by an exclusive create, never
replaced, and opened without writing and without waiting on the open.

What cannot be reached so raises :class:`Unsafe`, whose message names the file and echoes
nothing of what it holds.
"""

from __future__ import annotations

import contextlib
import errno
import fcntl
import os
import secrets
import stat
import time
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

#: The runtime folder lies this many folders below the working tree's root:
#: `.pkit/capabilities/project-management/project/instance`.
DEPTH = 5

#: The largest file read. An entry names a few processes.
LIMIT_BYTES = 1024 * 1024

#: How long a command waits for the register's lock, which a count holds over a few local
#: readings of processes, each bounded at 30 seconds.
WAIT_SECONDS = 120.0
_POLL_SECONDS = 0.05

_FOLDER = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
_READ = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
_NEW = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW


class Unsafe(Exception):
    """A file or a folder is not what this code writes, or cannot be reached as it is
    asked to. The message names it, and echoes nothing of what it holds."""


@dataclass(frozen=True)
class Folder:
    """The runtime folder, open: its ``path`` as a message shows it, and the descriptor
    every file in it is reached by."""

    path: Path
    descriptor: int

    def names(self) -> list[str]:
        """What lies in the folder, in order."""
        try:
            return sorted(os.listdir(self.descriptor))
        except OSError as exc:
            raise Unsafe(f"{self.path} cannot be listed ({_said(exc)})") from exc

    def read(self, name: str) -> bytes | None:
        """What the file ``name`` holds, or None where there is none."""
        descriptor = self._opened(name)
        if descriptor is None:
            return None
        with os.fdopen(descriptor, "rb") as handle:
            held = handle.read(LIMIT_BYTES + 1)
        if len(held) > LIMIT_BYTES:
            raise Unsafe(f"{self.path / name} is larger than any file this code writes")
        return held

    def write(self, name: str, held: bytes) -> None:
        """Replace the file ``name`` whole with ``held``, or make it."""
        # The capability's `runtime_ignore` glob keeps a `.json` name out of version control.
        temporary = f".{name}.{secrets.token_hex(4)}.json"
        try:
            descriptor = os.open(temporary, _NEW, 0o600, dir_fd=self.descriptor)
            try:
                with os.fdopen(descriptor, "wb") as handle:
                    handle.write(held)
                os.rename(temporary, name, src_dir_fd=self.descriptor, dst_dir_fd=self.descriptor)
            except BaseException:
                with contextlib.suppress(OSError):
                    os.unlink(temporary, dir_fd=self.descriptor)
                raise
        except OSError as exc:
            raise Unsafe(f"{self.path / name} cannot be written ({_said(exc)})") from exc

    def remove(self, name: str) -> None:
        """Remove the file ``name``, a regular one, or do nothing where there is none."""
        try:
            found = os.stat(name, dir_fd=self.descriptor, follow_symlinks=False)
            if not stat.S_ISREG(found.st_mode):
                raise Unsafe(f"{self.path / name} is no regular file, so it is not removed")
            os.unlink(name, dir_fd=self.descriptor)
        except FileNotFoundError:
            return
        except OSError as exc:
            raise Unsafe(f"{self.path / name} cannot be removed ({_said(exc)})") from exc

    def make(self, name: str) -> bool:
        """Make the lock ``name``, or return False where something lies there already."""
        try:
            os.close(os.open(name, _NEW, 0o600, dir_fd=self.descriptor))
        except FileExistsError:
            return False
        except OSError as exc:
            raise Unsafe(f"{self.path / name} cannot be made ({_said(exc)})") from exc
        return True

    def lock(self, name: str) -> int | None:
        """A descriptor of the lock ``name``, not taken yet, or None where there is none.
        The caller closes it, which lets a lock taken on it go."""
        return self._opened(name)

    def _opened(self, name: str) -> int | None:
        try:
            descriptor = os.open(name, _READ, dir_fd=self.descriptor)
        except FileNotFoundError:
            return None
        except OSError as exc:
            raise Unsafe(f"{self.path / name} is no regular file ({_said(exc)})") from exc
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            os.close(descriptor)
            raise Unsafe(f"{self.path / name} is no regular file")
        return descriptor


def take(descriptor: int) -> bool:
    """Take the lock of an open file, without waiting. False where another holds it."""
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return False
    return True


@contextlib.contextmanager
def locked(path: Path, lock: str, *, create: bool) -> Iterator[Folder | None]:
    """The runtime folder at ``path`` while the lock ``lock`` in it is held, made where it
    is missing, or None as :func:`opened` gives it. The system lets the lock go when its
    holder ends, however it ends. Raises :class:`Unsafe` where it stays held."""
    with opened(path, create=create) as folder:
        if folder is None:
            yield None
            return
        descriptor = _made(folder, lock)
        try:
            deadline = time.monotonic() + WAIT_SECONDS
            while not take(descriptor):
                if time.monotonic() > deadline:
                    raise Unsafe(f"{folder.path / lock} stayed held for {WAIT_SECONDS:g} seconds")
                time.sleep(_POLL_SECONDS)
            yield folder
        finally:
            os.close(descriptor)


def _made(folder: Folder, lock: str) -> int:
    """A descriptor of the lock ``lock``, made where it is missing. Of two commands that
    make it at once, one makes it and both open that one."""
    for _ in range(10):
        descriptor = folder.lock(lock)
        if descriptor is not None:
            return descriptor
        folder.make(lock)
    raise Unsafe(f"{folder.path / lock} is removed each time it is made")


@contextlib.contextmanager
def opened(path: Path, *, create: bool) -> Iterator[Folder | None]:
    """The runtime folder at ``path``, or None where there is none and ``create`` is
    False. Each folder below the working tree's root is opened by its name in the one
    above, following no link."""
    whole = Path(os.path.abspath(path))
    root, below = whole.parents[DEPTH - 1], whole.parts[-DEPTH:]
    try:
        descriptor = os.open(os.path.realpath(root), os.O_RDONLY | os.O_DIRECTORY)
    except OSError as exc:
        raise Unsafe(f"{root} cannot be opened ({_said(exc)})") from exc
    try:
        reached = root
        for name in below:
            reached /= name
            step = _step(descriptor, name, reached, create=create)
            if step is None:
                yield None
                return
            os.close(descriptor)
            descriptor = step
        yield Folder(whole, descriptor)
    finally:
        os.close(descriptor)


def _step(above: int, name: str, reached: Path, *, create: bool) -> int | None:
    """The folder ``name`` in the folder ``above``, made where it is missing."""
    try:
        return os.open(name, _FOLDER, dir_fd=above)
    except FileNotFoundError:
        if not create:
            return None
    except OSError as exc:
        raise Unsafe(f"{reached} is no folder of the working tree ({_said(exc)})") from exc
    try:
        with contextlib.suppress(FileExistsError):
            os.mkdir(name, dir_fd=above)
        return os.open(name, _FOLDER, dir_fd=above)
    except OSError as exc:
        raise Unsafe(f"{reached} cannot be made ({_said(exc)})") from exc


def _said(exc: OSError) -> str:
    """Why the system refused, in its words, a link said as one."""
    if exc.errno in (errno.ELOOP, errno.EMLINK):
        return "a link lies there"
    return exc.strerror or type(exc).__name__
