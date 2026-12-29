"""Parking a worktree's uncommitted work in git before it goes, and bringing it back
(ADR-121 point 11; ADR-127 point 1).

Before any route removes a worktree, the run writes two commits, built in temporary
indexes of the run's own, never the worktree's:

- the *index commit*, which holds the worktree's index as it stands, its staged
  changes, and no runtime file;
- the *parked commit*, which holds the worktree's files as `git add --all` would stage
  them, and, added by force past the ignore rules, the runtime files its tier declares
  to park, and an unfinished worktree's agent workspace (`parked_workspace`).

Each has as its parent the commit the worktree stood on, where it has one, and the
parked commit has the index commit as its second parent. The parked commit's message
records the worktree's path, its branch or that it had none, that commit, the time,
and the size parked beyond that commit, one `key: value` line each. The copy lives
under `refs/pkit/parked/<name>/<time>`, never on git's stash, which every checkout and
session of the clone shares. Just before git removes the worktree, both trees are
built again from the worktree as it stands, and a difference keeps it.

`restore` recreates the worktree from the newest copy, or the one named, and writes
the parked index and files back, so what was staged is staged again.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from project_kit import parked_workspace
from project_kit import workspace_usage as usage


@dataclass(frozen=True)
class Copy:
    """A parked copy as written: its reference, the parked commit and the two trees."""

    ref: str
    commit: str
    index_tree: str
    parked_tree: str


@dataclass(frozen=True)
class Trees:
    """The two trees of a worktree as it stands."""

    index_tree: str
    parked_tree: str


class ParkingFailed(Exception):
    """Git refused a step of building a worktree's trees or its copy, so the worktree
    is kept; the message says why."""


def trees(tree: usage.Worktree, runtime: Sequence[str]) -> Trees:
    """Build the index tree and the parked tree of `tree` as it stands, in temporary
    indexes of the run's own. `runtime` names the runtime files to park."""
    index = tree.gitdir / "index"
    with tempfile.TemporaryDirectory(prefix="pkit-park-", dir=tree.gitdir.parent.parent) as scratch:
        first = Path(scratch) / "index"
        second = Path(scratch) / "parked"
        for target in (first, second):
            if index.is_file():
                # With its time: git trusts an entry older than the index file without
                # reading the file again, so a newer copy hides an edit of the same size
                # made in the second the index was written.
                shutil.copy2(index, target)
        index_tree = _write_tree(tree.path, first)
        _add(tree.path, second, ["add", "--all", "--", "."])
        paths = [rel.rstrip("/") for rel in runtime]
        if paths:
            _add(tree.path, second, ["add", "--force", "--", *paths])
        if tree.parks_workspace:
            _add_files(tree.path, second, parked_workspace.files_now(tree.path))
        parked_tree = _write_tree(tree.path, second)
    return Trees(index_tree, parked_tree)


def _env(index: Path) -> dict[str, str]:
    return {"GIT_INDEX_FILE": str(index)}


def _add(path: Path, index: Path, args: list[str]) -> None:
    done = usage.git(path, *args, env=_env(index))
    if done.returncode != 0:
        raise ParkingFailed(f"git {args[0]} failed: {done.stderr.strip()}")


def _add_files(path: Path, index: Path, files: Sequence[str]) -> None:
    """Add each of `files` as it stands, ignored or not. Their names are given to git as
    data: a pattern in one matches nothing else, and any number of them fits."""
    if not files:
        return
    try:
        done = subprocess.run(
            ["git", "update-index", "--add", "-z", "--stdin"],
            cwd=path,
            env={**os.environ, **_env(index)},
            input=b"".join(os.fsencode(name) + b"\0" for name in files),
            capture_output=True,
            check=False,
        )
    except OSError as exc:
        raise ParkingFailed(f"git could not be run: {exc}") from None
    if done.returncode != 0:
        said = done.stderr.decode("utf-8", "replace").strip()
        raise ParkingFailed(f"git update-index failed: {said}")


def _write_tree(path: Path, index: Path) -> str:
    done = usage.git(path, "write-tree", env=_env(index))
    if done.returncode != 0 or not done.stdout.strip():
        raise ParkingFailed(f"git write-tree failed: {done.stderr.strip()}")
    return done.stdout.strip()


def park(tree: usage.Worktree, runtime: Sequence[str], moment: float) -> Copy:
    """Write the worktree's parked copy and its reference. Raises `ParkingFailed`,
    and writes no reference, where git refuses any step."""
    built = trees(tree, runtime)
    parents = ["-p", tree.head] if tree.head else []
    index_commit = _commit(
        tree.path, built.index_tree, parents, f"pkit parked index of {tree.name}"
    )
    message = "\n".join(
        [
            f"pkit parked worktree {tree.name}",
            "",
            f"path: {tree.path}",
            f"branch: {tree.branch or '(none)'}",
            f"stood-on: {tree.head or ''}",
            f"time: {usage.stamp(moment)}",
            f"parked-bytes: {tree.disposed.park_bytes}",
            f"index-tree: {built.index_tree}",
            "",
        ]
    )
    commit = _commit(tree.path, built.parked_tree, [*parents, "-p", index_commit], message)
    ref = f"{usage.PARKED_PREFIX}{tree.name}/{usage.stamp(moment)}"
    done = usage.git(tree.path, "update-ref", ref, commit, "")
    if done.returncode != 0:
        raise ParkingFailed(f"git refused the reference {ref}: {done.stderr.strip()}")
    return Copy(ref, commit, built.index_tree, built.parked_tree)


