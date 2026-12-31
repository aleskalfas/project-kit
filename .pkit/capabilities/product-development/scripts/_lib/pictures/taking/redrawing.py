"""A picture's file from the web handed to the imaging library, in a process of its own, and its
pixels alone taken back (DEC-010 point 3). The program that process runs, `pictures/redraw.py`, pins
the library.

- **Started before anything is fetched.** `Redrawing` starts one as it is entered, so a computer
  that lacks the library is told before a site is asked for anything. The library is never fetched
  here: `INSTALL` is the command that does.
- **One process for each file,** so a file that breaks one, or takes it over, meets no other.
- **What holds and what does not.** A crash or an endless loop ends that process alone, and it is
  given none of the command's secrets. It still runs as the person, with their reach to their files
  and the network.
- **Its answer is data,** held to the limits and to what a picture's file begins with."""

from __future__ import annotations

import contextlib
import json
import os
import select
import signal
import subprocess
import time
from collections.abc import Sequence
from dataclasses import dataclass
from types import TracebackType
from typing import Any

from _lib import REDRAW
from _lib.pictures.picture_limits import Limits
from _lib.pictures.taking.in_time import OUT_OF_TIME, RAN_OUT

#: The command that puts the pinned library on this computer, asking the network for it.
INSTALL = ("uv", "sync", "--script", str(REDRAW))

_START = ("uv", "run", "--quiet", "--offline", "--script", str(REDRAW))

#: What of the command's environment the process is given: where `uv` keeps the library, and the
#: language. Whatever else the command holds, such as a credential, stays with it.
ENVIRONMENT = (
    *("HOME", "PATH", "TMPDIR", "LANG", "LC_ALL", "LC_CTYPE"),
    *("XDG_CACHE_HOME", "XDG_DATA_HOME", "UV_CACHE_DIR", "UV_PYTHON_INSTALL_DIR"),
)

_READY = b"ready\n"

#: How long a process that was stopped has to be gone, in seconds.
_GONE = 5.0

#: How long the library's installing may take, in seconds.
_INSTALLED = 300.0

#: How the file of each kind that is kept begins.
_BEGINS = {"jpeg": b"\xff\xd8\xff", "png": b"\x89PNG\r\n\x1a\n"}

# --- why no picture came of a file, beside the program's own codes -----------------------------

#: The library stopped on the file, or gave no answer this module takes.
STOPPED = "stopped"
#: The library took longer than one file may.
TOO_SLOW = "too-slow"


class NoLibrary(Exception):
    """The imaging library does not start on this computer, and why."""


