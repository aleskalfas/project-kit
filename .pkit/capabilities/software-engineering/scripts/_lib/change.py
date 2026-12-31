"""The change the floor's check runs on: its base, its head and what it touches
([software-engineering:DEC-005-floor-of-checks] points 2 and 7).

- **The base** is read through the backbone's reading command, `pkit repository base`,
  which gives the base's tip and where the current branch left it (COR-054 point 5).
  Where it cannot be read, the check says so and runs nothing (`BaseUnreadable`).
- **The head** is the working tree, or a commit (`Head`). What the working tree is
  compared with is where HEAD left the base. A commit is compared with where it left the
  base's tip, as git's `<tip>...<head>` reads it, and `base_commit` names that commit.
- **What a change touches** is the files changed between that point and the head,
  renamed and deleted files among them, and in the working tree the files git does not
  track yet and does not ignore (`touched`).
- **A head that is a commit is copied,** as the base is, into the run's own folder of the
  agent workspace (`_lib.workspace`).
- **The base's copy takes the head's environment** (`overlay`): the head's files of the
  bundles' environment in place of the base's, so both sides are measured under one
  environment (DEC-005 point 7). In a package of the project's own that the change moved,
  each takes the place of the base's at the package's folder in the base
  ([software-engineering:DEC-023-bundles-languages-and-links] point 2).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from _lib import backbone, links

#: The version of `pkit repository base --json` this reading understands.
BASE_DOCUMENT_VERSION = 1


class BaseUnreadable(Exception):
    """The base, or where the head left it, cannot be read: the check runs nothing."""


@dataclass(frozen=True)
class Base:
    """The base as the backbone reads it: the reference, its tip, and where the head it was
    read for left it."""

    ref: str
    tip: str
    fork: str | None


@dataclass(frozen=True)
class Head:
    """The state to check: the working tree (`commit` None), or a commit."""

    commit: str | None = None
    named: str | None = None  # the revision as given


@dataclass(frozen=True)
class Touched:
    """One path the change touches: its path at the head, or, for a deletion, at the base.
    `origin` is the path a rename or copy came from."""

    path: str
    status: str  # git's letter: A, M, D, R, C, T, or ? for a file git does not track
    origin: str | None = None

    @property
    def deleted(self) -> bool:
        return self.status == "D"


Runner = Callable[..., "subprocess.CompletedProcess[Any]"]


def read_base(base_ref: str | None, run: Runner = backbone.run, *, head: str | None = None) -> Base:
    """The base through `pkit repository base --json`, `--base` passed where given. Its
    `fork` is where HEAD left it, or the commit `head` where one is given."""
    argv = ["pkit", "repository", "base"]
    if base_ref is not None:
        argv += ["--base", base_ref]
    if head is not None:
        argv += ["--head", head]
    argv.append("--json")
    try:
        proc = run(argv, capture_output=True, text=True, check=False)
    except FileNotFoundError as exc:
        raise BaseUnreadable("`pkit` is not on PATH, so the base cannot be read") from exc
    try:
        document = json.loads(proc.stdout or "")
    except ValueError:
        document = None
    if not isinstance(document, Mapping):
        detail = (proc.stderr or "").strip().splitlines()
        raise BaseUnreadable(
            f"`{' '.join(argv)}` exited {proc.returncode} without its document"
            + (f": {detail[-1]}" if detail else "")
        )
    version = document.get("schema_version")
    if type(version) is not int or version != BASE_DOCUMENT_VERSION:
        raise BaseUnreadable(
            f"`{' '.join(argv)}` answered schema_version {version!r}; this command reads "
            f"{BASE_DOCUMENT_VERSION}"
        )
    base = document.get("base")
    if not isinstance(base, Mapping):
        raise BaseUnreadable(f"`{' '.join(argv)}` answered no `base`")
    problem = base.get("problem")
    if problem:
        raise BaseUnreadable(f"the base cannot be read: {problem}")
    tip, fork, ref = base.get("tip"), base.get("fork"), base.get("ref")
    if not isinstance(tip, str) or not tip:
        raise BaseUnreadable("the base names no commit")
    return Base(
        ref=ref if isinstance(ref, str) else tip,
        tip=tip,
        fork=fork if isinstance(fork, str) and fork else None,
    )


def git(root: Path, *args: str) -> str:
    """git's standard output for `args`, run at `root`; a failure raises `BaseUnreadable`
    where it names what could not be read, as every git question here is one the check
    needs answered."""
    proc = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        detail = proc.stderr.strip().splitlines()
        raise BaseUnreadable(
            f"`git {' '.join(args)}` exited {proc.returncode}"
            + (f": {detail[-1]}" if detail else "")
        )
    return proc.stdout


def repository_root(start: Path) -> Path:
    """The root of the working tree `start` lies in."""
    return Path(git(start, "rev-parse", "--show-toplevel").strip())


def resolve_head(root: Path, named: str | None) -> Head:
    """The head: the working tree where `named` is None, else the commit it names."""
    if named is None:
        return Head()
    try:
        commit = git(root, "rev-parse", "--verify", "--quiet", f"{named}^{{commit}}").strip()
    except BaseUnreadable as exc:
        raise BaseUnreadable(f"{named!r} names no commit here") from exc
    return Head(commit=commit, named=named)


def _name_status(output: str) -> list[Touched]:
    """`git diff --name-status -z` read: a status, then one path, or two for a rename or
    copy, the path it came from first."""
    words = output.split("\0")
    if words and words[-1] == "":
        words.pop()
    touched: list[Touched] = []
    index = 0
    while index < len(words):
        status = words[index][:1]
        if status in ("R", "C"):
            touched.append(Touched(words[index + 2], status, origin=words[index + 1]))
            index += 3
        else:
            touched.append(Touched(words[index + 1], status))
            index += 2
    return touched


def touched(root: Path, base: Base, head: Head) -> list[Touched]:
    """The paths the change touches, in path order (module docstring)."""
    if head.commit is None:
        if base.fork is None:
            raise BaseUnreadable(
                f"HEAD shares no history with the base {base.ref}, so nothing can be "
                f"compared with it"
            )
        found = _name_status(git(root, "diff", "--name-status", "-z", "-M", base.fork))
        untracked = git(root, "ls-files", "-z", "--others", "--exclude-standard")
        found.extend(Touched(path, "?") for path in untracked.split("\0") if path)
    else:
        found = _name_status(
            git(root, "diff", "--name-status", "-z", "-M", f"{base.tip}...{head.commit}")
        )
    unique = {item.path: item for item in found}
    return [unique[path] for path in sorted(unique)]


def files_at_head(root: Path, head: Head) -> list[str]:
    """Every file at the head: the working tree's that git tracks or does not ignore, and
    that exist; or the commit's."""
    if head.commit is None:
        listed = git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
        names = {path for path in listed.split("\0") if path}
        return sorted(path for path in names if (root / path).is_file())
    listed = git(root, "ls-tree", "-r", "-z", "--name-only", head.commit)
    return sorted(path for path in listed.split("\0") if path)


