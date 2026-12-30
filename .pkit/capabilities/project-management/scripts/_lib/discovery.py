"""Where a project's documents and artefacts lie at one commit, as the backbone's
discovery answers it (`pkit friction artefacts --json --at`, the CLI README, "friction
artefacts").

The one place this capability asks for that document at a commit. A reading that needs
the project's documentation roots or its places at another state takes them from here,
and never reads the backbone's configuration itself.
"""

from __future__ import annotations

import functools
import json
import os
import subprocess
from collections.abc import Mapping
from pathlib import Path
from typing import Any

# Dual-form, as `friction_answers`, which imports this module, is.
try:
    from _lib import backbone
    from _lib import document_keys as keys
except ImportError:  # pragma: no cover
    import backbone  # type: ignore[no-redef]
    import document_keys as keys  # type: ignore[no-redef]

ARGV = ("pkit", "friction", "artefacts", "--json", "--at")
SCHEMA_VERSION = 1
TIMEOUT = 600


class NoAnswer(Exception):
    """The backbone gave no document this capability can read, and the message says why."""


def command_at(commit: str) -> str:
    """The command asked at `commit`, as a message names it."""
    return f"`{' '.join(ARGV)} {commit}`"


def document_at(commit: str, *, cwd: Path | None = None) -> Any:
    """What the command prints at `commit`, from the checkout `cwd` or the working
    directory's, unrouted. Raises `NoAnswer`."""
    command = command_at(commit)
    ask = backbone.run if cwd is None else functools.partial(backbone.run, cwd=cwd)
    try:
        proc = ask(
            [*ARGV, commit],
            env={**os.environ, "PKIT_NO_ROUTE": "1"},
            capture_output=True,
            text=True,
            check=False,
            timeout=TIMEOUT,
        )
    except FileNotFoundError as exc:
        raise NoAnswer(f"{command}: `pkit` is not on PATH ({exc})") from exc
    except subprocess.TimeoutExpired as exc:
        raise NoAnswer(f"{command}: it did not answer within {TIMEOUT}s") from exc
    except OSError as exc:
        raise NoAnswer(f"{command}: it could not be run ({exc})") from exc
    said = [line.strip() for line in (proc.stderr or "").splitlines() if line.strip()]
    if proc.returncode != 0:
        why = f"{command}: it exited {proc.returncode}" + (f": {said[-1]}" if said else "")
        raise NoAnswer(why)
    try:
        return json.loads(proc.stdout or "")
    except ValueError as exc:
        raise NoAnswer(f"{command}: its answer is not JSON") from exc


def known(document: Any, command: str) -> Mapping[str, Any]:
    """`document`, where it is one of the version this capability reads. Raises `NoAnswer`."""
    version = document.get("schema_version") if isinstance(document, dict) else None
    if type(version) is not int or version != SCHEMA_VERSION:
        raise NoAnswer(f"{command}: its answer is not a document of version {SCHEMA_VERSION}")
    return document


def internal_root(document: Any, command: str) -> str:
    """The project's internal documentation root, from the repository's root. Raises
    `NoAnswer`."""
    try:
        return keys.text(keys.mapping(known(document, command), "roots", ""), "internal", "roots")
    except keys.Untold as exc:
        raise NoAnswer(f"{command}: its answer is one pm cannot read: {exc}") from exc
