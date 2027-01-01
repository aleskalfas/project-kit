"""The clone a working run edits and commits in, which the backbone keeps for the run's
caller (ADR-073 point 1).

Made as a confined run's clone is (`agent_confinement.make_clone`): it shares no object
with the caller's repository, and lies in the backbone's run root, outside every working
tree. What a working run's clone has besides:

- **A name made at random,** in lower-case letters and digits, which no other clone is
  ever given (ADR-120). So no path of another session's names it.
- **The caller's branch,** checked out at the commit the caller names, and the default
  branch's head, held by a reference of the backbone's own (`DEFAULT_HEAD`).
- **The caller's commit identity,** and signing switched off: the caller signs what it
  brings back (ADR-073 point 8). Its one remote is the caller's repository.
- **The run's folder,** the agent workspace, which version control ignores by the clone's
  own list. It holds the shell's temp folder and the toolchain's caches, since the
  sandbox lets the run write nowhere else.
- **The empty files a harness's sandbox mounts over** (`SANDBOX_MOUNTS`). Some sandboxes
  make each where it is missing, so that no command of the run can, and leave it there.
  Made with the clone, they are part of its baseline, and the check after the run still
  finds any change to one.

It outlives its run. Only `remove` takes it down, on the word of the caller that brought
its commits back. No sweep of the run root's stale folders reaches it: its folder's name
does not start as a run's does.
"""

from __future__ import annotations

import secrets
import string
import subprocess
from pathlib import Path

from project_kit import agent_confinement as confinement
from project_kit.agent_confinement import Refused

#: What a kept clone's folder is called, before its random name.
PREFIX = "build-"
_ALPHABET = string.ascii_lowercase + string.digits
_NAME_LENGTH = 24

#: The reference that holds the default branch's head in the clone, so a build can merge it.
DEFAULT_HEAD = "refs/pkit/default-head"

#: The folder of the toolchain's caches, in the run's folder.
CACHES = ".caches"

#: The files of the clone's `.git` a harness's sandbox mounts over, read-only. Empty, git
#: reads nothing from either.
SANDBOX_MOUNTS = ("config.worktree", "objects/info/alternates")

#: How long git may take to say who commits in the caller's clone.
_IDENTITY_SECONDS = 30


def make(root: Path, caller_clone: Path, *, branch: str, commit: str, default_head: str) -> Path:
    """Make the clone in the run root `root`, from `caller_clone`, on `branch` at `commit`.
    Raises `Refused`, leaving nothing, where it cannot be made so."""
    folder = root / (PREFIX + "".join(secrets.choice(_ALPHABET) for _ in range(_NAME_LENGTH)))
    try:
        folder.mkdir(mode=0o700)
    except OSError as exc:
        raise Refused(
            f"the build's folder cannot be made in {root}: {exc.strerror or exc}",
            cause=confinement.RUN_FOLDER,
        ) from exc
    clone = folder / confinement.CLONE
    try:
        confinement.make_clone(caller_clone, commit, clone)
        _hold(clone, default_head)
        _git(clone, "checkout", "--quiet", "--no-track", "-B", branch, commit)
        for name, value in (
            *_identity(caller_clone),
            ("commit.gpgSign", "false"),
            ("tag.gpgSign", "false"),
        ):
            _git(clone, "config", "--local", name, value)
        workspace, _ = confinement.make_workspace(clone)
        (workspace / CACHES).mkdir(mode=0o700)
        information = clone / ".git" / "info"
        information.mkdir(exist_ok=True)
        (information / "exclude").write_text(f"/{confinement.WORKSPACE}/\n", encoding="utf-8")
        for name in SANDBOX_MOUNTS:
            mount = clone / ".git" / name
            mount.parent.mkdir(exist_ok=True)
            mount.touch(exist_ok=False)
    except OSError as exc:
        confinement.remove_tree(folder)
        raise Refused(f"the build's clone cannot be made: {exc.strerror or exc}") from exc
    except BaseException:
        confinement.remove_tree(folder)
        raise
    return clone


def remove(clone: Path) -> None:
    """Remove the kept clone at `clone`, with the folder made for it. A path that is no
    kept clone's is left alone."""
    if clone.name == confinement.CLONE and clone.parent.name.startswith(PREFIX):
        confinement.remove_tree(clone.parent)


def _hold(clone: Path, default_head: str) -> None:
    """Have `clone` hold the default branch's head, fetched from the caller's repository
    where the clone lacks it."""
    if not confinement.holds_commit(clone, default_head):
        _git(clone, "fetch", "--quiet", "--no-tags", "origin", default_head)
    _git(clone, "update-ref", DEFAULT_HEAD, default_head)


def _git(clone: Path, *args: str) -> None:
    """Run git in the clone as the confined clone's making does, or raise `Refused`."""
    answered = confinement.run_git(clone, *args)
    if isinstance(answered, str):
        raise Refused(f"the build's clone cannot be made: {answered}")


def _identity(caller_clone: Path) -> list[tuple[str, str]]:
    """Who commits in the caller's clone, by the person's own git configuration. Raises
    `Refused` where git names nobody, since the run could then commit nothing."""
    found: list[tuple[str, str]] = []
    for name in ("user.name", "user.email"):
        try:
            asked = subprocess.run(
                ["git", "config", "--get", name],
                cwd=caller_clone,
                capture_output=True,
                text=True,
                timeout=_IDENTITY_SECONDS,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise Refused(f"git does not say who commits in {caller_clone}: {exc}") from exc
        value = asked.stdout.strip()
        if not value:
            raise Refused(f"git names no `{name}` in {caller_clone}, so the run could not commit")
        found.append((name, value))
    return found