def install() -> None:
    """Put the pinned library on this computer. Raises NoLibrary where that fails."""
    try:
        done = subprocess.run(
            INSTALL, capture_output=True, text=True, check=False, timeout=_INSTALLED
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise NoLibrary(f"the imaging library could not be installed: {exc}") from exc
    if done.returncode != 0:
        last = "".join(f": {each}" for each in done.stderr.strip().splitlines()[-1:])
        raise NoLibrary(f"the imaging library could not be installed{last}")


class NotRedrawn(Exception):
    """Why no picture came of a file: a code, one of those above, `OUT_OF_TIME` or one of the
    program's own (`no-picture`, `too-many-pixels`, `broken`, `too-heavy`), and in words."""

    def __init__(self, why: str, words: str) -> None:
        super().__init__(words)
        self.why = why


@dataclass(frozen=True)
class Redrawn:
    """A picture's new file, `jpeg` or `png`, and its size in pixels; and what the fields of the
    file that came named, each None where they named none: its owner or maker, its licence, and its
    notice of copyright, which may name either."""

    image: bytes
    kind: str
    width: int
    height: int
    owner: str | None
    licence: str | None
    notice: str | None


class Redrawing:
    """The imaging library, ready for the next file while it is entered: `by` is the moment of the
    monotonic clock by which all is done. Entering it raises NoLibrary, or NotRedrawn where it is
    not ready by then."""

    def __init__(self, limits: Limits, by: float) -> None:
        self._limits = limits
        self._by = by
        self._ready: subprocess.Popen[bytes] | None = None

    def __enter__(self) -> Redrawing:
        self._ready = self._start()
        return self

    def __exit__(
        self,
        _kind: type[BaseException] | None,
        _error: BaseException | None,
        _trace: TracebackType | None,
    ) -> None:
        if self._ready is not None:
            stop(self._ready)

    def redraw(self, file: bytes) -> Redrawn:
        """The picture `file` holds, made anew from its pixels. Raises NotRedrawn."""
        process, self._ready = self._ready or self._start(), None
        try:
            answer, _ = process.communicate(file, timeout=min(self._left(), self._limits.unpacking))
        except subprocess.TimeoutExpired as exc:
            if not self._left():
                raise NotRedrawn(OUT_OF_TIME, RAN_OUT) from exc
            raise NotRedrawn(TOO_SLOW, "the imaging library took too long over it") from exc
        finally:
            stop(process)
        if process.returncode != 0:
            raise NotRedrawn(STOPPED, "the imaging library stopped on it")
        return self._read(answer)

    def _left(self) -> float:
        return max(0.0, self._by - time.monotonic())

    def _start(self) -> subprocess.Popen[bytes]:
        """A process whose library is there, waiting for a file."""
        limits = self._limits
        most = (limits.pixels, limits.longer_side, limits.kept_bytes)
        try:
            return start([str(each) for each in most], self._left())
        except TimeoutError as exc:
            raise NotRedrawn(OUT_OF_TIME, RAN_OUT) from exc

    def _read(self, answer: bytes) -> Redrawn:
        """The program's answer, held to what it may be."""
        line, _, image = answer.partition(b"\n")
        try:
            said: Any = json.loads(line)
            if "refused" in said:
                raise NotRedrawn(str(said["refused"]), str(said["words"]))
            redrawn = Redrawn(
                image,
                str(said["kind"]),
                int(said["width"]),
                int(said["height"]),
                *(None if said[name] is None else str(said[name]) for name in _FIELDS),
            )
        except (ValueError, KeyError, TypeError) as exc:
            raise NotRedrawn(STOPPED, "the imaging library gave no answer") from exc
        begins = _BEGINS.get(redrawn.kind)
        if (
            begins is None
            or not image.startswith(begins)
            or len(image) > self._limits.kept_bytes
            or not 0 < max(redrawn.width, redrawn.height) <= self._limits.longer_side
        ):
            raise NotRedrawn(STOPPED, "the imaging library gave an answer that is no picture")
        return redrawn


_FIELDS = ("owner", "licence", "notice")


# --- the process ------------------------------------------------------------------------------


def start(arguments: Sequence[str], seconds: float) -> subprocess.Popen[bytes]:
    """The program started with `arguments`, its library there. Whoever starts it ends it, with
    `stop`. Raises NoLibrary, or TimeoutError where it is not ready within `seconds`."""
    try:
        process = subprocess.Popen(
            [*_START, *arguments],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env={name: os.environ[name] for name in ENVIRONMENT if name in os.environ},
            start_new_session=True,
        )
    except OSError as exc:
        raise NoLibrary(f"`uv`, which starts the imaging library, does not: {exc}") from exc
    try:
        _await(process, seconds)
    except BaseException:
        stop(process)
        raise
    return process


def _await(process: subprocess.Popen[bytes], seconds: float) -> None:
    """Wait until `process` says that it is ready."""
    said, _, _ = select.select([process.stdout], [], [], seconds)
    if not said:
        raise TimeoutError
    assert process.stdout is not None
    if process.stdout.readline() != _READY:
        why = b""
        with contextlib.suppress(subprocess.TimeoutExpired):
            _, why = process.communicate(timeout=_GONE)
        last = why.decode("utf-8", "replace").strip().splitlines()[-1:]
        raise NoLibrary(
            "the imaging library is not on this computer, or does not start"
            + "".join(f": {each}" for each in last)
        )


def kill(process: subprocess.Popen[bytes]) -> None:
    """Kill `process` and all it started, and wait for nothing."""
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(process.pid, signal.SIGKILL)


def stop(process: subprocess.Popen[bytes]) -> None:
    """End `process` and all it started, and let go of what it held."""
    kill(process)
    with contextlib.suppress(subprocess.TimeoutExpired):
        process.wait(_GONE)
    for pipe in (process.stdin, process.stdout, process.stderr):
        if pipe is not None:
            with contextlib.suppress(BrokenPipeError):  # what it was never handed is let go of too
                pipe.close()
