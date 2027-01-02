"""The harness's session transcripts, which keep what each session showed, a sign-in among
it where one was shown: the folder that holds them, and the means that keep them from a
working run's programs (ADR-120 point 2).

The working form of the runner imports this module by its name, from its own folder
(`_sign_in_working.py`), and so does the probe of the means, `probe-sign-in.py`. Of a working
run, before the harness starts, it asks:

- **the routes** the transcripts open (`transcript_routes`), always, since the harness
  writes the run's own there, and what no deny can close;
- **the folder** (`make_transcript_folders`), made where it is missing, so a deny finds it;
- **the means** (`transcript_means`): the credential setting's deny of the whole folder, the
  run's own session's files among it, to the commands of the shell; the setting that keeps
  the file tools' reads to the working folder and the harness's own files for it, so the
  agent still reads a long output the harness saved; and the checks' sandbox's denies.

A `Read` deny on the folder is no means: it would hide that saved output from the agent too.

It imports the standard library, Python 3.9's, as the runner, and beside it `_sign_in.py`.
"""

from __future__ import annotations

import errno
import os
from typing import NamedTuple

from _sign_in import (
    DENIED_KEYS,
    DENIED_PATHS,
    DENY,
    PATTERN,
    OpenRoute,
    configuration_folders,
    spellings,
    within,
)

#: The folder that holds the transcripts of every session, in the harness's configuration
#: folder: one folder in it for each folder a session started in.
TRANSCRIPT_FOLDER = "projects"

#: The key of the settings' `permissions` that keeps the file tools' reads to the working
#: folder and the harness's own files for it. Claude Code's documentation does not name it,
#: so a release may drop it: only the probe's confirmation says that it holds on one.
FILE_TOOL_READS_BLOCK = "blockFileToolReadsOutsideWorkingDirectories"


class TranscriptMeans(NamedTuple):
    """What keeps the transcripts from a working run's programs: the entries its settings
    add to `sandbox.credentials.files` (`files`) and the keys they add to `permissions`
    (`permissions`), and the paths its checks' sandbox denies reads of (`check_denies`)."""

    files: tuple[dict[str, str], ...]
    permissions: dict[str, bool]
    check_denies: tuple[str, ...]


def transcript_folders(env: dict[str, str]) -> list[str]:
    """The folder of the transcripts in each of the harness's configuration folders. The
    last is its default's, where a run's harness keeps its own, since the runner does not
    pass `CLAUDE_CONFIG_DIR` to it."""
    return [os.path.join(folder, TRANSCRIPT_FOLDER) for folder in configuration_folders(env)]


def make_transcript_folders(env: dict[str, str]) -> None:
    """Make each folder of the transcripts that is missing, open to the person's account
    alone. On Linux the sandbox denies a folder by mounting an empty one over it, so one
    made after the run starts would be readable. Raises `OSError` where one cannot be
    made. A relative folder is `transcript_routes`' to refuse."""
    for folder in transcript_folders(env):
        if os.path.isabs(folder):
            for path in (os.path.dirname(folder), folder):
                os.makedirs(path, mode=0o700, exist_ok=True)


def _denied_paths(folder: str) -> list[str]:
    """The paths a deny of *folder* names: its own, in each spelling, and the real path of
    each folder or file in it that a link keeps elsewhere, which a deny of *folder* does
    not reach."""
    paths = spellings(folder)
    real = os.path.realpath(folder)
    if os.path.isdir(folder):
        with os.scandir(folder) as entries:
            links = sorted(entry.path for entry in entries if entry.is_symlink())
        targets = [os.path.realpath(link) for link in links if os.path.exists(link)]
        paths += [target for target in targets if not within(target, real)]
    return list(dict.fromkeys(paths))


def transcript_routes(env: dict[str, str]) -> tuple[list[OpenRoute], list[str]]:
    """The routes the transcripts open in a working run, to a command of the shell, a file
    tool and a check, each with the means that closes it; and why no deny can close one: a
    path that a rule would read as a pattern, or a relative one, whose folder depends on
    where each program starts (ADR-120 point 3)."""
    folders = transcript_folders(env)
    where = ", ".join(folders)
    routes = [
        OpenRoute("transcript-to-shell", "credential-setting-folder", where),
        OpenRoute("transcript-to-file-tools", "file-tool-reads-block", where),
        OpenRoute("transcript-to-check", "checks-sandbox-deny", where),
    ]
    problems = []
    for folder in folders:
        if not os.path.isabs(folder):
            problems.append(
                f"the folder of the harness's session transcripts {folder} is a relative path, "
                "so no deny can name it"
            )
            continue
        problems += [
            f"the folder of the harness's session transcripts {path} holds a character a deny "
            "rule reads as a pattern"
            for path in _denied_paths(folder)
            if PATTERN.search(path)
        ]
    return routes, problems


def transcript_means(env: dict[str, str]) -> TranscriptMeans:
    """The means a working run's settings and its checks' sandbox carry. Raises
    `FileNotFoundError` where a folder is missing, since a deny of it would hide nothing:
    `make_transcript_folders` makes it first."""
    paths: list[str] = []
    for folder in transcript_folders(env):
        if not os.path.isdir(folder):
            raise FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT), folder)
        paths += _denied_paths(folder)
    paths = list(dict.fromkeys(paths))
    return TranscriptMeans(
        files=tuple({DENIED_KEYS[DENIED_PATHS]: path, "mode": DENY} for path in paths),
        permissions={FILE_TOOL_READS_BLOCK: True},
        check_denies=tuple(paths),
    )
