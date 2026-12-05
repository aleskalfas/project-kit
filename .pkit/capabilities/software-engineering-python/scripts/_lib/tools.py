"""The command's interpreter: finding the project's environment and its tools, and running
them ([software-engineering-python:DEC-001-python-floor] point 3).

The tools run from the project's Python environment: the one the floor's check names as
active, else the one at the repository's root under `.venv`. Where it finds neither, or a
tool is not in it, the tool is missing, with how to install it. A process that fails is no
answer. The project's interpreter runs the bundle's own scripts as
`python -I <scripts> <entry>`, so they reach `_lib` from the `scripts/` folder, standard
library alone.
"""

from __future__ import annotations

import json
import os
import subprocess
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import answer

#: The bundle's `scripts/` folder, which the project's interpreter runs.
SCRIPTS = Path(__file__).resolve().parents[1]

#: The name of the environment at the repository's root.
DEFAULT_ENVIRONMENT = ".venv"

#: How to make the interpreter a script of the bundle's runs on, for the tool it names.
NO_INTERPRETER = (
    "the {tool} runs on the project's own interpreter: create the project's environment, "
    "such as with `uv sync`"
)


class NoAnswer(Exception):
    """A tool ran and failed: the command gives no answer."""


@dataclass(frozen=True)
class Located:
    """The project's environment, and each tool found in it, or None."""

    environment: Path | None
    ruff: Path | None
    python: Path | None


def environment_of(data: Mapping[str, Any], root: Path) -> Path | None:
    """The project's environment: the one the input names as active, else `.venv` at the
    repository's root. Where the input says nothing of it, the variable that names an
    active environment is read in its place."""
    active = data.get("environment") if "environment" in data else os.environ.get("VIRTUAL_ENV")
    if isinstance(active, str) and active and Path(active).is_dir():
        return Path(active)
    default = root / DEFAULT_ENVIRONMENT
    return default if default.is_dir() else None


def tool_path(environment: Path, tool: str) -> Path | None:
    """The tool's executable in the environment, or None."""
    folder = "Scripts" if os.name == "nt" else "bin"
    name = f"{tool}.exe" if os.name == "nt" else tool
    path = environment / folder / name
    return path if path.is_file() and os.access(path, os.X_OK) else None


def located(data: Mapping[str, Any], root: Path) -> Located:
    """The environment and each tool in it, resolved once for every answer."""
    environment = environment_of(data, root)
    if environment is None:
        return Located(None, None, None)
    return Located(
        environment, tool_path(environment, answer.RUFF), tool_path(environment, answer.PYTHON)
    )


def missing(environment: Path | None, tool: str, install: str) -> dict[str, str]:
    """The answer's entry for a tool the environment lacks, with how to install it."""
    where = (
        f"it is not in the environment {environment}"
        if environment is not None
        else f"no Python environment is active, and none is at {DEFAULT_ENVIRONMENT}"
    )
    return {"tool": tool, "install": f"{where}: {install}"}


def run(
    argv: Sequence[str], cwd: Path, stdin: str | None = None
) -> subprocess.CompletedProcess[str]:
    """`argv` run from `cwd`, `stdin` on its standard input, its output captured."""
    return subprocess.run(
        list(argv), cwd=cwd, input=stdin, capture_output=True, text=True, check=False
    )


def failed(what: str, proc: subprocess.CompletedProcess[str]) -> NoAnswer:
    """No answer, for a run of `what` that ended other than as asked."""
    said = proc.stderr.strip().splitlines()
    return NoAnswer(f"{what} exited {proc.returncode}" + (f": {said[-1]}" if said else ""))


def run_python(python: Path, tree: Path, entry: str, document: Mapping[str, Any]) -> dict[str, Any]:
    """The JSON document that `entry` of the bundle's scripts prints, run by the project's
    interpreter from `tree` with `document` on its standard input."""
    what = f"the bundle's `{entry}`"
    proc = run([str(python), "-I", str(SCRIPTS), entry], tree, json.dumps(document))
    if proc.returncode != 0:
        raise failed(what, proc)
    try:
        printed = json.loads(proc.stdout)
    except ValueError as exc:
        raise NoAnswer(f"{what} printed something other than its JSON: {exc}") from exc
    if not isinstance(printed, dict):
        raise NoAnswer(f"{what} printed something other than one JSON object")
    return printed
