"""A looking run's folder and the word on its answer (ADR-126).

A command may need an agent's eyes on a file that came from a stranger, and nothing
more. The backbone's run command (`agent_runs`) hands such a run one folder that holds
copies of the files its caller named, and the adapter's runner lets the agent open
those and nothing else. This module makes the folder and reads the runner's word:

- **The files** (`Handed`): each a regular file, copied through no link under the plain
  name its caller gives it. The caller chooses the name, never the stranger's own.
- **The folder** (`folder`) lies in a run's folder of its own in the run root, where a
  confined run's clone lies (`agent_confinement.run_folder`), and is removed on every
  exit. What a killed run left goes as its clone would (ADR-066 point 7).
- **The word on the answer** (`Word`): why the runner withheld it, or that it did not. An
  answer that does not say is never handed on.
"""

from __future__ import annotations

import contextlib
import os
import re
import shutil
import stat
from collections.abc import Generator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import cast

from project_kit import agent_confinement
from project_kit.agent_confinement import Refused

#: The folder the run looks in, beside the file that names the run's process, which it
#: must not find there.
LOOK = "look"

#: A file's name in that folder: a letter or digit, then letters, digits, dots,
#: underscores and hyphens. So no name is a path, or one of the harness's hidden files.
FILE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")

_READ_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
_WRITE_FLAGS = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW


@dataclass(frozen=True)
class Handed:
    """One file a caller hands over: its `name` in the run's folder, and the file."""

    name: str
    source: Path


def problem(files: Sequence[Handed]) -> str | None:
    """Why `files` cannot be handed to a looking run as they are named, or None. Whether
    each is a regular file is judged when it is copied."""
    taken: set[str] = set()
    for file in files:
        if not FILE_NAME.fullmatch(file.name):
            return (
                f"the name {file.name!r} is not a plain file name: a letter or digit, then "
                "letters, digits, '.', '_' or '-'"
            )
        # A file system may hold two names that differ only in case as one.
        if file.name.lower() in taken:
            return f"two files are handed over under the name {file.name}"
        taken.add(file.name.lower())
        if not file.source.is_absolute():
            return f"the file handed over as {file.name}, {file.source}, is not an absolute path"
    return None


@contextlib.contextmanager
def folder(project_root: Path, files: Sequence[Handed]) -> Generator[Path]:
    """The folder of one looking run, holding a copy of each of `files` and nothing else,
    for the length of the block. Raises `Refused` where it cannot be made, or a file is
    not a regular file that can be read."""
    with agent_confinement.run_folder(project_root) as run:
        look = run / LOOK
        try:
            look.mkdir(mode=0o700)
        except OSError as exc:
            raise Refused(
                f"the looking run's folder cannot be made: {exc.strerror or exc}",
                cause=agent_confinement.RUN_FOLDER,
            ) from exc
        for file in files:
            _copy(file, look / file.name)
        yield look


def _copy(file: Handed, target: Path) -> None:
    """Copy one file handed over into `target`, a new file, judged by what was opened."""
    shown = f"the file handed over as {file.name}, {file.source},"
    try:
        handle = os.open(file.source, _READ_FLAGS)
    except OSError as exc:
        if file.source.is_symlink():
            raise Refused(f"{shown} is a symbolic link, not a regular file") from exc
        raise Refused(f"{shown} cannot be read: {exc.strerror or exc}") from exc
    try:
        if not stat.S_ISREG(os.fstat(handle).st_mode):
            raise Refused(f"{shown} is not a regular file")
        with (
            os.fdopen(handle, "rb", closefd=False) as reader,
            os.fdopen(os.open(target, _WRITE_FLAGS, 0o600), "wb") as writer,
        ):
            shutil.copyfileobj(reader, writer)
    except OSError as exc:
        raise Refused(f"{shown} cannot be copied: {exc.strerror or exc}") from exc
    finally:
        os.close(handle)


@dataclass(frozen=True)
class Word:
    """The runner's word on a finished run's answer: why it is `withheld`, or None where
    the harness's report shows that the run did nothing but open its files."""

    withheld: str | None


def word(document: object) -> Word | None:
    """The word the runner's answer gives, or None where it gives none that can be read."""
    if not isinstance(document, Mapping):
        return None
    fields = cast("Mapping[str, object]", document)
    if "withheld" not in fields:
        return None
    withheld = fields["withheld"]
    if withheld is None:
        return Word(None)
    return Word(withheld) if isinstance(withheld, str) and withheld else None
