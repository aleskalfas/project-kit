"""Smaller WebP copies of kept pictures, so that a page which holds many can be sent (DEC-010 point
10). `picture_limits.read_copies` gives the sizes a page asks for.

- **One process makes them all,** by the program that pins the imaging library. What it is handed
  was made anew from its pixels before it was kept, so no picture needs a process of its own. Where
  one ends the process all the same, the next is served by a new one.
- **Nothing is kept on the disk,** so a picture that is removed leaves no copy behind."""

from __future__ import annotations

import contextlib
import json
import shlex
import subprocess
import threading
from collections.abc import Iterator
from dataclasses import dataclass
from types import TracebackType
from typing import Any

from _lib.pictures.picture_limits import CopySize, Limits
from _lib.pictures.taking import redrawing
from _lib.pictures.taking.redrawing import NoLibrary

#: The kind of file each copy is, as a data address names it.
KIND = "webp"

#: The program's first argument where copies are asked for.
_COPIES = "copies"


class NotCopied(Exception):
    """Why no copy came of one picture, in words. The next may still be copied."""


@dataclass(frozen=True)
class Copy:
    """A copy's file and its size in pixels."""

    image: bytes
    width: int
    height: int


class PictureCopies:
    """The imaging library, ready to copy one picture after another while it is entered. Entering it
    raises NoLibrary where the library does not start on this computer, whose words name the command
    that installs it."""

    def __init__(self, limits: Limits) -> None:
        self._limits = limits
        self._process: subprocess.Popen[bytes] | None = None

    def __enter__(self) -> PictureCopies:
        self._process = self._start()
        return self

    def __exit__(
        self,
        _kind: type[BaseException] | None,
        _error: BaseException | None,
        _trace: TracebackType | None,
    ) -> None:
        self._stop()

    def copy(self, file: bytes, size: CopySize) -> Copy:
        """A copy of the picture `file` holds, no larger than `size` and never larger than the
        picture. Raises NotCopied, and NoLibrary where the library had to start again and did
        not."""
        process = self._process = self._process or self._start()
        try:
            with _ended_after(process, self._limits.unpacking):
                return _asked(process, file, size)
        except NotCopied:  # a whole answer, after which the program waits for the next picture
            raise
        except (OSError, ValueError, KeyError, TypeError) as exc:
            self._stop()
            raise NotCopied("the imaging library stopped on it, or took too long over it") from exc
        except BaseException:  # half an answer may be left, which would pass for the next one's
            self._stop()
            raise

    def _start(self) -> subprocess.Popen[bytes]:
        seconds = self._limits.unpacking
        try:
            return redrawing.start([_COPIES, str(self._limits.pixels)], seconds)
        except TimeoutError as exc:
            raise NoLibrary(f"the imaging library did not start in {seconds:g} seconds") from exc
        except NoLibrary as exc:
            raise NoLibrary(f"{exc}. `{shlex.join(redrawing.INSTALL)}` installs it") from exc

    def _stop(self) -> None:
        if self._process is not None:
            redrawing.stop(self._process)
            self._process = None


@contextlib.contextmanager
def _ended_after(process: subprocess.Popen[bytes], seconds: float) -> Iterator[None]:
    """Kill `process` once `seconds` have passed, so that nothing waits on it any longer. Raises
    TimeoutError where that came to pass, even as its answer was read."""
    ended = threading.Event()

    def end() -> None:
        ended.set()
        redrawing.kill(process)

    timer = threading.Timer(seconds, end)
    timer.start()
    try:
        yield
    finally:
        timer.cancel()
        timer.join()
    if ended.is_set():
        raise TimeoutError


def _asked(process: subprocess.Popen[bytes], file: bytes, size: CopySize) -> Copy:
    """The copy of `file` that `process` makes. Raises NotCopied where it refuses, and OSError,
    ValueError, KeyError or TypeError where it gives no answer, or none that is such a copy."""
    assert process.stdin is not None and process.stdout is not None
    ask = {"bytes": len(file), "longer-side": size.longer_side, "quality": size.quality}
    process.stdin.write(json.dumps(ask).encode() + b"\n" + file)
    process.stdin.flush()
    said: Any = json.loads(process.stdout.readline())
    if "refused" in said:
        raise NotCopied(str(said["words"]))
    copy = Copy(process.stdout.read(said["bytes"]), said["width"], said["height"])
    fits = 0 < max(copy.width, copy.height) <= size.longer_side
    whole = len(copy.image) == said["bytes"]
    if not (fits and whole and copy.image[:4] + copy.image[8:12] == b"RIFFWEBP"):
        raise ValueError("the answer is no copy of that size")
    return copy
