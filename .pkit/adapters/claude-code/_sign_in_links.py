"""The links in a folder that lead out of it, which the sign-in module, `_sign_in.py`,
asks of each folder holding the harness's sign-in: a deny of the folder, or the run's
reads that keep it out, need not reach the file such a link leads to (ADR-120 point 3).

Standard library only, and Python 3.9's, as the runner.
"""

from __future__ import annotations

import os
import re

#: What makes a folder a Python virtual environment, and the folder of its programs.
ENVIRONMENT_FILE = "pyvenv.cfg"
PROGRAMS_FOLDER = "bin"

#: The names an environment and the Python it was made from give the interpreter.
INTERPRETER = re.compile(r"python(\d+(\.\d+)?t?)?")


def links_out_of(folder: str) -> list[str]:
    """Each link beneath *folder*, at any depth, that leads to an existing file or folder
    outside it, by the path the link lies at, save a virtual environment's links to its
    interpreter, which is no sign-in. A folder a link leads to is searched as one beneath
    *folder* is, each folder once, so links that form a loop end. A folder this process
    cannot list is left out: the run's programs run as the same user."""
    root = os.path.realpath(folder)
    found: list[str] = []
    searched: set[str] = set()
    pending = [folder]
    while pending:
        current = pending.pop()
        real = os.path.realpath(current)
        if real in searched:
            continue
        searched.add(real)
        try:
            names = sorted(os.listdir(current))
        except OSError:
            continue
        for name in names:
            path = os.path.join(current, name)
            if os.path.islink(path) and os.path.exists(path):
                target = os.path.realpath(path)
                leads_out = os.path.commonpath((root, target)) != root
                if leads_out and not _is_interpreter_link(path):
                    found.append(path)
            if os.path.isdir(path):
                pending.append(path)
    return found


def _is_interpreter_link(link: str) -> bool:
    """Whether *link* is a virtual environment's own link to its interpreter: it bears an
    interpreter's name in the environment's programs folder, and leads to an interpreter
    in the folder the environment's file names. The Google Cloud CLI keeps such an
    environment in `~/.config/gcloud/virtenv`. That its target is executable would tell
    nothing: under WSL every file on a mounted drive is."""
    programs, name = os.path.split(link)
    if os.path.basename(programs) != PROGRAMS_FOLDER or not INTERPRETER.fullmatch(name):
        return False
    home = _interpreter_folder(os.path.dirname(programs))
    if home is None:
        return False
    try:
        interpreters = [entry for entry in os.listdir(home) if INTERPRETER.fullmatch(entry)]
    except (OSError, ValueError):  # ValueError: the file's `home` holds a NUL byte
        return False
    target = os.path.realpath(link)
    return any(os.path.realpath(os.path.join(home, entry)) == target for entry in interpreters)


def _interpreter_folder(environment: str) -> str | None:
    """The folder of the Python a virtual environment was made from, which its file gives
    as `home`; None where *environment* is no virtual environment, or its file cannot be
    read or gives no absolute path."""
    path = os.path.join(environment, ENVIRONMENT_FILE)
    try:
        with open(path, encoding="utf-8", errors="surrogateescape") as file:
            lines = file.read().splitlines()
    except OSError:
        return None
    for line in lines:
        key, _, value = line.partition("=")
        if key.strip().lower() == "home":
            home = value.strip()
            return home if os.path.isabs(home) else None
    return None