def _commit(path: Path, tree_id: str, parents: list[str], message: str) -> str:
    done = usage.git(
        path,
        "-c",
        "commit.gpgSign=false",
        "commit-tree",
        tree_id,
        *parents,
        "-m",
        message,
    )
    if done.returncode != 0 or not done.stdout.strip():
        raise ParkingFailed(f"git commit-tree failed: {done.stderr.strip()}")
    return done.stdout.strip()


def matches(tree: usage.Worktree, runtime: Sequence[str], copy: Copy) -> bool:
    """Whether the worktree as it stands still builds the trees its copy holds. Raises
    `ParkingFailed` where git refuses to build them, which says nothing of a change."""
    now = trees(tree, runtime)
    return (now.index_tree, now.parked_tree) == (copy.index_tree, copy.parked_tree)


def drop(main: Path, ref: str) -> bool:
    """Delete a parked copy's reference; git's garbage collection frees what only it
    reached, in git's time."""
    return usage.git(main, "update-ref", "-d", ref).returncode == 0


# ---- restoring -----------------------------------------------------------------------------


@dataclass(frozen=True)
class Restored:
    """What a restore did: where the worktree now is, and what it checked out."""

    path: Path
    said: list[str]


class RestoreRefused(Exception):
    """The restore did nothing; the message says why."""


def restore(main: Path, name: str, at: str | None, path: Path | None) -> Restored:
    """Recreate the worktree `name` from its newest parked copy, or the one `at`
    names, at its recorded path, or at `path` where that is taken, and write the parked
    index and files back. It removes nothing, needs no consent, and leaves the copy."""
    copies = sorted(
        (p for p in usage.parked(main) if p.worktree == name), key=lambda p: p.time, reverse=True
    )
    if at is not None:
        copies = [p for p in copies if p.time == at]
    if not copies:
        which = f" at {at}" if at else ""
        raise RestoreRefused(
            f"no parked copy of {name!r}{which}; `pkit workspace usage` lists them"
        )
    chosen = copies[0]
    commit = usage.git(main, "rev-parse", "--verify", f"{chosen.ref}^{{commit}}").stdout.strip()
    fields = usage.parked_fields(main, commit)
    recorded = Path(fields.get("path", ""))
    target = path if path is not None else recorded
    if not str(target) or os.path.lexists(target):
        raise RestoreRefused(
            f"{target} is taken; name another place with --path"
            if str(target)
            else "the copy records no path; name one with --path"
        )
    branch = fields.get("branch", "(none)")
    stood_on = fields.get("stood-on") or ""
    index_tree = fields.get("index-tree") or ""
    said: list[str] = []
    args = _worktree_add(main, branch, stood_on, target, said)
    done = usage.git(main, "worktree", "add", *args)
    if done.returncode != 0:
        raise RestoreRefused(f"git worktree add failed: {done.stderr.strip()}")
    parked_tree = usage.git(main, "rev-parse", f"{commit}^{{tree}}").stdout.strip()
    for step in (
        ["read-tree", "--reset", "-u", parked_tree],
        ["read-tree", index_tree or parked_tree],
    ):
        done = usage.git(target, *step)
        if done.returncode != 0:
            raise RestoreRefused(
                f"the worktree was recreated at {target}, but writing its parked files back "
                f"failed: {done.stderr.strip()}"
            )
    said.append(f"wrote back the parked files and index of {chosen.ref}")
    return Restored(target, said)


def _worktree_add(
    main: Path, branch: str, stood_on: str, target: Path, said: list[str]
) -> list[str]:
    """`git worktree add`'s arguments: the recorded branch where its tip is the recorded
    commit, the branch recreated there where it is gone, else that commit on no branch."""
    if branch == "(none)" or not branch:
        said.append(f"checked out {stood_on[:12]} on no branch, as it was")
        return ["--detach", str(target), stood_on]
    tip = usage.git(main, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}").stdout.strip()
    if not tip:
        said.append(f"recreated the branch {branch!r} at {stood_on[:12]}")
        return ["-b", branch, str(target), stood_on]
    if tip == stood_on:
        said.append(f"checked out the branch {branch!r}")
        return [str(target), branch]
    said.append(
        f"the branch {branch!r} moved on since, so checked out {stood_on[:12]} on no branch"
    )
    return ["--detach", str(target), stood_on]