def base_commit(root: Path, base: Base, head: Head) -> str:
    """The commit the head is compared with: where the working tree left the base, or where
    a commit left the base's tip."""
    if head.commit is None:
        if base.fork is None:
            raise BaseUnreadable(f"HEAD shares no history with the base {base.ref}")
        return base.fork
    try:
        return git(root, "merge-base", base.tip, head.commit).strip()
    except BaseUnreadable as exc:
        raise BaseUnreadable(
            f"the commit {head.commit[:12]} shares no history with the base {base.ref}"
        ) from exc


def show(root: Path, commit: str, path: str) -> str | None:
    """The text of `path` at `commit`, or None where the commit has no such file."""
    proc = subprocess.run(
        ["git", "show", f"{commit}:{path}"], cwd=root, capture_output=True, check=False
    )
    if proc.returncode != 0:
        return None
    return proc.stdout.decode("utf-8", errors="replace")


def text_at(root: Path, head: Head, path: str) -> str | None:
    """The text of `path` at the head, or None where the head has no such file."""
    if head.commit is not None:
        return show(root, head.commit, path)
    file = root / path
    return file.read_text(encoding="utf-8", errors="replace") if file.is_file() else None


def leads_out(root: Path, path: str) -> bool:
    """Whether a link at `path`, or on the way there, leaves the working tree at `root`."""
    # Not `Path.resolve`, which raises on a link that leads to itself.
    place, inside = os.path.realpath(root / path), os.path.realpath(root)
    return os.path.commonpath([place, inside]) != inside


def read_lines(tree: Path, path: str) -> list[str]:
    """The lines of the file `path` in `tree`; none where it cannot be read as text."""
    try:
        return (tree / path).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return []


def overlay(
    base_tree: Path,
    head_tree: Path,
    head_files: list[str],
    base_files: list[str],
    moved: Mapping[str, str] | None = None,
) -> None:
    """Put the head's files `head_files` in the base's copy at their paths, and remove from
    it each of `base_files` the head does not have. A link the base has there gives way to
    the head's file, and what it leads to stays as it is. `moved` names each folder of the
    head the change moved from another of the base's: a file of the head in it goes to the
    same place in that one."""
    present: set[str] = set()
    for path in head_files:
        at_base = _at_base(path, moved or {})
        present.add(at_base)
        shutil.copyfile(head_tree / path, links.place_for(base_tree, at_base))
    for path in base_files:
        if path not in present:
            (base_tree / path).unlink(missing_ok=True)


def _at_base(path: str, moved: Mapping[str, str]) -> str:
    """Where `path` of the head lies in the base, where a folder of `moved` holds it."""
    for folder, was in moved.items():
        if path.startswith(f"{folder}/"):
            return f"{was}/{path[len(folder) + 1 :]}"
    return path


def checkouts(root: Path) -> list[str]:
    """The repository's checkouts: its main working tree and each linked one."""
    listed = git(root, "worktree", "list", "--porcelain")
    return [
        line[len("worktree ") :] for line in listed.splitlines() if line.startswith("worktree ")
    ]
