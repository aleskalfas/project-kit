"""Making a Task's working tree: `pkit workspace add` (ADR-127 point 4).

A tree is a linked working tree of the clone, made detached at the tip, the default
branch's commit at the host, so whoever builds in it cuts the Task's branch there. It
lies in `.pkit-local/trees/` (`local_folder`), inside the project's folder, where the
clone's cleanup covers it unasked, or where `--path` names.

- :func:`place` decides where the tree goes, or refuses, and changes nothing.
- :func:`add` clears what is due, whose failure is only said, fetches the tip, and makes
  the tree. Where the tip cannot be fetched it makes none: a tree at an older commit
  would look like one at the tip.
- :func:`sandbox_sign` says how a command can tell it runs inside a Linux sandbox. There
  the command refuses: the sandbox gives a command a process space of its own, which
  hides from the cleanup the programs that work in the clone's other trees, and lets
  git write only part of the clone.
"""

from __future__ import annotations

import os
import re
import shlex
import subprocess
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from project_kit import (
    command_runner,
    default_branch,
    local_folder,
    session_guard,
    workspace_cleanup,
)
from project_kit import workspace_usage as usage

NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}")
"""A tree's name: one folder's name, which nothing reads as an option or a path."""

FETCH_SECONDS = 300
"""How long the fetch of the tip may take before no tree is made."""

FIRST_PROCESS = Path("/proc/1/comm")
"""Where Linux names the first process of a command's process space."""

SANDBOX_VARIABLE = "SANDBOX_RUNTIME"
"""The variable the sandbox runtime Claude Code uses sets for each command it confines."""

SANDBOX_PROGRAM = "bwrap"
"""Bubblewrap, which Linux sandboxes run commands under: the first process of the space
it makes."""


class AddRefused(Exception):
    """No tree was made; the message says why."""


@dataclass(frozen=True)
class Place:
    """Where a tree goes: its path, and the main checkout whose local folder holds it,
    None where `--path` named another place."""

    path: Path
    main: Path | None


@dataclass(frozen=True)
class Added:
    """The tree made: its path, the commit it stands at, what that commit is the tip of,
    and the name git registered it under, by which the cleanup lists it."""

    path: Path
    commit: str
    tip_of: str
    registered: str

    def as_json(self) -> dict[str, Any]:
        return {
            "schema_version": 1,
            "added": str(self.path),
            "commit": self.commit,
            "tip_of": self.tip_of,
            "registered": self.registered,
        }


# ---- where the tree goes ---------------------------------------------------------------


def sandbox_sign(env: Mapping[str, str]) -> str | None:
    """What shows that this command runs inside a Linux sandbox, or None."""
    if not sys.platform.startswith("linux"):
        return None
    if env.get(SANDBOX_VARIABLE):
        return f"{SANDBOX_VARIABLE} is set"
    try:
        first = FIRST_PROCESS.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return None
    return f"its first process is {SANDBOX_PROGRAM}" if first == SANDBOX_PROGRAM else None


def place(root: Path, name: str, path: Path | None, env: Mapping[str, str]) -> Place:
    """Where the tree `name` goes, asked from the checkout `root`: at `path` where the
    call named one, else in the main checkout's local folder. Raises `AddRefused`."""
    if NAME.fullmatch(name) is None:
        raise AddRefused(
            f"{name!r} is no name for a tree: give letters, digits, `.`, `_` and `-`, starting "
            "with a letter or a digit, such as the Task's number"
        )
    sign = sandbox_sign(env)
    if sign is not None:
        again = ["pkit", "workspace", "add", name, *(["--path", str(path)] if path else [])]
        raise AddRefused(
            f"this command runs inside a Linux sandbox ({sign}), which hides from the cleanup "
            "the programs working in other trees and keeps git from writing the whole clone. "
            f"Run it in your own terminal: `cd {shlex.quote(str(root))} && {shlex.join(again)}`"
        )
    common = usage.common_dir(root)
    if common is None:
        raise AddRefused(f"{root} lies in no git repository")
    if path is not None:
        return _free(Place(path, None))
    main = local_folder.main_checkout(root, common)
    if main is None:
        raise AddRefused(
            f"the clone at {common} has no main checkout to hold the tree, as around a bare "
            "repository; name a place for it with --path"
        )
    why = local_folder.refused(main)
    if why is not None:
        raise AddRefused(f"{why}; or name another place with --path")
    return _free(Place(local_folder.trees(main) / name, main))


