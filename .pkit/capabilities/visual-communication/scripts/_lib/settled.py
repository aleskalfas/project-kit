"""What is settled for a comparison of a change with the default branch, as the backbone
answers it: `pkit repository base --json` (COR-054 point 5).

A capability script never resolves the default branch or a base, and never computes where a
branch left one: it reads the backbone's one answer (COR-054 points 2, 3 and 5). The base is
the one named on the command line, else the variable a pipeline sets for every such check,
else the default branch; the backbone picks it, and this reading only passes the name on.

- **The document** (`document`): the run of `pkit`, through `backbone.run`, what it says on
  standard error passed on, such as a base read from a local branch. A run that gives no
  document, and one of a version this reading does not know, are no answer (`Unanswered`).
- **The reading** (`read`): the keys it needs, found by their names, and every other key
  ignored (ADR-097 point 3). A key it needs that is missing, a null where the contract prints
  none, or a value of another type is no answer either: it never takes a base it was not
  given.

Standard library only.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from _lib import backbone

#: The backbone's reading of a comparison's base, and its version this capability reads.
BASE_ARGV = ("pkit", "repository", "base", "--json")
READING_VERSION = 1


class Unanswered(Exception):
    """The backbone gave no answer this capability can read: the message says why."""


@dataclass(frozen=True)
class Settled:
    """What the backbone answers for a comparison.

    - `ref`: the base, as the backbone read it, such as `origin/main`.
    - `tip`: the base's commit, or None where it resolves to nothing.
    - `fork`: where the branch left the base, or None where it cannot be read here.
    - `problem`: why no comparison can be made, in the backbone's words, or None.
    - `default`: the default branch's commit, or None where it names none.
    - `unborn`: whether the default branch has no commit yet, so it holds nothing.
    """

    ref: str
    tip: str | None
    fork: str | None
    problem: str | None
    default: str | None
    unborn: bool


def settled(root: Path, base: str | None) -> Settled:
    """What the backbone answers for a comparison at `root`, `base` being the base named on
    the command line, if any. Raises Unanswered."""
    return read(document(root, base))


def document(root: Path, base: str | None) -> Mapping[str, Any]:
    """The document `pkit repository base --json` prints at `root`, with `--base` where a
    base is named. What it says on standard error is passed on. Raises Unanswered where the
    run gives no document."""
    argv = [*BASE_ARGV, *(() if base is None else (f"--base={base}",))]
    shown = " ".join(BASE_ARGV)
    try:
        proc = backbone.run(argv, cwd=root, capture_output=True, text=True, check=False)
    except OSError as exc:
        raise Unanswered(f"`pkit` could not be run ({exc})") from exc
    if proc.stderr:
        sys.stderr.write(proc.stderr)
    try:
        found = json.loads(proc.stdout or "")
    except ValueError:
        found = None
    if proc.returncode != 0 or not isinstance(found, Mapping):
        raise Unanswered(f"`{shown}` exited {proc.returncode} without its document")
    return found


def version_problem(found: Mapping[str, Any]) -> str | None:
    """Why this capability does not read `found`, a document of `pkit repository base
    --json`, by its version; None where it reads it."""
    version = found.get("schema_version")
    if type(version) is int and version == READING_VERSION:
        return None
    return (
        f"`{' '.join(BASE_ARGV)}` answered schema_version {version!r}; this capability reads "
        f"{READING_VERSION}"
    )


def read(found: Mapping[str, Any]) -> Settled:
    """`found`, a document of `pkit repository base --json`, as what is settled. Raises
    Unanswered for a version this capability does not read, and for a key it needs that is
    missing, null where the contract prints no null, or of another type."""
    problem = version_problem(found)
    if problem is not None:
        raise Unanswered(problem)
    branch = _object(found, "default_branch")
    base = _object(found, "base")
    return Settled(
        ref=_text(base, "base.ref"),
        tip=_text_or_null(base, "base.tip"),
        fork=_text_or_null(base, "base.fork"),
        problem=_text_or_null(base, "base.problem"),
        default=_text_or_null(branch, "default_branch.commit"),
        unborn=_flag(branch, "default_branch.unborn"),
    )


def _object(found: Mapping[str, Any], key: str) -> Mapping[str, Any]:
    value = found.get(key)
    if not isinstance(value, Mapping):
        raise _untold(key)
    return value


def _text(found: Mapping[str, Any], key: str) -> str:
    value = found.get(key.rpartition(".")[2])
    if not isinstance(value, str):
        raise _untold(key)
    return value


def _text_or_null(found: Mapping[str, Any], key: str) -> str | None:
    name = key.rpartition(".")[2]
    if name not in found:
        raise _untold(key)
    value = found[name]
    if value is not None and not isinstance(value, str):
        raise _untold(key)
    return value or None


def _flag(found: Mapping[str, Any], key: str) -> bool:
    value = found.get(key.rpartition(".")[2])
    if not isinstance(value, bool):
        raise _untold(key)
    return value


def _untold(key: str) -> Unanswered:
    return Unanswered(
        f"`{' '.join(BASE_ARGV)}` answered a document this capability cannot read: `{key}` is "
        f"missing or of another type"
    )