def guard_refusal(refusal: session_guard.Refusal) -> str:
    """The cross-repository guard's refusal in this command's words: it takes no
    confirmation with the call, so it names none."""
    comparison = refusal.comparison
    return (
        f"the cross-repository guard refused: {comparison.reason} (COR-039). Run it from a "
        f"session rooted in {comparison.target or refusal.directory}, or at a terminal, which asks"
    )


def _free(found: Place) -> Place:
    if os.path.lexists(found.path):
        raise AddRefused(f"{found.path} is taken; give another name, or another place with --path")
    return found


# ---- making it -------------------------------------------------------------------------


def add(root: Path, where: Place, say: Callable[[str], None]) -> Added:
    """Clear what is due, fetch the tip, and make the tree at `where`. `say` is told each
    line of the cleanup's and each warning. Raises `AddRefused`."""
    for line in workspace_cleanup.run_for_lander(root):
        say(line)
    commit, tip_of = _tip(root, say)
    if where.main is not None:
        _make_folder(where.main)
    made = usage.git(root, "worktree", "add", "--detach", str(where.path), commit)
    if made.returncode != 0:
        raise AddRefused(f"git worktree add failed: {made.stderr.strip()}")
    own = usage.git(where.path, "rev-parse", "--path-format=absolute", "--git-dir")
    return Added(where.path, commit, tip_of, Path(own.stdout.strip()).name)


def _make_folder(main: Path) -> None:
    """The local folder, tested again, since the cleanup and the fetch took their time."""
    why = local_folder.refused(main)
    if why is not None:
        raise AddRefused(why)
    try:
        local_folder.make(main)
    except OSError as exc:
        raise AddRefused(
            f"{main / local_folder.LOCAL_DIR} cannot be written: {exc.strerror or exc}"
        ) from None


def _tip(root: Path, say: Callable[[str], None]) -> tuple[str, str]:
    """The default branch's commit at the host, fetched now, and the branch it was read
    from. A clone with no remote has no host to ask, so its own default branch answers,
    and `say` is told so."""
    name, _, warning = default_branch.declared(root)
    shared = default_branch.shared(root, name)
    if shared is None:
        local = default_branch.resolve(root, standing=True)
        for line in local.warnings:
            say(line)
        if local.commit is None:
            raise AddRefused(local.problem or f"the default branch {name!r} names no commit")
        return local.commit, name
    if warning is not None:
        say(warning)
    refspec = f"+refs/heads/{shared.branch}:{shared.tracking}"
    fetch = ["git", "fetch", "--quiet", "--no-tags", shared.remote, refspec]
    said = f"`{shlex.join(fetch)}`"
    try:
        done = command_runner.run_bounded(fetch, cwd=root, seconds=FETCH_SECONDS)
    except OSError as exc:
        raise AddRefused(f"{said} could not be run: {exc.strerror or exc}") from None
    except subprocess.TimeoutExpired:
        raise AddRefused(f"{said} did not end within {FETCH_SECONDS} s, and was ended") from None
    commit = default_branch.commit_of(root, shared.tracking) if done.returncode == 0 else None
    if commit is None:
        why = done.stderr.strip() or f"{shared.tracking} names no commit"
        raise AddRefused(f"the tip of {shared.remote}/{shared.branch} was not fetched: {why}")
    return commit, f"{shared.remote}/{shared.branch}"
